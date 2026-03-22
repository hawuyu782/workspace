/**
 * 归朴仪表盘组件 - 简化版
 * 只显示：信任度、默契度、在一起天数 + 心跳图表
 */
import { LitElement, html, css } from 'lit'
import { dashboardAPI } from '../api.js'

export class GuipuDashboard extends LitElement {
    static properties = {
        dashboardData: { type: Object },
        loading: { type: Boolean },
        heartbeatChart: { type: Object }
    }

    constructor() {
        super()
        this.dashboardData = null
        this.loading = true
        this.heartbeatChart = null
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
            
            console.log('仪表板数据:', statusData)
            
            if (statusData.success && statusData.data) {
                this.dashboardData = statusData.data
                
                // 准备心跳图表数据
                this._prepareHeartbeatChart(statusData.data.heartbeat_trend || [])
            } else {
                // 使用模拟数据
                this.dashboardData = {
                    relationship: {
                        trust_level: 'high',
                        rapport_level: 'high',
                        days_together: 23
                    },
                    heartbeat_trend: this._getMockHeartbeatData()
                }
                this._prepareHeartbeatChart(this.dashboardData.heartbeat_trend)
            }
            
        } catch (error) {
            console.error('加载数据失败:', error)
            // 使用模拟数据
            this.dashboardData = {
                relationship: {
                    trust_level: 'high',
                    rapport_level: 'high',
                    days_together: 23
                },
                heartbeat_trend: this._getMockHeartbeatData()
            }
            this._prepareHeartbeatChart(this.dashboardData.heartbeat_trend)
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
        return data
    }

    _prepareHeartbeatChart(heartbeatData) {
        console.log('心跳数据:', heartbeatData)
        
        // 准备图表数据
        const dates = heartbeatData.map(d => d.date.slice(5)) // MM-DD
        const counts = heartbeatData.map(d => d.count || 0)
        
        console.log('图表数据 - 日期:', dates, '数值:', counts)
        
        this.heartbeatChart = { dates, counts }
        
        // 延迟渲染图表，确保 DOM 就绪
        setTimeout(() => this._renderChart(), 100)
    }

    _renderChart() {
        setTimeout(() => {
            const chartContainer = this.shadowRoot?.querySelector('#heartbeatChart')
            if (!chartContainer || !this.heartbeatChart) {
                console.log('图表容器或数据不存在')
                return
            }
            
            console.log('开始渲染图表，容器:', chartContainer)
            
            // 使用 ECharts 渲染图表
            if (typeof echarts !== 'undefined') {
                // 销毁旧图表
                const oldChart = echarts.getInstanceByDom(chartContainer)
                if (oldChart) {
                    oldChart.dispose()
                }
                
                const chart = echarts.init(chartContainer)
                chart.setOption({
                    tooltip: {
                        trigger: 'axis'
                    },
                    grid: {
                        left: '5%',
                        right: '5%',
                        bottom: '10%',
                        top: '15%',
                        containLabel: true
                    },
                    xAxis: {
                        type: 'category',
                        data: this.heartbeatChart.dates,
                        axisLine: {
                            lineStyle: {
                                color: '#e5e7eb'
                            }
                        },
                        axisLabel: {
                            color: '#6b7280',
                            fontSize: 11
                        }
                    },
                    yAxis: {
                        type: 'value',
                        axisLine: {
                            lineStyle: {
                                color: '#e5e7eb'
                            }
                        },
                        axisLabel: {
                            color: '#6b7280',
                            fontSize: 11
                        },
                        splitLine: {
                            lineStyle: {
                                color: '#f3f4f6'
                            }
                        }
                    },
                    series: [{
                        name: '心跳次数',
                        data: this.heartbeatChart.counts,
                        type: 'line',
                        smooth: true,
                        symbol: 'circle',
                        symbolSize: 6,
                        itemStyle: {
                            color: '#7c3aed'
                        },
                        lineStyle: {
                            width: 2,
                            color: '#7c3aed'
                        },
                        areaStyle: {
                            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{
                                offset: 0,
                                color: 'rgba(124, 58, 237, 0.3)'
                            }, {
                                offset: 1,
                                color: 'rgba(124, 58, 237, 0.05)'
                            }])
                        }
                    }]
                }, true)
                
                console.log('图表渲染完成')
            } else {
                console.log('ECharts 未加载')
            }
        }, 200)
    }

    _getScoreDisplay(level) {
        // 将等级转换为具体数值（1-10）
        const scores = {
            'low': 4,
            'medium': 6,
            'high': 8
        }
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
                <!-- 关系状态 -->
                <div class="stats-row">
                    <div class="stat-card">
                        <div class="stat-icon">💛</div>
                        <div class="stat-value">${trustScore}</div>
                        <div class="stat-label">信任度</div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">🤝</div>
                        <div class="stat-value">${rapportScore}</div>
                        <div class="stat-label">默契度</div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">📅</div>
                        <div class="stat-value">${relationship?.days_together || 0}</div>
                        <div class="stat-label">在一起的天数</div>
                    </div>
                </div>
                
                <!-- 心跳图表 -->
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
        if (this.heartbeatChart) {
            this._renderChart()
        }
    }
}

customElements.define('guipu-dashboard', GuipuDashboard)
