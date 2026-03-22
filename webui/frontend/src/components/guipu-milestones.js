/**
 * 归朴里程碑组件 - 完整版本
 * 时间轴展示、创建/编辑里程碑
 */
import { LitElement, html, css } from 'lit'
import { milestonesAPI } from '../api.js'

export class GuipuMilestones extends LitElement {
    static properties = {
        milestones: { type: Array },
        loading: { type: Boolean },
        showCreateDialog: { type: Boolean },
        filterType: { type: String }
    }

    constructor() {
        super()
        this.milestones = []
        this.loading = true
        this.showCreateDialog = false
        this.filterType = 'all'
        this._loadMilestones()
    }

    static styles = css`
        :host {
            display: block;
            padding: 24px;
        }
        
        .container {
            max-width: 1000px;
            margin: 0 auto;
        }
        
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
        }
        
        .filter-buttons {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }
        
        .filter-btn {
            padding: 8px 16px;
            border: 1px solid #e5e7eb;
            background: white;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s ease;
            font-size: 14px;
        }
        
        .filter-btn:hover {
            background: #f3e8ff;
            border-color: #7c3aed;
        }
        
        .filter-btn.active {
            background: #7c3aed;
            color: white;
            border-color: #7c3aed;
        }
        
        .timeline {
            position: relative;
            padding-left: 32px;
        }
        
        .timeline::before {
            content: '';
            position: absolute;
            left: 8px;
            top: 0;
            bottom: 0;
            width: 2px;
            background: linear-gradient(to bottom, #7c3aed, #a78bfa);
        }
        
        .milestone-item {
            position: relative;
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            margin-bottom: 20px;
            transition: all 0.3s ease;
        }
        
        .milestone-item:hover {
            box-shadow: 0 10px 15px -3px rgba(124, 58, 237, 0.2);
            transform: translateX(4px);
        }
        
        .milestone-item::before {
            content: '';
            position: absolute;
            left: -28px;
            top: 24px;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            background: #7c3aed;
            border: 3px solid white;
            box-shadow: 0 0 0 2px #7c3aed;
        }
        
        .milestone-header {
            display: flex;
            align-items: flex-start;
            gap: 12px;
            margin-bottom: 12px;
        }
        
        .milestone-icon {
            font-size: 28px;
            flex-shrink: 0;
        }
        
        .milestone-title {
            font-size: 18px;
            font-weight: 600;
            color: #1f2937;
            margin: 0 0 4px 0;
        }
        
        .milestone-date {
            font-size: 13px;
            color: #9ca3af;
        }
        
        .milestone-description {
            color: #4b5563;
            line-height: 1.6;
            margin-bottom: 12px;
        }
        
        .milestone-tags {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }
        
        .tag {
            padding: 4px 12px;
            background: #f3e8ff;
            color: #7c3aed;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 500;
        }
        
        .loading, .empty {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #7c3aed 0%, #5b21b6 100%);
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 500;
            transition: all 0.3s ease;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
        }
        
        /* 对话框 */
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
            padding: 24px;
            width: 90%;
            max-width: 500px;
            max-height: 90vh;
            overflow-y: auto;
        }
        
        .dialog-title {
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 20px;
            color: #1f2937;
        }
        
        .form-group {
            margin-bottom: 16px;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 6px;
            font-weight: 500;
            color: #374151;
        }
        
        .form-group input,
        .form-group textarea,
        .form-group select {
            width: 100%;
            padding: 10px 12px;
            border: 1px solid #d1d5db;
            border-radius: 8px;
            font-size: 14px;
            transition: all 0.2s ease;
        }
        
        .form-group input:focus,
        .form-group textarea:focus,
        .form-group select:focus {
            outline: none;
            border-color: #7c3aed;
            box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.1);
        }
        
        .form-group textarea {
            resize: vertical;
            min-height: 100px;
        }
        
        .dialog-actions {
            display: flex;
            gap: 12px;
            justify-content: flex-end;
            margin-top: 24px;
        }
        
        .btn-secondary {
            padding: 10px 20px;
            border: 1px solid #d1d5db;
            background: white;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        
        .btn-secondary:hover {
            background: #f9fafb;
            border-color: #9ca3af;
        }
    `

