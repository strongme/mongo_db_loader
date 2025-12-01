<template>
  <div id="app">
    <header class="header">
      <div class="container">
        <h1>MongoDB Query UI</h1>
      </div>
    </header>

    <div class="container">
      <div v-if="error" class="error">{{ error }}</div>

      <!-- Tab Navigation -->
      <div class="tab-navigation">
        <div class="tabs">
          <div 
            v-for="tab in tabs" 
            :key="tab.id"
            class="tab-item"
            :class="{ active: activeTabId === tab.id, disabled: isLoading }"
            @click="!isLoading && switchTab(tab.id)"
          >
            <span class="tab-title">{{ tab.title }}</span>
          </div>
        </div>
      </div>

      <!-- Tab Content -->
      <div class="tab-content" :class="{ 'loading-blocked': isLoading }">
        <div v-for="tab in tabs" :key="tab.id" v-show="activeTabId === tab.id">
          <QueryTab 
            :tab-data="tab"
            :connections="connections"
            :is-global-loading="isLoading"
            @update-tab="updateTab"
            @error="handleError"
            @loading-change="handleLoadingChange"
          />
        </div>
      </div>
    </div>

    <!-- Loading Overlay -->
    <div v-if="isLoading" class="loading-overlay">
      <div class="loading-spinner">
        <div class="spinner"></div>
        <p>Processing request...</p>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';
import QueryTab from './QueryTab.vue';

export default {
  name: 'App',
  components: {
    QueryTab
  },
  data() {
    return {
      connections: [],
      tabs: [],
      activeTabId: null,
      error: '',
      isLoading: false,
      nextTabId: 1
    };
  },
  async mounted() {
    await this.fetchConnections();
    this.initializeTabs();
  },
  methods: {
    async fetchConnections() {
      this.setLoading(true);
      try {
        const response = await axios.get('/api/connections');
        this.connections = response.data;
      } catch (err) {
        this.error = 'Failed to fetch connections: ' + err.message;
      } finally {
        this.setLoading(false);
      }
    },
    initializeTabs() {
      // Create tabs based on available connections
      this.tabs = [];
      this.nextTabId = 1;
      
      if (this.connections.length === 0) {
        // Create a default tab if no connections are configured yet
        this.tabs.push({
          id: this.nextTabId++,
          title: 'No Connections',
          selectedConnection: '',
          selectedDatabase: '',
          selectedCollection: '',
          query: '{}',
          projection: '{}',
          limit: 100,
          offset: 0,
          pipeline: '[]',
          activeTabType: 'find',
          viewMode: 'json',
          results: null,
          loading: false,
          databases: [],
          collections: []
        });
      } else {
        // Create one tab for each connection
        this.connections.forEach(connection => {
          this.tabs.push({
            id: this.nextTabId++,
            title: connection,
            selectedConnection: connection,
            selectedDatabase: '',
            selectedCollection: '',
            query: '{}',
            projection: '{}',
            limit: 100,
            offset: 0,
            pipeline: '[]',
            activeTabType: 'find',
            viewMode: 'json',
            results: null,
            loading: false,
            databases: [],
            collections: []
          });
        });
      }
      
      // Set first tab as active
      if (this.tabs.length > 0) {
        this.activeTabId = this.tabs[0].id;
        // Auto-fetch databases for the first tab
        if (this.tabs[0].selectedConnection) {
          this.$nextTick(() => {
            this.fetchDatabasesForTab(this.tabs[0]);
          });
        }
      }
    },
    async switchTab(tabId) {
      if (this.isLoading) return;
      
      const tab = this.tabs.find(t => t.id === tabId);
      if (tab && tab.selectedConnection && !tab.databases.length) {
        // Fetch databases for this tab if not already loaded
        await this.fetchDatabasesForTab(tab);
      }
      
      this.activeTabId = tabId;
    },
    updateTab(tabData) {
      const tabIndex = this.tabs.findIndex(tab => tab.id === tabData.id);
      if (tabIndex !== -1) {
        this.tabs[tabIndex] = { ...this.tabs[tabIndex], ...tabData };
      }
    },
    async fetchDatabasesForTab(tab) {
      if (!tab.selectedConnection) return;
      
      this.setLoading(true);
      try {
        const response = await axios.get(`/api/databases/${tab.selectedConnection}`);
        const tabIndex = this.tabs.findIndex(t => t.id === tab.id);
        if (tabIndex !== -1) {
          this.tabs[tabIndex].databases = response.data;
          this.tabs[tabIndex].selectedDatabase = '';
          this.tabs[tabIndex].collections = [];
          this.tabs[tabIndex].selectedCollection = '';
        }
      } catch (err) {
        this.error = 'Failed to fetch databases: ' + err.message;
      } finally {
        this.setLoading(false);
      }
    },
    handleLoadingChange(isLoading) {
      this.setLoading(isLoading);
    },
    setLoading(isLoading) {
      this.isLoading = isLoading;
    },
    handleError(errorMessage) {
      this.error = errorMessage;
      setTimeout(() => {
        this.error = '';
      }, 5000);
    }
  }
};
</script>

<style>
#app {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100%;
}

.header {
  flex-shrink: 0;
  width: 100%;
}

.container {
  display: flex;
  flex-direction: column;
  flex: 1;
  overflow: hidden;
}

.tab-navigation {
  margin-bottom: 0;
  flex-shrink: 0;
  padding: 0 20px;
  background-color: white;
  border-bottom: 1px solid #ddd;
}

.tabs {
  display: flex;
  border-bottom: 2px solid #ddd;
  align-items: center;
}

.tab-item {
  display: flex;
  align-items: center;
  padding: 10px 15px;
  cursor: pointer;
  border: 1px solid #ddd;
  border-bottom: none;
  background-color: #f8f9fa;
  border-radius: 5px 5px 0 0;
  margin-right: 2px;
  position: relative;
  min-width: 120px;
  transition: all 0.2s ease;
}

.tab-item.active {
  background-color: white;
  border-bottom: 2px solid white;
  margin-bottom: -2px;
}

.tab-item.disabled {
  cursor: not-allowed;
  opacity: 0.6;
  pointer-events: none;
}

.tab-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 14px;
  font-weight: 500;
}

.tab-content {
  background-color: white;
  border-radius: 0;
  padding: 0;
  box-shadow: none;
  transition: opacity 0.2s ease;
  flex: 1;
  overflow: hidden;
}

.tab-content.loading-blocked {
  opacity: 0.5;
  pointer-events: none;
}

.loading-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 9999;
}

.loading-spinner {
  background-color: white;
  padding: 30px;
  border-radius: 10px;
  text-align: center;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}

.spinner {
  border: 4px solid #f3f3f3;
  border-top: 4px solid #3498db;
  border-radius: 50%;
  width: 40px;
  height: 40px;
  animation: spin 1s linear infinite;
  margin: 0 auto 15px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.loading-spinner p {
  margin: 0;
  color: #333;
  font-size: 16px;
  font-weight: 500;
}
</style>