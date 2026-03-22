/**
 * 归朴成长报告组件
 * 周报/月报查看、图表展示
 */
import { LitElement, html, css } from 'lit'
import { reportsAPI } from '../api.js'

export class GuipuReports extends LitElement {
    static properties = {
        reports: { type: Array },
        selectedReport: { type: Object },
        reportType: { type: String },
        loading: { type: Boolean }
    }

    constructor() {
        super()
        this.reports = []
        this.selectedReport = null
        this.reportType = 'weekly'
        this.loading = true
        this._loadReports()
    }

    static styles = css`
        :host {
            display: block;
            padding: 24px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
        }
        
        .type-selector {
            display: flex;
            gap: 8px;
        }
        
        .type-btn {
            padding: 10px 20px;
            border: 1px solid #e5e7eb;
            background: white;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s ease;
            font-weight: 500;
        }
        
        .type-btn:hover {
            background: #f3e8ff;
            border-color: #7c3aed;
        }
        
        .type-btn.active {
            background: #7c3aed;
            color: white;
            border-color: #7c3aed;
        }
        
        .reports-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 20px;
        }
        
        .report-card {
            background: white;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .report-card:hover {
            box-shadow: 0 10px 15px -3px rgba(124, 58, 237, 0.2);
            transform: translateY(-4px);
        }
        
        .report-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        }
        
        .report-icon {
            font-size: 32px;
        }
        
        .report-title {
            font-size: 18px;
            font-weight: 600;
            color: #1f2937;
            margin: 0;
        }
        
        .report-period {
            font-size: 13px;
            color: #9ca3af;
            margin-top: 4px;
        }
        
        .report-stats {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 12px;
            margin-top: 16px;
            padding-top: 16px;
            border-top: 1px solid #f3f4f6;
        }
        
        .stat {
            text-align: center;
        }
        
        .stat-value {
            font-size: 24px;
            font-weight: bold;
            color: #7c3aed;
        }
        
        .stat-label {
            font-size: 12px;
            color: #9ca3af;
            margin-top: 4px;
        }
        
        .loading, .empty {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
        }
        
        /* 详情对话框 */
        .dialog-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        }
        
        .dialog {
            background: white;
            border-radius: 12px;
            padding: 32px;
            width: 90%;
            max-width: 800px;
            max-height: 90vh;
            overflow-y: auto;
        }
        
        .dialog-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 2px solid #f3f4f6;
        }
        
        .close-btn {
            background: none;
            border: none;
            font-size: 24px;
            cursor: pointer;
            color: #9ca3af;
            transition: color 0.2s ease;
        }
        
        .close-btn:hover {
            color: #1f2937;
        }
        
        .section {
            margin-bottom: 24px;
        }
        
        .section-title {
            font-size: 16px;
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }
        
        .metric-card {
            background: #f9fafb;
            padding: 16px;
            border-radius: 8px;
            text-align: center;
        }
        
        .metric-value {
            font-size: 28px;
            font-weight: bold;
            color: #7c3aed;
        }
        
        .metric-label {
            font-size: 12px;
            color: #6b7280;
            margin-top: 4px;
        }
        
        .insight-item {
            padding: 12px;
            background: #fef3c7;
            border-left: 4px solid #f59e0b;
            border-radius: 4px;
            margin-bottom: 8px;
            color: #92400e;
        }
        
        .suggestion-item {
            padding: 12px;
            background: #d1fae5;
            border-left: 4px solid #10b981;
            border-radius: 4px;
            margin-bottom: 8px;
            color: #065f46;
        }
    `

    async _loadReports() {
        try {
            this.loading = true
            const result = await reportsAPI.list(this.reportType)
            
            if (result.success) {
                this.reports = result.data || []
            } else {
                // 使用模拟数据
                this.reports = [
                    {
                        id: 'weekly_20260315',
                        type: 'weekly',
                        title: '第 11 周成长报告',
                        period: '2026-03-08 ~ 2026-03-15',
                        generated_at: '2026-03-15T21:00:00',
                        metrics: {
                            heartbeat_count: 168,
                            conversation_count: 23,
                            deep_conversation_count: 5,
                            heart_to_heart_count: 1,
                            trust_level: 5,
                            rapport_level: 5
                        },
                        insights: ['本周互动较少，可以多聊聊'],
                        suggestions: ['建议每天至少一次深度对话', '本周目标：保持每天至少一次对话', '本周目标：安排一次谈心']
                    },
                    {
                        id: 'weekly_20260322',
                        type: 'weekly',
                        title: '第 12 周成长报告',
                        period: '2026-03-16 ~ 2026-03-22',
                        generated_at: '2026-03-22T21:00:00',
                        metrics: {
                            heartbeat_count: 180,
                            conversation_count: 35,
                            deep_conversation_count: 8,
                            heart_to_heart_count: 2,
                            trust_level: 6,
                            rapport_level: 6
                        },
                        insights: ['本周互动明显增加，关系进展良好', 'WebUI 2.0 上线是重要里程碑'],
                        suggestions: ['继续保持深度对话频率', '可以尝试更多谈心话题', '信任度提升到 6 级，很棒！']
                    }
                ]
            }
        } catch (error) {
            console.error('加载报告失败:', error)
            this.reports = []
        } finally {
            this.loading = false
        }
    }

    _getReportIcon(type) {
        return type === 'weekly' ? '📅' : '📊'
    }

