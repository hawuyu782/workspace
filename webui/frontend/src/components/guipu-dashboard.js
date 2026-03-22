/**
 * 归朴仪表盘组件 - 简化版
 * 只显示：信任度、默契度、在一起天数 + 心跳图表
 */
import { LitElement, html, css } from 'lit'
import { dashboardAPI } from '../api.js'

export class GuipuDashboard extends LitElement {
    static properties = {
        dashboardData: { type: Object },
        loading: { type: Boolean }
    }

    constructor() {
        super()
        this.dashboardData = null
        this.loading = true
        this._loadData()
    }

    static styles = css`
        :host {
            display: block;
            padding: 24px;
        }
        
        .dashboard {
            max-width: 1000px;
            margin: 0 auto;
        }
        
        .stats-row {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            text-align: center;
        }
        
        .stat-icon {
            font-size: 32px;
            margin-bottom: 12px;
        }
        
        .stat-value {
            font-size: 36px;
            font-weight: bold;
            color: #7c3aed;
            margin-bottom: 8px;
        }
        
        .stat-label {
            font-size: 14px;
            color: #6b7280;
        }
        
        .chart-section {
            background: white;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
        }
        
        .chart-title {
            font-size: 18px;
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .chart-container {
            height: 300px;
            width: 100%;
        }
        
        .loading {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
        }
    `

    async _loadData() {
        try {
            this.loading = true
            
            // 加载仪表板数据
            const statusData = await dashboardAPI.getStatus()
            
            console.log('📊 仪表板 API 响应:', statusData)
            
            if (statusData.success && statusData.data) {
                this.dashboardData = statusData.data
                console.log('💓 心跳数据:', statusData.data.heartbeat_trend)
                
                // 准备并渲染图表
                this._renderHeartbeatChart(statusData.data.heartbeat_trend || [])
            } else {
                console.warn('API 返回数据为空，使用模拟数据')
                this.dashboardData = {
                    relationship: { trust_score: 8, rapport_score: 8, days_together: 23 },
                    heartbeat_trend: this._getMockHeartbeatData()
                }
                setTimeout(() => this._renderHeartbeatChart(this.dashboardData.heartbeat_trend), 100)
            }
            
        } catch (error) {
            console.error('❌ 加载数据失败:', error)
            this.dashboardData = {
                relationship: { trust_score: 8, rapport_score: 8, days_together: 23 },
                heartbeat_trend: this._getMockHeartbeatData()
            }
            setTimeout(() => this._renderHeartbeatChart(this.dashboardData.heartbeat_trend), 100)
        } finally {
            this.loading = false
        }
    }

    _getMockHeartbeatData() {
        const today = new Date()
        const data = []
        for (let i = 6; i >= 0; i--) {
            const date = new Date(today)
            date.setDate(date.getDate() - i)
            const dateStr = date.toISOString().split('T')[0]
            data.push({
                date: dateStr,
                count: Math.floor(Math.random() * 20) + 15,
                intensity: 'normal'
            })
        }
        console.log('📈 模拟心跳数据:', data)
        return data
    }

    _renderHeartbeatChart(heartbeatData) {
        console.log('📈 开始渲染图表，数据:', heartbeatData)
        
        setTimeout(() => {
            const chartContainer = this.shadowRoot?.querySelector('#heartbeatChart')
            if (!chartContainer) {
                console.error('❌ 图表容器不存在')
                return
            }
            
            if (!heartbeatData || heartbeatData.length === 0) {
                console.warn('⚠️ 心跳数据为空')
                chartContainer.innerHTML = '<div style="text-align:center;color:#9ca3af;padding:40px;">暂无心跳数据</div>'
                return
            }
            
            // 准备数据
            const dates = heartbeatData.map(d => d.date.slice(5))
            const counts = heartbeatData.map(d => d.count || 0)
            
            console.log('📊 图表数据 - 日期:', dates, '数值:', counts)
            
            if (typeof echarts === 'undefined') {
                console.error('❌ ECharts 未加载')
                chartContainer.innerHTML = '<div style="text-align:center;color:#ef4444;padding:40px;">图表库加载失败</div>'
                return
            }
            
            // 销毁旧图表
            const oldChart = echarts.getInstanceByDom(chartContainer)
            if (oldChart) {
                oldChart.dispose()
            }
            
            // 创建新图表
            const chart = echarts.init(chartContainer)
            chart.setOption({
                tooltip: { trigger: 'axis' },
                grid: { left: '8%', right: '5%', bottom: '12%', top: '8%' },
                xAxis: {
                    type: 'category',
                    data: dates,
                    axisLabel: { color: '#6b7280', fontSize: 11 }
                },
                yAxis: {
                    type: 'value',
                    axisLabel: { color: '#6b7280', fontSize: 11 },
                    splitLine: { lineStyle: { color: '#f3f4f6' } }
                },
                series: [{
                    name: '心跳次数',
                    type: 'line',
                    smooth: true,
                    data: counts,
                    symbol: 'circle',
                    symbolSize: 6,
                    itemStyle: { color: '#7c3aed' },
                    lineStyle: { width: 2, color: '#7c3aed' },
                    areaStyle: {
                        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                            { offset: 0, color: 'rgba(124, 58, 237, 0.3)' },
                            { offset: 1, color: 'rgba(124, 58, 237, 0.05)' }
                        ])
                    }
                }]
            }, true)
            
            console.log('✅ 图表渲染完成')
        }, 300)
    }

    _getScoreDisplay(level) {
        const scores = { 'low': 4, 'medium': 6, 'high': 8 }
        return scores[level] || 5
    }

    render() {
        if (this.loading) {
            return html`
                <div class="dashboard">
                    <div class="loading">
                        <div style="font-size: 48px; margin-bottom: 16px;">📊</div>
                        <p>正在加载数据...</p>
                    </div>
                </div>
            `
        }

        const { relationship } = this.dashboardData || {}
        const trustScore = relationship?.trust_score || this._getScoreDisplay(relationship?.trust_level)
        const rapportScore = relationship?.rapport_score || this._getScoreDisplay(relationship?.rapport_level)

        return html`
            <div class="dashboard">
                <div class="stats-row">
                    <div class="stat-card">
                        <div class="stat-icon">💛</div>
                        <div class="stat-value">${trustScore || 0}</div>
                        <div class="stat-label">信任度</div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">🤝</div>
                        <div class="stat-value">${rapportScore || 0}</div>
                        <div class="stat-label">默契度</div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">📅</div>
                        <div class="stat-value">${relationship?.days_together || 0}</div>
                        <div class="stat-label">在一起的天数</div>
                    </div>
                </div>
                
                <div class="chart-section">
                    <div class="chart-title">
                        <span>💓</span>
                        <span>心跳趋势（最近 7 天）</span>
                    </div>
                    <div id="heartbeatChart" class="chart-container"></div>
                </div>
            </div>
        `
    }

    updated() {
        if (this.dashboardData?.heartbeat_trend) {
            this._renderHeartbeatChart(this.dashboardData.heartbeat_trend)
        }
    }
}

customElements.define('guipu-dashboard', GuipuDashboard)
