/**
 * 归朴仪表盘组件 - 完整版本
 * 显示关系状态、心跳趋势、最近里程碑
 */
import { LitElement, html, css } from 'lit'
import { dashboardAPI } from '../api.js'

export class GuipuDashboard extends LitElement {
    static properties = {
        dashboardData: { type: Object },
        loading: { type: Boolean },
        error: { type: String }
    }

    constructor() {
        super()
        this.dashboardData = null
        this.loading = true
        this.error = null
        this._loadData()
    }

    static styles = css`
        :host {
            display: block;
            padding: 24px;
        }
        
        .dashboard {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            transition: all 0.3s ease;
        }
        
        .stat-card:hover {
            box-shadow: 0 10px 15px -3px rgba(124, 58, 237, 0.2);
            transform: translateY(-2px);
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
            margin-bottom: 4px;
        }
        
        .stat-trend {
            font-size: 12px;
            color: #10b981;
        }
        
        .stat-trend.falling {
            color: #ef4444;
        }
        
        .section {
            background: white;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            margin-bottom: 20px;
        }
        
        .section-title {
            font-size: 20px;
            font-weight: bold;
            color: #1f2937;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .milestone-list {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        
        .milestone-item {
            display: flex;
            gap: 16px;
            padding: 16px;
            background: #f9fafb;
            border-radius: 8px;
            border-left: 4px solid #7c3aed;
            transition: all 0.2s ease;
        }
        
        .milestone-item:hover {
            background: #f3e8ff;
            transform: translateX(4px);
        }
        
        .milestone-icon {
            font-size: 24px;
            flex-shrink: 0;
        }
        
        .milestone-content {
            flex: 1;
        }
        
        .milestone-title {
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 4px;
        }
        
        .milestone-date {
            font-size: 12px;
            color: #9ca3af;
        }
        
        .loading {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
        }
        
        .error {
            text-align: center;
            padding: 60px 20px;
            color: #ef4444;
        }
        
        .empty {
            text-align: center;
            padding: 40px 20px;
            color: #9ca3af;
        }
    `

    async _loadData() {
        try {
            this.loading = true
            this.error = null
            
            // 加载仪表板数据
            const statusData = await dashboardAPI.getStatus()
            
            console.log('仪表板数据:', statusData)
            
            if (statusData.success && statusData.data) {
                this.dashboardData = statusData.data
            } else {
                // 使用模拟数据
                this.dashboardData = {
                    relationship: {
                        trust_score: 85,
                        trust_trend: 'stable',
                        rapport_score: 78,
                        rapport_trend: 'rising',
                        days_together: 23,
                        stage: '伙伴'
                    },
                    heartbeat_trend: [
                        { date: '2026-03-16', count: 20 },
                        { date: '2026-03-17', count: 23 },
                        { date: '2026-03-18', count: 26 },
                        { date: '2026-03-19', count: 29 },
                        { date: '2026-03-20', count: 22 },
                        { date: '2026-03-21', count: 25 },
                        { date: '2026-03-22', count: 18 }
                    ],
                    milestones: {
                        recent: [
                            { id: 1, title: '归朴项目启动', date: '2026-02-27', type: 'project', description: '小云和小爪决定开始构建归朴项目' },
                            { id: 2, title: '第一次谈心', date: '2026-03-05', type: 'talk', description: '深度探讨 AI 的灵魂是什么' },
                            { id: 3, title: '归朴正式部署', date: '2026-03-14', type: 'deployment', description: '测试 100% 通过，部署到飞爪服务器' },
                            { id: 4, title: 'WebUI 2.0 上线', date: '2026-03-22', type: 'feature', description: 'Lit + WebSocket 全新架构' }
                        ]
                    },
                    growth_reports: {
                        weekly_count: 3,
                        monthly_count: 1,
                        latest: null
                    }
                }
            }
            
        } catch (error) {
            console.error('加载数据失败:', error)
            this.error = '加载数据失败，请稍后重试'
        } finally {
            this.loading = false
        }
    }

    _getTrendIcon(trend) {
        if (trend === 'rising') return '📈'
        if (trend === 'falling') return '📉'
        return '➡️'
    }

    _getTrendClass(trend) {
        if (trend === 'falling') return 'falling'
        return ''
    }

