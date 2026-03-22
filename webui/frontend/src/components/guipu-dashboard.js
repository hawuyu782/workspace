/**
 * 归朴仪表盘组件
 */
import { LitElement, html, css } from 'lit'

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
        :host { display: block; padding: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; }
        .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1); }
        .stat-value { font-size: 32px; font-weight: bold; color: #7c3aed; }
        .stat-label { font-size: 14px; color: #6b7280; margin-top: 8px; }
    `

    async _loadData() {
        try {
            // TODO: 从 API 加载
            this.dashboardData = {
                relationship: { trust_score: 85, rapport_score: 78, days_together: 23 },
                heartbeat_trend: [],
                milestones: { recent: [] }
            }
        } catch (error) {
            console.error('加载数据失败:', error)
        } finally {
            this.loading = false
        }
    }

    render() {
        if (this.loading) return html`<div style="padding: 40px; text-align: center;">加载中...</div>`
        
        return html`
            <div class="grid">
                <div class="card">
                    <div class="stat-value">💛 ${this.dashboardData?.relationship?.trust_score || 0}%</div>
                    <div class="stat-label">信任度</div>
                </div>
                <div class="card">
                    <div class="stat-value">🤝 ${this.dashboardData?.relationship?.rapport_score || 0}%</div>
                    <div class="stat-label">默契度</div>
                </div>
                <div class="card">
                    <div class="stat-value">📅 ${this.dashboardData?.relationship?.days_together || 0} 天</div>
                    <div class="stat-label">在一起的天数</div>
                </div>
            </div>
        `
    }
}

customElements.define('guipu-dashboard', GuipuDashboard)