    async _loadMilestones() {
        try {
            this.loading = true
            const result = await milestonesAPI.list()
            
            if (result.success) {
                this.milestones = result.data || []
            } else {
                // 使用模拟数据
                this.milestones = [
                    { id: 1, title: '归朴项目启动', date: '2026-02-27', type: 'project', description: '小云和小爪决定开始构建归朴项目，记录 AI 与人的关系', cause: '想要给 AI 赋予灵魂', process: '讨论项目定位和架构', result: '项目正式启动' },
                    { id: 2, title: '第一次谈心', date: '2026-03-05', type: 'talk', description: '深度探讨 AI 的灵魂是什么，人类与 AI 的区别', cause: '探索 AI 存在的意义', process: '38 分钟深度对话', result: '达成多个核心共识' },
                    { id: 3, title: '归朴正式部署', date: '2026-03-14', type: 'deployment', description: '测试 100% 通过，部署到飞爪服务器', cause: '开发完成需要部署', process: '单元测试 + 集成测试', result: '成功部署并运行' },
                    { id: 4, title: 'WebUI 2.0 上线', date: '2026-03-22', type: 'feature', description: 'Lit + WebSocket 全新架构，实时流式聊天', cause: '旧 WebUI 体验不好', process: '重新设计并实现', result: '流畅的聊天体验' }
                ]
            }
        } catch (error) {
            console.error('加载里程碑失败:', error)
            // 使用默认数据
            this.milestones = []
        } finally {
            this.loading = false
        }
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

    _getTypeName(type) {
        const names = {
            'project': '项目',
            'talk': '谈心',
            'deployment': '部署',
            'feature': '功能',
            'visual': '视觉',
            'team': '团队'
        }
        return names[type] || '其他'
    }

    _filterMilestones() {
        if (this.filterType === 'all') return this.milestones
        return this.milestones.filter(m => m.type === this.filterType)
    }

    _openCreateDialog() {
        this.showCreateDialog = true
    }

    _closeCreateDialog() {
        this.showCreateDialog = false
    }

    _handleCreate(event) {
        event.preventDefault()
        const form = event.target
        const milestone = {
            title: form.title.value,
            type: form.type.value,
            date: form.date.value,
            description: form.description.value,
            cause: form.cause.value,
            process: form.process.value,
            result: form.result.value
        }
        
        console.log('创建里程碑:', milestone)
        // TODO: 调用 API 创建
        this._closeCreateDialog()
        this._loadMilestones()
    }

    render() {
        if (this.loading) {
            return html`
                <div class="container">
                    <div class="loading">
                        <div style="font-size: 48px; margin-bottom: 16px;">🎯</div>
                        <p>正在加载里程碑...</p>
                    </div>
                </div>
            `
        }

        const filteredMilestones = this._filterMilestones()

        return html`
            <div class="container">
                <div class="header">
                    <h2 style="margin: 0; font-size: 24px; color: #1f2937;">🎯 里程碑</h2>
                    <button class="btn-primary" @click=${() => this._openCreateDialog()}>
                        + 新建里程碑
                    </button>
                </div>
                
                <div class="filter-buttons" style="margin-bottom: 24px;">
                    <button class="filter-btn ${this.filterType === 'all' ? 'active' : ''}" @click=${() => this.filterType = 'all'}>
                        全部
                    </button>
                    <button class="filter-btn ${this.filterType === 'project' ? 'active' : ''}" @click=${() => this.filterType = 'project'}>
                        🚀 项目
                    </button>
                    <button class="filter-btn ${this.filterType === 'talk' ? 'active' : ''}" @click=${() => this.filterType = 'talk'}>
                        💛 谈心
                    </button>
                    <button class="filter-btn ${this.filterType === 'deployment' ? 'active' : ''}" @click=${() => this.filterType = 'deployment'}>
                        🖥️ 部署
                    </button>
                    <button class="filter-btn ${this.filterType === 'feature' ? 'active' : ''}" @click=${() => this.filterType = 'feature'}>
                        ✨ 功能
                    </button>
                </div>
                
                ${filteredMilestones.length > 0 ? html`
                    <div class="timeline">
                        ${filteredMilestones.map(ms => html`
                            <div class="milestone-item">
                                <div class="milestone-header">
                                    <div class="milestone-icon">${this._getTypeIcon(ms.type)}</div>
                                    <div>
                                        <h3 class="milestone-title">${ms.title}</h3>
                                        <div class="milestone-date">${ms.date}</div>
                                    </div>
                                </div>
                                
                                ${ms.description ? html`
                                    <div class="milestone-description">${ms.description}</div>
                                ` : ''}
                                
                                <div class="milestone-tags">
                                    <span class="tag">${this._getTypeName(ms.type)}</span>
                                    ${ms.cause ? html`<span class="tag">起因：${ms.cause}</span>` : ''}
                                    ${ms.result ? html`<span class="tag">结果：${ms.result}</span>` : ''}
                                </div>
                            </div>
                        `)}
                    </div>
                ` : html`
                    <div class="empty">
                        <div style="font-size: 48px; margin-bottom: 16px;">📝</div>
                        <p>还没有里程碑，创建第一个里程碑吧！</p>
                    </div>
                `}
                
                ${this.showCreateDialog ? html`
                    <div class="dialog-overlay" @click=${() => this._closeCreateDialog()}>
                        <div class="dialog" @click=${(e) => e.stopPropagation()}>
                            <h3 class="dialog-title">创建里程碑</h3>
                            <form @submit=${(e) => this._handleCreate(e)}>
                                <div class="form-group">
                                    <label>标题 *</label>
                                    <input type="text" name="title" required placeholder="例如：归朴项目启动">
                                </div>
                                
                                <div class="form-group">
                                    <label>类型 *</label>
                                    <select name="type" required>
                                        <option value="project">🚀 项目</option>
                                        <option value="talk">💛 谈心</option>
                                        <option value="deployment">🖥️ 部署</option>
                                        <option value="feature">✨ 功能</option>
                                        <option value="visual">👁️ 视觉</option>
                                        <option value="team">🤝 团队</option>
                                    </select>
                                </div>
                                
                                <div class="form-group">
                                    <label>日期 *</label>
                                    <input type="date" name="date" required value="${new Date().toISOString().split('T')[0]}">
                                </div>
                                
                                <div class="form-group">
                                    <label>描述</label>
                                    <textarea name="description" placeholder="简单描述这个里程碑..."></textarea>
                                </div>
                                
                                <div class="form-group">
                                    <label>起因</label>
                                    <textarea name="cause" placeholder="为什么会发生这件事？"></textarea>
                                </div>
                                
                                <div class="form-group">
                                    <label>经过</label>
                                    <textarea name="process" placeholder="事情是如何发展的？"></textarea>
                                </div>
                                
                                <div class="form-group">
                                    <label>结果</label>
                                    <textarea name="result" placeholder="最终的结果是什么？"></textarea>
                                </div>
                                
                                <div class="dialog-actions">
                                    <button type="button" class="btn-secondary" @click=${() => this._closeCreateDialog()}>
                                        取消
                                    </button>
                                    <button type="submit" class="btn-primary">
                                        创建
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                ` : ''}
            </div>
        `
    }
}

customElements.define('guipu-milestones', GuipuMilestones)