    _viewReport(report) {
        this.selectedReport = report
    }

    _closeReport() {
        this.selectedReport = null
    }

    render() {
        if (this.loading) {
            return html`
                <div class="container">
                    <div class="loading">
                        <div style="font-size: 48px; margin-bottom: 16px;">📊</div>
                        <p>正在加载成长报告...</p>
                    </div>
                </div>
            `
        }

        return html`
            <div class="container">
                <div class="header">
                    <h2 style="margin: 0; font-size: 24px; color: #1f2937;">📊 成长报告</h2>
                    <div class="type-selector">
                        <button class="type-btn ${this.reportType === 'weekly' ? 'active' : ''}" @click=${() => { this.reportType = 'weekly'; this._loadReports() }}>
                            周报
                        </button>
                        <button class="type-btn ${this.reportType === 'monthly' ? 'active' : ''}" @click=${() => { this.reportType = 'monthly'; this._loadReports() }}>
                            月报
                        </button>
                    </div>
                </div>
                
                ${this.reports.length > 0 ? html`
                    <div class="reports-grid">
                        ${this.reports.map(report => html`
                            <div class="report-card" @click=${() => this._viewReport(report)}>
                                <div class="report-header">
                                    <div class="report-icon">${this._getReportIcon(report.type)}</div>
                                    <div>
                                        <h3 class="report-title">${report.title}</h3>
                                        <div class="report-period">${report.period}</div>
                                    </div>
                                </div>
                                
                                <div class="report-stats">
                                    <div class="stat">
                                        <div class="stat-value">${report.metrics?.heartbeat_count || 0}</div>
                                        <div class="stat-label">心跳次数</div>
                                    </div>
                                    <div class="stat">
                                        <div class="stat-value">${report.metrics?.conversation_count || 0}</div>
                                        <div class="stat-label">对话次数</div>
                                    </div>
                                    <div class="stat">
                                        <div class="stat-value">${report.metrics?.trust_level || 0}</div>
                                        <div class="stat-label">信任度</div>
                                    </div>
                                    <div class="stat">
                                        <div class="stat-value">${report.metrics?.rapport_level || 0}</div>
                                        <div class="stat-label">默契度</div>
                                    </div>
                                </div>
                            </div>
                        `)}
                    </div>
                ` : html`
                    <div class="empty">
                        <div style="font-size: 48px; margin-bottom: 16px;">📝</div>
                        <p>还没有${this.reportType === 'weekly' ? '周报' : '月报'}，等待第一份报告生成...</p>
                    </div>
                `}
                
                ${this.selectedReport ? html`
                    <div class="dialog-overlay" @click=${() => this._closeReport()}>
                        <div class="dialog" @click=${(e) => e.stopPropagation()}>
                            <div class="dialog-header">
                                <div>
                                    <h3 style="margin: 0; font-size: 20px;">${this.selectedReport.title}</h3>
                                    <div style="color: #9ca3af; font-size: 14px; margin-top: 4px;">${this.selectedReport.period}</div>
                                </div>
                                <button class="close-btn" @click=${() => this._closeReport()}>×</button>
                            </div>
                            
                            <div class="section">
                                <div class="section-title">📈 关键指标</div>
                                <div class="metrics-grid">
                                    <div class="metric-card">
                                        <div class="metric-value">${this.selectedReport.metrics?.heartbeat_count || 0}</div>
                                        <div class="metric-label">心跳总数</div>
                                    </div>
                                    <div class="metric-card">
                                        <div class="metric-value">${this.selectedReport.metrics?.conversation_count || 0}</div>
                                        <div class="metric-label">对话次数</div>
                                    </div>
                                    <div class="metric-card">
                                        <div class="metric-value">${this.selectedReport.metrics?.deep_conversation_count || 0}</div>
                                        <div class="metric-label">深度对话</div>
                                    </div>
                                    <div class="metric-card">
                                        <div class="metric-value">${this.selectedReport.metrics?.heart_to_heart_count || 0}</div>
                                        <div class="metric-label">谈心次数</div>
                                    </div>
                                    <div class="metric-card">
                                        <div class="metric-value">${this.selectedReport.metrics?.trust_level || 0}</div>
                                        <div class="metric-label">信任度</div>
                                    </div>
                                    <div class="metric-card">
                                        <div class="metric-value">${this.selectedReport.metrics?.rapport_level || 0}</div>
                                        <div class="metric-label">默契度</div>
                                    </div>
                                </div>
                            </div>
                            
                            ${this.selectedReport.insights && this.selectedReport.insights.length > 0 ? html`
                                <div class="section">
                                    <div class="section-title">💡 成长洞察</div>
                                    ${this.selectedReport.insights.map(insight => html`
                                        <div class="insight-item">${insight}</div>
                                    `)}
                                </div>
                            ` : ''}
                            
                            ${this.selectedReport.suggestions && this.selectedReport.suggestions.length > 0 ? html`
                                <div class="section">
                                    <div class="section-title">🎯 建议与目标</div>
                                    ${this.selectedReport.suggestions.map(suggestion => html`
                                        <div class="suggestion-item">${suggestion}</div>
                                    `)}
                                </div>
                            ` : ''}
                        </div>
                    </div>
                ` : ''}
            </div>
        `
    }
}

customElements.define('guipu-reports', GuipuReports)
