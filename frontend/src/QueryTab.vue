<template>
  <div class="query-tab">
    <div class="query-layout">
      <!-- Left Side - Query Controls -->
      <div class="query-controls">
        <div class="row">
          <div class="col">
            <div class="form-group">
              <label>Connection</label>
              <Multiselect
                v-model="selectedConnection"
                :options="connections"
                :searchable="true"
                :close-on-select="true"
                :show-labels="false"
                placeholder="Select connection"
                @update:model-value="fetchDatabases"
                :disabled="isGlobalLoading"
              />
            </div>
          </div>

          <div class="col">
            <div class="form-group">
              <label>Database</label>
              <Multiselect
                v-model="selectedDatabase"
                :options="databases"
                :searchable="true"
                :close-on-select="true"
                :show-labels="false"
                placeholder="Select database"
                @update:model-value="fetchCollections"
                :disabled="!selectedConnection || isGlobalLoading"
              />
            </div>
          </div>
        </div>

        <div class="row">
          <div class="col">
            <div class="form-group">
              <label>Collection</label>
              <Multiselect
                v-model="selectedCollection"
                :options="collections"
                :searchable="true"
                :close-on-select="true"
                :show-labels="false"
                placeholder="Select collection"
                :disabled="!selectedDatabase || isGlobalLoading"
              />
            </div>
          </div>
        </div>

        <div class="tabs">
          <button 
            class="tab" 
            :class="{ active: activeTabType === 'find' }"
            @click="activeTabType = 'find'"
            :disabled="isGlobalLoading"
          >
            Find Query
          </button>
          <button 
            class="tab" 
            :class="{ active: activeTabType === 'aggregate' }"
            @click="activeTabType = 'aggregate'"
            :disabled="isGlobalLoading"
          >
            Aggregation Pipeline
          </button>
        </div>

        <div v-if="activeTabType === 'find'" class="form-group">
          <label>Query (JSON)</label>
          <textarea 
            v-model="query"
            placeholder='{"name": "John"}'
            :disabled="isGlobalLoading"
          />
        </div>

        <div v-if="activeTabType === 'find'" class="form-group">
          <label>Projection (JSON) - Optional</label>
          <textarea 
            v-model="projection"
            placeholder='{"name": 1, "email": 1, "_id": 0}'
            :disabled="isGlobalLoading"
          />
        </div>

        <div class="row">
          <div class="col">
            <div class="form-group">
              <label>Page Size</label>
              <select 
                v-model.number="pageSize" 
                :disabled="isGlobalLoading"
              >
                <option :value="1">1</option>
                <option :value="2">2</option>
                <option :value="5">5</option>
                <option :value="10">10</option>
                <option :value="25">25</option>
                <option :value="50">50</option>
                <option :value="100">100</option>
                <option :value="200">200</option>
                <option :value="500">500</option>
              </select>
            </div>
          </div>
          <div class="col">
            <div class="form-group">
              <label>Page</label>
              <input 
                type="number" 
                v-model.number="currentPage" 
                min="1"
                :disabled="isGlobalLoading"
              />
            </div>
          </div>
        </div>

        <div v-if="activeTabType === 'aggregate'" class="form-group">
          <label>Aggregation Pipeline (JSON Array)</label>
          <textarea 
            v-model="pipeline"
            placeholder='[{"$match": {"status": "active"}}, {"$group": {"_id": "$category", "count": {"$sum": 1}}}]'
            :disabled="isGlobalLoading"
          />
        </div>

        <div class="form-group">
          <button 
            class="btn" 
            @click="executeQuery" 
            :disabled="isGlobalLoading || !selectedConnection || !selectedDatabase || !selectedCollection"
          >
            {{ isGlobalLoading ? 'Processing...' : 'Execute Query' }}
          </button>
          <button 
            class="btn btn-secondary" 
            @click="clearResults"
            :disabled="isGlobalLoading"
          >
            Clear Results
          </button>
        </div>
      </div>

      <!-- Right Side - Results -->
      <div class="results-panel">
        <div v-if="results" class="results">
           <div class="results-header">
             <h3>Results</h3>
             <div>
               <button 
                 class="btn" 
                 :class="{ 'btn-secondary': viewMode === 'table' }"
                 @click="viewMode = 'table'"
                 :disabled="isGlobalLoading"
               >
                 Table View
               </button>
               <button 
                 class="btn" 
                 :class="{ 'btn-secondary': viewMode === 'json' }"
                 @click="viewMode = 'json'"
                 :disabled="isGlobalLoading"
               >
                 JSON View
               </button>
             </div>
           </div>

           <div class="results-info">
             <div class="pagination-info">
               <span v-if="results.pagination">
                 Showing {{ results.pagination.displayed }} of {{ results.pagination.total }} results 
                 (Page {{ results.pagination.page }} of {{ results.pagination.total_pages }})
               </span>
               <span v-else>
                 Showing {{ results.displayed }} of {{ results.total || results.displayed }} results
               </span>
             </div>
             
             <!-- Pagination Controls -->
             <div v-if="results.pagination" class="pagination-controls">
               <button 
                 @click="goToPage(1)" 
                 :disabled="!results.pagination.has_prev"
                 class="pagination-btn"
                 title="First Page"
               >
                 «
               </button>
               <button 
                 @click="goToPage(results.pagination.page - 1)" 
                 :disabled="!results.pagination.has_prev"
                 class="pagination-btn"
                 title="Previous Page"
               >
                 ‹
               </button>
               
               <span class="pagination-pages">
                 <button 
                   v-for="page in getVisiblePages()" 
                   :key="page"
                   @click="goToPage(page)"
                   :class="{ 'pagination-btn-active': page === results.pagination.page }"
                   class="pagination-btn pagination-btn-number"
                 >
                   {{ page }}
                 </button>
               </span>
               
               <button 
                 @click="goToPage(results.pagination.page + 1)" 
                 :disabled="!results.pagination.has_next"
                 class="pagination-btn"
                 title="Next Page"
               >
                 ›
               </button>
               <button 
                 @click="goToPage(results.pagination.total_pages)" 
                 :disabled="!results.pagination.has_next"
                 class="pagination-btn"
                 title="Last Page"
               >
                 »
               </button>
             </div>
           </div>

           <div v-if="viewMode === 'table'" class="results-view-container">
             <table v-if="results.data && results.data.length > 0" class="json-table">
               <thead>
                 <tr>
                   <th v-for="header in tableHeaders" :key="header">{{ header }}</th>
                 </tr>
               </thead>
               <tbody>
                 <tr v-for="(row, index) in results.data" :key="index">
                   <td v-for="header in tableHeaders" :key="header">
                     {{ formatCellValue(row[header]) }}
                   </td>
                 </tr>
               </tbody>
             </table>
             <p v-else>No results</p>
           </div>

           <div v-else class="results-view-container">
             <div class="json-view-with-fields">
               <div class="json-viewer-container">
                 <VueJsonPretty 
                   :data="filteredResultsData" 
                   :deep="Infinity"
                   :show-mouseover="true"
                   :show-line="true"
                   :show-length="true"
                   :show-icon="true"
                   :editable="false"
                   theme="light"
                 />
               </div>
               
               <!-- Complex Fields Section - Right Side -->
               <div v-if="complexFields.length > 0" class="complex-fields-sidebar">
                 <div class="complex-fields-header">
                   <label>Complex Fields:</label>
                 </div>
                 <div class="complex-fields-list">
                   <button 
                     v-for="field in complexFields" 
                     :key="field"
                     class="field-btn"
                     :class="{ active: selectedComplexField === field }"
                     @click="selectedComplexField = selectedComplexField === field ? null : field"
                     :disabled="isGlobalLoading"
                   >
                     {{ field }}
                   </button>
                   <button 
                     v-if="selectedComplexField"
                     class="field-btn clear-btn"
                     @click="selectedComplexField = null"
                     :disabled="isGlobalLoading"
                   >
                     Clear Filter
                   </button>
                 </div>
               </div>
             </div>
           </div>
        </div>

        <div v-else class="no-results">
          <div class="no-results-message">
            <h3>No Results</h3>
            <p>Execute a query to see results here</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';
