# MongoDB Query UI

A web application for querying multiple MongoDB databases with a user-friendly interface.

## Tech Stack

- **Backend**: Python FastAPI with Motor (async MongoDB driver)
- **Frontend**: Vue.js 3 with Vite
- **Database**: MongoDB

## Features

- Connect to multiple MongoDB instances
- Browse databases and collections across connections
- Execute find queries with custom filters
- Run aggregation pipelines
- View results in table or JSON format
- Real-time query execution
- Connection management through environment variables

## Setup

### Backend
```bash
cd backend
pip install -r requirements.txt
```

Update `.env` file with your MongoDB connections:
```bash
# MongoDB Connections Configuration
# Format: CONNECTION_NAME=mongodb://host:port

# Default local connection
LOCAL=mongodb://localhost:27017

# Example additional connections (uncomment and modify as needed)
# PROD=mongodb://prod-server:27017
# STAGING=mongodb://staging-server:27017
# REMOTE=mongodb://username:password@remote-server:27017/database?authSource=admin

PORT=3001
```

Start the backend:
```bash
python main.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000` and the backend at `http://localhost:3001`.

## Usage

1. Select a MongoDB connection from the dropdown
2. Select a database from the chosen connection
3. Select a collection to query
4. Choose between "Find Query" or "Aggregation Pipeline"
5. Enter your query in JSON format
6. Click "Execute Query" to see results
7. Switch between table and JSON views for results

## API Endpoints

- `GET /api/connections` - Get list of available connections
- `GET /api/databases/{connection}` - Get databases for a connection
- `GET /api/collections/{connection}/{database}` - Get collections for a database
- `POST /api/query` - Execute find query
- `POST /api/aggregate` - Execute aggregation pipeline

## Example Queries

### Find Query
```json
{"status": "active", "age": {"$gte": 18}}
```

### Aggregation Pipeline
```json
[
  {"$match": {"status": "active"}},
  {"$group": {"_id": "$category", "count": {"$sum": 1}}},
  {"$sort": {"count": -1}}
]
```