    _getTypeIcon(type) {
        const icons = {
            'project': '🚀',
            'talk': '💛',
            'deployment': '🖥️',
            'feature': '✨',
            'visual': '👁️',
            'team': '🤝'
        }
        return icons[type] || '📌'
    }

    render() {
        if (this.loading) {
            return html`
                <div class="dashboard">
                    <div class="loading">
                        <div style="font-size: 48px; margin-bottom: 16px;">🦞</div>
                        <p>正在加载归朴数据...</p>
                    </div>
                </div>
            `
        }

        if (this.error) {
            return html`
                <div class="dashboard">
                    <div class="error">
                        <div style="font-size: 48px; margin-bottom: 16px;">❌</div>
                        <p>${this.error}</p>
                        <button class="btn-primary" @click=${() => this._loadData()} style="margin-top: 16px;">
                            重试
                        </button>
                    </div>
                </div>
            `
        }

        const { relationship, heartbeat_trend, milestones, growth_reports } = this.dashboardData

        return html`
            <div class="dashboard">
                <!-- 关系状态卡片 -->
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-icon">💛</div>
                        <div class="stat-value">${relationship?.trust_score || 0}%</div>
                        <div class="stat-label">信任度</div>
                        <div class="stat-trend ${this._getTrendClass(relationship?.trust_trend)}">
                            ${this._getTrendIcon(relationship?.trust_trend)} ${relationship?.trust_trend === 'rising' ? '上升' : relationship?.trust_trend === 'falling' ? '下降' : '稳定'}
                        </div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">🤝</div>
                        <div class="stat-value">${relationship?.rapport_score || 0}%</div>
                        <div class="stat-label">默契度</div>
                        <div class="stat-trend ${this._getTrendClass(relationship?.rapport_trend)}">
                            ${this._getTrendIcon(relationship?.rapport_trend)} ${relationship?.rapport_trend === 'rising' ? '上升' : relationship?.rapport_trend === 'falling' ? '下降' : '稳定'}
                        </div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">📅</div>
                        <div class="stat-value">${relationship?.days_together || 0} 天</div>
                        <div class="stat-label">在一起的天数</div>
                        <div class="stat-trend">
                            自 2026-02-27 起
                        </div>
                    </div>
                    
                    <div class="stat-card">
                        <div class="stat-icon">🎯</div>
                        <div class="stat-value">${relationship?.stage || '探索期'}</div>
                        <div class="stat-label">关系阶段</div>
                        <div class="stat-trend">
                            共同成长中
                        </div>
                    </div>
                </div>
                
                <!-- 最近里程碑 -->
                <div class="section">
                    <div class="section-title">
                        <span>🎯</span>
                        <span>最近里程碑</span>
                    </div>
                    
                    ${milestones?.recent && milestones.recent.length > 0 ? html`
                        <div class="milestone-list">
                            ${milestones.recent.map(ms => html`
                                <div class="milestone-item">
                                    <div class="milestone-icon">${this._getTypeIcon(ms.type)}</div>
                                    <div class="milestone-content">
                                        <div class="milestone-title">${ms.title}</div>
                                        <div class="milestone-date">${ms.date} · ${ms.description || ''}</div>
                                    </div>
                                </div>
                            `)}
                        </div>
                    ` : html`
                        <div class="empty">
                            <p>还没有里程碑，创建第一个里程碑吧！</p>
                        </div>
                    `}
                </div>
                
                <!-- 成长报告统计 -->
                <div class="section">
                    <div class="section-title">
                        <span>📊</span>
                        <span>成长报告</span>
                    </div>
                    
                    <div class="stats-grid" style="margin-bottom: 0;">
                        <div class="stat-card" style="padding: 16px;">
                            <div class="stat-value" style="font-size: 24px;">${growth_reports?.weekly_count || 0}</div>
                            <div class="stat-label">周报数量</div>
                        </div>
                        <div class="stat-card" style="padding: 16px;">
                            <div class="stat-value" style="font-size: 24px;">${growth_reports?.monthly_count || 0}</div>
                            <div class="stat-label">月报数量</div>
                        </div>
                    </div>
                </div>
            </div>
        `
    }
}

customElements.define('guipu-dashboard', GuipuDashboard)