import VueJsonPretty from 'vue-json-pretty';
import 'vue-json-pretty/lib/styles.css';
import Multiselect from 'vue-multiselect';
import 'vue-multiselect/dist/vue-multiselect.css';

export default {
  name: 'QueryTab',
  components: {
    VueJsonPretty,
    Multiselect
  },
  props: {
    tabData: {
      type: Object,
      required: true
    },
    connections: {
      type: Array,
      default: () => []
    },
    isGlobalLoading: {
      type: Boolean,
      default: false
    }
  },
  data() {
    return {
      // Individual reactive properties instead of nested object
      selectedConnection: this.tabData.selectedConnection || '',
      selectedDatabase: this.tabData.selectedDatabase || '',
      selectedCollection: this.tabData.selectedCollection || '',
      query: this.tabData.query || '{}',
      projection: this.tabData.projection || '{}',
      limit: this.tabData.limit || 0,
      offset: this.tabData.offset || 0,
      currentPage: this.tabData.currentPage || 1,
      pageSize: this.tabData.pageSize || 25,
      pipeline: this.tabData.pipeline || '[]',
      activeTabType: this.tabData.activeTabType || 'find',
      viewMode: this.tabData.viewMode || 'json',
      results: this.tabData.results || null,
      databases: this.tabData.databases || [],
      collections: this.tabData.collections || [],
      selectedComplexField: null
    };
  },
  computed: {
    tableHeaders() {
      if (!this.results || !this.results.data || this.results.data.length === 0) {
        return [];
      }
      
      const allKeys = new Set();
      this.results.data.forEach(item => {
        Object.keys(item).forEach(key => allKeys.add(key));
      });
      
      return Array.from(allKeys);
    },
    complexFields() {
      return this.results?.complex_fields || [];
    },
    filteredResultsData() {
      if (!this.selectedComplexField || !this.results?.data) {
        return this.results.data;
      }
      
      // Return only the selected field content from each object
      return this.results.data.map(item => ({
        [this.selectedComplexField]: item[this.selectedComplexField]
      }));
    }
  },
  watch: {
    // Watch all individual properties and emit updates
    selectedConnection(newVal) { this.emitUpdate(); },
    selectedDatabase(newVal) { 
      this.emitUpdate();
      if (newVal && this.selectedConnection) {
        this.fetchCollections();
      }
    },
    selectedCollection(newVal) { this.emitUpdate(); },
    query(newVal) { this.emitUpdate(); },
    projection(newVal) { this.emitUpdate(); },
    limit(newVal) { this.emitUpdate(); },
    offset(newVal) { this.emitUpdate(); },
    currentPage(newVal) { this.emitUpdate(); },
    pageSize(newVal) { 
      this.emitUpdate(); 
      // Reset to first page when page size changes
      this.currentPage = 1;
      // Re-execute query if we have results
      if (this.results && this.selectedConnection && this.selectedDatabase && this.selectedCollection) {
        this.executeQuery();
      }
    },
    pipeline(newVal) { this.emitUpdate(); },
    activeTabType(newVal) { this.emitUpdate(); },
    viewMode(newVal) { this.emitUpdate(); },
    results(newVal) { this.emitUpdate(); this.selectedComplexField = null; },
    databases(newVal) { this.emitUpdate(); },
    collections(newVal) { this.emitUpdate(); },
    selectedComplexField(newVal) { this.emitUpdate(); },
    
    // Watch tabData prop for external changes
    tabData: {
      handler(newData) {
        this.syncFromTabData(newData);
      },
      deep: true
    }
  },
  mounted() {
    this.syncFromTabData(this.tabData);
  },
  methods: {
    syncFromTabData(tabData) {
      this.selectedConnection = tabData.selectedConnection || '';
      this.selectedDatabase = tabData.selectedDatabase || '';
      this.selectedCollection = tabData.selectedCollection || '';
      this.query = tabData.query || '{}';
      this.projection = tabData.projection || '{}';
      this.limit = tabData.limit || 0;
      this.offset = tabData.offset || 0;
      this.currentPage = tabData.currentPage || 1;
      this.pageSize = tabData.pageSize || 25;
      this.pipeline = tabData.pipeline || '[]';
      this.activeTabType = tabData.activeTabType || 'find';
      this.viewMode = tabData.viewMode || 'json';
      this.results = tabData.results || null;
      this.databases = tabData.databases || [];
      this.collections = tabData.collections || [];
      this.selectedComplexField = tabData.selectedComplexField || null;
    },
    emitUpdate() {
      this.$emit('update-tab', {
        id: this.tabData.id,
        selectedConnection: this.selectedConnection,
        selectedDatabase: this.selectedDatabase,
        selectedCollection: this.selectedCollection,
        query: this.query,
        projection: this.projection,
        limit: this.limit,
        offset: this.offset,
        currentPage: this.currentPage,
        pageSize: this.pageSize,
        pipeline: this.pipeline,
        activeTabType: this.activeTabType,
        viewMode: this.viewMode,
        results: this.results,
        databases: this.databases,
        collections: this.collections,
        selectedComplexField: this.selectedComplexField
      });
    },
    async fetchDatabases() {
      if (!this.selectedConnection) return;
      
      this.$emit('loading-change', true);
      try {
        const response = await axios.get(`/api/databases/${this.selectedConnection}`);
        this.databases = response.data;
        this.selectedDatabase = '';
        this.collections = [];
        this.selectedCollection = '';
      } catch (err) {
        this.$emit('error', 'Failed to fetch databases: ' + err.message);
      } finally {
        this.$emit('loading-change', false);
      }
    },
    async fetchCollections() {
      if (!this.selectedConnection || !this.selectedDatabase) return;
      
      this.$emit('loading-change', true);
      try {
        const response = await axios.get(`/api/collections/${this.selectedConnection}/${this.selectedDatabase}`);
        this.collections = response.data.sort();
        this.selectedCollection = '';
      } catch (err) {
        this.$emit('error', 'Failed to fetch collections: ' + err.message);
      } finally {
        this.$emit('loading-change', false);
      }
    },
    async executeQuery() {
      if (!this.selectedConnection || !this.selectedDatabase || !this.selectedCollection) {
        this.$emit('error', 'Please select connection, database, and collection');
        return;
      }

      this.$emit('loading-change', true);
      this.results = null;

      try {
        let response;
        if (this.activeTabType === 'find') {
          response = await axios.post('/api/query', {
            connection: this.selectedConnection,
            database: this.selectedDatabase,
            collection: this.selectedCollection,
            query: this.query,
            projection: this.projection,
            page: this.currentPage,
            page_size: this.pageSize,
            limit: this.limit,
            offset: this.offset
          });
        } else {
          response = await axios.post('/api/aggregate', {
            connection: this.selectedConnection,
            database: this.selectedDatabase,
            collection: this.selectedCollection,
            pipeline: this.pipeline,
            page: this.currentPage,
            page_size: this.pageSize,
            limit: this.limit
          });
        }
        this.results = response.data;
      } catch (err) {
        this.$emit('error', err.response?.data?.detail || err.message);
      } finally {
        this.$emit('loading-change', false);
      }
    },
    clearResults() {
      this.results = null;
    },
    formatCellValue(value) {
      if (value === null || value === undefined) {
        return '';
      }
      if (typeof value === 'object') {
        return JSON.stringify(value);
      }
      return String(value);
    },
    
    // Pagination methods
    goToPage(page) {
      if (page >= 1 && this.results.pagination && page <= this.results.pagination.total_pages) {
        this.currentPage = page;
        this.executeQuery();
      }
    },
    
    getVisiblePages() {
      if (!this.results.pagination) return [];
      
      const current = this.results.pagination.page;
      const total = this.results.pagination.total_pages;
      const delta = 2; // Show 2 pages before and after current
      
      const range = [];
      const rangeWithDots = [];
      
      for (let i = Math.max(2, current - delta); i <= Math.min(total - 1, current + delta); i++) {
        range.push(i);
      }
      
      if (current - delta > 2) {
        rangeWithDots.push(1, '...');
      } else {
        rangeWithDots.push(1);
      }
      
      rangeWithDots.push(...range);
      
      if (current + delta < total - 1) {
        rangeWithDots.push('...', total);
      } else {
        rangeWithDots.push(total);
      }
      
      return rangeWithDots.filter(page => page !== '...' || rangeWithDots.indexOf(page) === rangeWithDots.lastIndexOf(page));
    }

  }
};
</script>

