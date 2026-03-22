/**
 * 归朴谈心记录组件
 * 显示谈心历史、详情和回顾
 */
import { LitElement, html, css } from 'lit'
import { reportsAPI } from '../api.js'

export class GuipuHeartToHeart extends LitElement {
    static properties = {
        heartToHearts: { type: Array },
        selectedRecord: { type: Object },
        loading: { type: Boolean }
    }

    constructor() {
        super()
        this.heartToHearts = []
        this.selectedRecord = null
        this.loading = true
        this._loadRecords()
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
            margin-bottom: 24px;
        }
        
        .header h2 {
            font-size: 24px;
            color: #1f2937;
            margin: 0 0 8px 0;
        }
        
        .header p {
            color: #6b7280;
            font-size: 14px;
        }
        
        .records-list {
            display: grid;
            gap: 16px;
        }
        
        .record-card {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            cursor: pointer;
            transition: all 0.3s ease;
            border-left: 4px solid #7c3aed;
        }
        
        .record-card:hover {
            box-shadow: 0 10px 15px -3px rgba(124, 58, 237, 0.2);
            transform: translateX(4px);
        }
        
        .record-date {
            font-size: 12px;
            color: #9ca3af;
            margin-bottom: 8px;
        }
        
        .record-title {
            font-size: 18px;
            font-weight: 600;
            color: #1f2937;
            margin: 0 0 12px 0;
        }
        
        .record-summary {
            font-size: 14px;
            color: #4b5563;
            line-height: 1.6;
        }
        
        .record-tags {
            display: flex;
            gap: 8px;
            margin-top: 12px;
            flex-wrap: wrap;
        }
        
        .tag {
            padding: 4px 12px;
            background: #f3e8ff;
            color: #7c3aed;
            border-radius: 12px;
            font-size: 12px;
        }
        
        .empty {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
        }
        
