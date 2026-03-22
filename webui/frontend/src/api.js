/**
 * REST API 客户端
 */

const API_BASE = '/api'

export async function apiRequest(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`
    
    const config = {
        headers: {
            'Content-Type': 'application/json',
            ...options.headers
        },
        ...options
    }
    
    try {
        const response = await fetch(url, config)
        const data = await response.json()
        
        if (!response.ok) {
            throw new Error(data.message || `HTTP ${response.status}`)
        }
        
        return data
    } catch (error) {
        console.error(`API 请求失败 ${url}:`, error)
        throw error
    }
}

// 仪表板 API
export const dashboardAPI = {
    getStatus: () => apiRequest('/dashboard/status'),
    getRelationship: () => apiRequest('/relationship'),
    getHeartbeatTrend: () => apiRequest('/heartbeat/trend'),
    getRecentMilestones: (limit = 5) => apiRequest(`/milestones/recent?limit=${limit}`)
}

// 里程碑 API
export const milestonesAPI = {
    list: (filters = {}) => {
        const params = new URLSearchParams(filters).toString()
        return apiRequest(`/milestones?${params}`)
    },
    get: (id) => apiRequest(`/milestones/${id}`),
    create: (data) => apiRequest('/milestones', {
        method: 'POST',
        body: JSON.stringify(data)
    }),
    update: (id, data) => apiRequest(`/milestones/${id}`, {
        method: 'PUT',
        body: JSON.stringify(data)
    }),
    delete: (id) => apiRequest(`/milestones/${id}`, {
        method: 'DELETE'
    })
}

// 成长报告 API
export const reportsAPI = {
    list: (type = 'all') => apiRequest(`/reports?type=${type}`),
    get: (id) => apiRequest(`/reports/${id}`),
    getChartData: (id) => apiRequest(`/reports/${id}/chart`),
    generate: (type = 'weekly') => apiRequest('/reports/generate', {
        method: 'POST',
        body: JSON.stringify({ type })
    })
}

// 聊天 API (历史记录等，实时聊天用 WebSocket)
export const chatAPI = {
    getHistory: (limit = 50) => apiRequest(`/chat/history?limit=${limit}`),
    clear: () => apiRequest('/chat/clear', { method: 'DELETE' })
}