<style scoped>
.query-tab {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.query-layout {
  display: flex;
  gap: 0;
  height: 100%;
  flex: 1;
  overflow: hidden;
}

.query-controls {
  flex: 0 0 380px;
  min-width: 380px;
  max-height: 100%;
  overflow-y: auto;
  padding: 20px;
  border-right: 1px solid #eee;
  background-color: #fafbfc;
}

.results-panel {
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.no-results {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 300px;
}

.no-results-message {
  text-align: center;
  color: #666;
}

.no-results-message h3 {
  margin-bottom: 10px;
  color: #999;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

select:disabled,
input:disabled,
textarea:disabled {
  background-color: #f8f9fa;
  cursor: not-allowed;
}

.tab:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@media (max-width: 1024px) {
  .query-layout {
    flex-direction: column;
  }
  
  .query-controls {
    flex: 0 0 auto;
    max-height: 40%;
    padding-right: 20px;
    border-right: none;
    border-bottom: 1px solid #eee;
    padding-bottom: 20px;
  }
  
  .results-panel {
    max-height: 60%;
    overflow-y: auto;
  }
}

/* Vue Multiselect customizations */
.multiselect {
  min-height: 38px;
}

.multiselect__tags {
  min-height: 38px;
  padding: 8px 40px 0 8px;
  border: 1px solid #ddd;
  border-radius: 4px;
  background: white;
}

.multiselect__tags:hover {
  border-color: #adb5bd;
}

.multiselect__tags:focus-within {
  border-color: #007bff;
  box-shadow: 0 0 0 0.2rem rgba(0, 123, 255, 0.25);
}

.multiselect__single {
  padding: 0;
  margin-bottom: 8px;
  font-size: 14px;
}

.multiselect__input {
  font-size: 14px;
  padding: 0;
  margin: 0;
}

.multiselect__placeholder {
  padding: 0;
  margin-bottom: 8px;
  font-size: 14px;
  color: #6c757d;
}

.multiselect__select {
  height: 38px;
  padding: 4px 8px;
}

.multiselect__content-wrapper {
  border: 1px solid #ddd;
  border-top: none;
  border-radius: 0 0 4px 4px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.multiselect__option {
  padding: 8px 12px;
  font-size: 14px;
}

.multiselect__option--highlight {
  background: #007bff;
}

.multiselect__option--selected {
  background: #e9ecef;
  color: #495057;
  font-weight: 500;
}

.multiselect--disabled {
  background: #f8f9fa;
  opacity: 0.6;
}

.multiselect--disabled .multiselect__tags {
  background: #f8f9fa;
  cursor: not-allowed;
}

/* Pagination Styles */
.results-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0;
  padding: 12px 20px;
  background: #f8f9fa;
  border-top: 1px solid #e9ecef;
  border-bottom: 1px solid #e9ecef;
  flex-shrink: 0;
}

/* Results View Container */
.results-view-container {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.results-view-container .json-view-with-fields {
  padding: 0;
}

.pagination-info {
  font-size: 14px;
  color: #495057;
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 4px;
}

.pagination-btn {
  min-width: 32px;
  height: 32px;
  padding: 4px 8px;
  border: 1px solid #ddd;
  background: white;
  color: #495057;
  cursor: pointer;
  border-radius: 4px;
  font-size: 13px;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.pagination-btn:hover:not(:disabled) {
  background: #e9ecef;
  border-color: #adb5bd;
}

.pagination-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: #f8f9fa;
}

.pagination-btn-active {
  background: #007bff;
  border-color: #007bff;
  color: white;
}

.pagination-btn-active:hover {
  background: #0056b3;
  border-color: #0056b3;
}

.pagination-btn-number {
  min-width: 36px;
}

.pagination-pages {
  display: flex;
  align-items: center;
  gap: 2px;
}

@media (max-width: 768px) {
   .results-info {
     flex-direction: column;
     gap: 12px;
     align-items: stretch;
   }
   
   .pagination-controls {
     justify-content: center;
   }
}

/* JSON View with Fields Layout */
.json-view-with-fields {
  display: flex;
  gap: 16px;
  align-items: stretch;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  padding: 20px;
}

.json-viewer-container {
  flex: 1;
  min-width: 0;
  min-height: 0;
  height: calc(100vh - 300px);
  border: 1px solid #e9ecef;
  border-radius: 4px;
  overflow: auto;
}

/* Complex Fields Sidebar */
.complex-fields-sidebar {
  flex: 0 0 180px;
  min-height: 0;
  height: calc(100vh - 300px);
  padding: 12px;
  background: #f0f7ff;
  border: 1px solid #b3d9ff;
  border-radius: 4px;
  overflow-y: auto;
}

.complex-fields-header {
  margin-bottom: 10px;
  font-size: 12px;
  font-weight: 700;
  color: #333;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.complex-fields-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-btn {
  padding: 6px 10px;
  border: 1px solid #0066cc;
  background: white;
  color: #0066cc;
  border-radius: 3px;
  cursor: pointer;
  font-size: 12px;
  font-weight: 500;
  transition: all 0.2s;
  text-align: left;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.field-btn:hover:not(:disabled) {
  background: #e6f0ff;
  border-color: #0052a3;
}

.field-btn.active {
  background: #0066cc;
  color: white;
  border-color: #0066cc;
}

.field-btn.active:hover:not(:disabled) {
  background: #0052a3;
  border-color: #0052a3;
}

.field-btn.clear-btn {
  border-color: #999;
  color: #666;
  background: #f0f0f0;
  margin-top: 4px;
}

.field-btn.clear-btn:hover:not(:disabled) {
  background: #e0e0e0;
  border-color: #666;
}

.field-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@media (max-width: 1200px) {
  .json-view-with-fields {
    flex-direction: column;
  }
  
  .complex-fields-sidebar {
    flex: 1;
    max-height: none;
  }
  
  .complex-fields-list {
    flex-direction: row;
    flex-wrap: wrap;
  }
}
</style>