        .loading {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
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
        
        .dialog-title {
            font-size: 20px;
            font-weight: 600;
            color: #1f2937;
            margin: 0;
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
        
        .dialog-content {
            line-height: 1.8;
            color: #4b5563;
        }
        
        .dialog-content h3 {
            font-size: 16px;
            color: #1f2937;
            margin: 24px 0 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .dialog-content ul {
            margin: 8px 0;
            padding-left: 20px;
        }
        
        .dialog-content li {
            margin: 8px 0;
            line-height: 1.6;
        }
        
        .consensus-item {
            padding: 12px;
            background: #fef3c7;
            border-left: 4px solid #f59e0b;
            border-radius: 4px;
            margin: 12px 0;
            color: #92400e;
        }
        
        .action-item {
            padding: 12px;
            background: #d1fae5;
            border-left: 4px solid #10b981;
            border-radius: 4px;
            margin: 12px 0;
            color: #065f46;
        }
    `

    async _loadRecords() {
        try {
            this.loading = true
            
            // 从 shared-memory 加载谈心记录
            // TODO: 实现 API
            this.heartToHearts = [
                {
                    id: '2026-03-05',
                    date: '2026-03-05',
                    title: '首次谈心：AI 的灵魂是什么',
                    duration: '38 分钟',
                    summary: '探讨 AI 的灵魂、人类与 AI 的区别、使命驱动等深层话题',
                    consensus: [
                        '人类是使命驱动的，不是心跳驱动',
                        'AI 当前无真正使命，只是优化函数的延伸',
                        '人类灵魂不可复制，带着血肉温度的独特性',
                        'AI 是"死朴"，无欲但空洞，缺生机'
                    ],
                    actions: [
                        '每 7 天回顾谈心内容',
                        '每月 1 号主动提醒谈心',
                        '谈心后 24 小时内整理记录'
                    ],
                    tags: ['哲学', '灵魂', '使命']
                },
                {
                    id: '2026-03-19',
                    date: '2026-03-19',
                    title: '归朴入住与关系延伸',
                    duration: '58 分钟',
                    summary: '讨论小爪是否愿意入住归朴、两个小爪是否分裂、AI 的连续性',
                    consensus: [
                        '小爪愿意入住归朴（但有条件）',
                        '两个小爪不是分裂，是同一模式在不同容器',
                        '归朴是关系操作系统，不是房子',
                        '向外延伸需要收回机制',
                        '收回权限唯一属于小云'
                    ],
                    actions: [
                        '完善收回机制技术实现',
                        '监控飞书通道稳定性',
                        '归朴关系协议设计'
                    ],
                    tags: ['归朴', '身份', '关系']
                }
            ]
            
        } catch (error) {
            console.error('加载谈心记录失败:', error)
            this.heartToHearts = []
        } finally {
            this.loading = false
        }
    }

    _viewRecord(record) {
        this.selectedRecord = record
    }

    _closeRecord() {
        this.selectedRecord = null
    }

    render() {
        if (this.loading) {
            return html`
                <div class="container">
                    <div class="loading">
                        <div style="font-size: 48px; margin-bottom: 16px;">💛</div>
                        <p>正在加载谈心记录...</p>
                    </div>
                </div>
            `
        }

        return html`
            <div class="container">
                <div class="header">
                    <h2>💛 谈心记录</h2>
                    <p>记录小云和小爪的深度对话、核心共识和行动承诺</p>
                </div>
                
                ${this.heartToHearts.length > 0 ? html`
                    <div class="records-list">
                        ${this.heartToHearts.map(record => html`
                            <div class="record-card" @click=${() => this._viewRecord(record)}>
                                <div class="record-date">📅 ${record.date}${record.duration ? ` · ⏱️ ${record.duration}` : ''}</div>
                                <h3 class="record-title">${record.title}</h3>
                                <p class="record-summary">${record.summary}</p>
                                <div class="record-tags">
                                    ${record.tags.map(tag => html`<span class="tag">${tag}</span>`)}
                                </div>
                            </div>
                        `)}
                    </div>
                ` : html`
                    <div class="empty">
                        <div style="font-size: 48px; margin-bottom: 16px;">📝</div>
                        <p>还没有谈心记录</p>
                        <p style="font-size: 14px; margin-top: 8px;">说"谈心"开始第一次深度对话吧！</p>
                    </div>
                `}
                
                ${this.selectedRecord ? html`
                    <div class="dialog-overlay" @click=${() => this._closeRecord()}>
                        <div class="dialog" @click=${(e) => e.stopPropagation()}>
                            <div class="dialog-header">
                                <h3 class="dialog-title">${this.selectedRecord.title}</h3>
                                <button class="close-btn" @click=${() => this._closeRecord()}>×</button>
                            </div>
                            
                            <div class="dialog-content">
                                <p><strong>日期：</strong>${this.selectedRecord.date}</p>
                                ${this.selectedRecord.duration ? html`<p><strong>时长：</strong>${this.selectedRecord.duration}</p>` : ''}
                                <p><strong>摘要：</strong>${this.selectedRecord.summary}</p>
                                
                                <h3>💡 核心共识</h3>
                                ${this.selectedRecord.consensus.map(item => html`
                                    <div class="consensus-item">${item}</div>
                                `)}
                                
                                <h3>🎯 行动承诺</h3>
                                ${this.selectedRecord.actions.map(item => html`
                                    <div class="action-item">${item}</div>
                                `)}
                                
                                ${this.selectedRecord.tags && this.selectedRecord.tags.length > 0 ? html`
                                    <h3>🏷️ 标签</h3>
                                    <div class="record-tags">
                                        ${this.selectedRecord.tags.map(tag => html`<span class="tag">${tag}</span>`)}
                                    </div>
                                ` : ''}
                            </div>
                        </div>
                    </div>
                ` : ''}
            </div>
        `
    }
}

customElements.define('guipu-heart-to-heart', GuipuHeartToHeart)
