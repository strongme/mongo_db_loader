from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from contextlib import asynccontextmanager
from bson import ObjectId, json_util
import os
import json
from dotenv import load_dotenv

load_dotenv()

# Dictionary to store multiple MongoDB connections
connections = {}

class QueryRequest(BaseModel):
    connection: str
    database: str
    collection: str
    query: str = "{}"
    projection: str = "{}"
    page: int = 1
    page_size: int = 50
    # Keep backward compatibility
    limit: int = 0
    offset: int = 0

class AggregateRequest(BaseModel):
    connection: str
    database: str
    collection: str
    pipeline: str = "[]"
    page: int = 1
    page_size: int = 50
    # Keep backward compatibility
    limit: int = 0

def get_connection_names():
    """Get all available connection names from environment variables"""
    connection_names = []
    for key, value in os.environ.items():
        if key not in ['PORT'] and value.startswith('mongodb://'):
            connection_names.append(key)
    return connection_names

async def get_client(connection_name: str):
    """Get MongoDB client for a specific connection"""
    if connection_name not in connections:
        connection_string = os.getenv(connection_name)
        if not connection_string:
            raise HTTPException(status_code=400, detail=f"Connection '{connection_name}' not found")
        
        try:
            client = AsyncIOMotorClient(connection_string)
            await client.admin.command('ping')
            connections[connection_name] = client
            print(f"Connected to MongoDB: {connection_name}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to connect to {connection_name}: {str(e)}")
    
    return connections[connection_name]

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize connections on startup
    connection_names = get_connection_names()
    print(f"Available connections: {connection_names}")
    yield
    # Close all connections on shutdown
    for name, client in connections.items():
        client.close()
        print(f"Disconnected from MongoDB: {name}")

app = FastAPI(title="MongoDB Query UI API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/connections")
async def get_connections():
    """Get list of available MongoDB connections"""
    return get_connection_names()

@app.get("/api/databases/{connection}")
async def get_databases(connection: str):
    """Get databases for a specific connection"""
    try:
        client = await get_client(connection)
        databases = await client.admin.command('listDatabases')
        return [db['name'] for db in databases['databases']]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/collections/{connection}/{database}")
async def get_collections(connection: str, database: str):
    """Get collections for a specific database and connection"""
    try:
        client = await get_client(connection)
        db = client[database]
        collections = await db.list_collection_names()
        return sorted(collections)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def extract_complex_fields(data_list):
    """Extract field names that contain dict or list values from the data"""
    complex_fields = set()
    
    for item in data_list:
        if isinstance(item, dict):
            for key, value in item.items():
                if isinstance(value, (dict, list)):
                    complex_fields.add(key)
    
    return sorted(list(complex_fields))

@app.post("/api/query")
async def execute_query(request: QueryRequest):
    """Execute query on a specific connection, database, and collection with pagination"""
    try:
        client = await get_client(request.connection)
        db = client[request.database]
        collection = db[request.collection]
        
        try:
            query_dict = json.loads(request.query)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON query")
        
        try:
            projection_dict = json.loads(request.projection)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON projection")
        
        # Handle pagination - prioritize new page-based system
        if request.page_size > 0:
            # New pagination mode
            page = max(1, request.page)
            page_size = min(1000, max(1, request.page_size))  # Limit max page size to 1000
            offset = (page - 1) * page_size
            limit = page_size
        elif request.limit > 0:
            # Legacy mode
            limit = request.limit
            offset = request.offset
            page = (offset // limit) + 1 if limit > 0 else 1
            page_size = limit
        else:
            # Default pagination
            page = 1
            page_size = 25
            offset = 0
            limit = page_size
        
        cursor = collection.find(query_dict, projection_dict).skip(offset).limit(limit)
        results = await cursor.to_list(length=limit)
        
        total = await collection.count_documents(query_dict)
        
        # Calculate pagination metadata
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 1
        has_next = page < total_pages
        has_prev = page > 1
        
        # Convert ObjectId to string for JSON serialization
        json_results = json.loads(json_util.dumps(results))
        
        # Extract complex fields (dict or list values)
        complex_fields = extract_complex_fields(json_results)
        
        return {
            "data": json_results,
            "complex_fields": complex_fields,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": total_pages,
                "displayed": len(results),
                "has_next": has_next,
                "has_prev": has_prev,
                "offset": offset,
                "limit": limit
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/aggregate")
async def execute_aggregation(request: AggregateRequest):
    """Execute aggregation pipeline on a specific connection, database, and collection with pagination"""
    try:
        client = await get_client(request.connection)
        db = client[request.database]
        collection = db[request.collection]
        
        try:
            pipeline_list = json.loads(request.pipeline)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON pipeline")
        
        # Handle pagination - prioritize new page-based system
        if request.page_size > 0:
            # New pagination mode
            page = max(1, request.page)
            page_size = min(1000, max(1, request.page_size))  # Limit max page size to 1000
            limit = page_size
        elif request.limit > 0:
            # Legacy mode
            limit = request.limit
            page = 1
            page_size = limit
        else:
            # Default pagination
            page = 1
            page_size = 25
            limit = page_size
        
        # Add $facet stage to get total count if not already present
        has_count_stage = any('$facet' in stage for stage in pipeline_list if isinstance(stage, dict))
        
        if not has_count_stage:
            # Create a pipeline that gets both results and count
            count_pipeline = pipeline_list + [
                {
                    '$facet': {
                        'data': [{'$skip': (page - 1) * page_size}, {'$limit': page_size}],
                        'count': [{'$count': 'total'}]
                    }
                }
            ]
            
            cursor = collection.aggregate(count_pipeline)
            facet_result = await cursor.to_list(length=1)
            
            if facet_result and len(facet_result) > 0:
                data = facet_result[0].get('data', [])
                count_info = facet_result[0].get('count', [])
                total = count_info[0]['total'] if count_info else len(data)
            else:
                data = []
                total = 0
        else:
            # If pipeline already has $facet, just apply pagination
            paginated_pipeline = pipeline_list + [
                {'$skip': (page - 1) * page_size},
                {'$limit': page_size}
            ]
            
            cursor = collection.aggregate(paginated_pipeline)
            data = await cursor.to_list(length=page_size)
            total = len(data)  # We can't easily get total count with custom facets
        
        # Calculate pagination metadata
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 1
        has_next = page < total_pages
        has_prev = page > 1
        
        # Convert ObjectId to string for JSON serialization
        json_results = json.loads(json_util.dumps(data))
        
        # Extract complex fields (dict or list values)
        complex_fields = extract_complex_fields(json_results)
        
        return {
            "data": json_results,
            "complex_fields": complex_fields,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": total_pages,
                "displayed": len(json_results),
                "has_next": has_next,
                "has_prev": has_prev,
                "offset": (page - 1) * page_size,
                "limit": page_size
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 3001)))