/**
 * 归朴应用主组件
 */
import { LitElement, html, css } from 'lit'
import { GuipuWebSocket } from './websocket.js'
import './components/guipu-chat.js'
import './components/guipu-dashboard.js'
import './components/guipu-milestones.js'
import './components/guipu-reports.js'
import './components/guipu-heart-to-heart.js'
import './components/guipu-settings.js'

export class GuipuApp extends LitElement {
    static properties = {
        currentTab: { type: String },
        isConnected: { type: Boolean },
        wsState: { type: Object }
    }

    constructor() {
        super()
        this.currentTab = 'dashboard'
        this.isConnected = false
        this.wsState = { isConnected: false, reconnectAttempts: 0 }
        this.ws = new GuipuWebSocket()
        
        this._setupWebSocket()
    }

    async _setupWebSocket() {
        try {
            await this.ws.connect()
            this.isConnected = true
            
            this.ws.on('close', () => {
                this.isConnected = false
                this.wsState = this.ws.getState()
            })
            
            this.ws.on('open', () => {
                this.isConnected = true
                this.wsState = this.ws.getState()
            })
            
        } catch (error) {
            console.error('WebSocket 连接失败:', error)
            this.isConnected = false
        }
    }

    static styles = css`
        :host {
            display: block;
            min-height: 100vh;
        }
        
        .app-container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        header {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            margin-bottom: 20px;
        }
        
        .header-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        
        .logo-emoji {
            font-size: 36px;
        }
        
        .logo-text h1 {
            margin: 0;
            font-size: 24px;
            color: #1f2937;
        }
        
        .logo-text p {
            margin: 4px 0 0;
            font-size: 14px;
            color: #7c3aed;
        }
        
        nav {
            display: flex;
            gap: 8px;
        }
        
        nav button {
            padding: 10px 20px;
            border: none;
            border-radius: 8px;
            background: transparent;
            color: #6b7280;
            cursor: pointer;
            transition: all 0.3s ease;
            font-size: 14px;
            font-weight: 500;
        }
        
        nav button:hover {
            background: #f3e8ff;
            color: #7c3aed;
        }
        
        nav button.active {
            background: linear-gradient(135deg, #7c3aed 0%, #5b21b6 100%);
            color: white;
        }
        
        .connection-status {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 6px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 500;
        }
        
        .connection-status.connected {
            background: #dcfce7;
            color: #166534;
        }
        
        .connection-status.disconnected {
            background: #fee2e2;
            color: #991b1b;
        }
        
        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: currentColor;
        }
        
        main {
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            min-height: 600px;
        }
    `

    render() {
        return html`
            <div class="app-container">
                <header>
                    <div class="header-content">
                        <div class="logo">
                            <div class="logo-text">
                                <h1>归朴</h1>
                                <p>关系智能体 · 紫色主题</p>
                            </div>
                        </div>
                        
                        <div style="display: flex; align-items: center; gap: 16px;">
                            <nav>
                                <button 
                                    class=${this.currentTab === 'dashboard' ? 'active' : ''}
                                    @click=${() => this.currentTab = 'dashboard'}
                                >
                                    仪表盘
                                </button>
                                <button 
                                    class=${this.currentTab === 'chat' ? 'active' : ''}
                                    @click=${() => this.currentTab = 'chat'}
                                >
                                    💬 聊天
                                </button>
                                <button 
                                    class=${this.currentTab === 'milestones' ? 'active' : ''}
                                    @click=${() => this.currentTab = 'milestones'}
                                >
                                    里程碑
                                </button>
                                <button 
                                    class=${this.currentTab === 'reports' ? 'active' : ''}
                                    @click=${() => this.currentTab = 'reports'}
                                >
                                    成长报告
                                </button>
                                <button 
                                    class=${this.currentTab === 'heart-to-heart' ? 'active' : ''}
                                    @click=${() => this.currentTab = 'heart-to-heart'}
                                >
                                    💛 谈心
                                </button>
                                <button 
                                    class=${this.currentTab === 'settings' ? 'active' : ''}
                                    @click=${() => this.currentTab = 'settings'}
                                >
                                    ⚙️ 设置
                                </button>
                            </nav>
                            
                            <div class="connection-status ${this.isConnected ? 'connected' : 'disconnected'}">
                                <span class="status-dot"></span>
                                <span>${this.isConnected ? '在线' : '断开'}</span>
                            </div>
                        </div>
                    </div>
                </header>
                
                <main>
                    ${this.currentTab === 'dashboard' ? html`<guipu-dashboard></guipu-dashboard>` : ''}
                    ${this.currentTab === 'chat' ? html`<guipu-chat .ws=${this.ws}></guipu-chat>` : ''}
                    ${this.currentTab === 'milestones' ? html`<guipu-milestones></guipu-milestones>` : ''}
                    ${this.currentTab === 'reports' ? html`<guipu-reports></guipu-reports>` : ''}
                    ${this.currentTab === 'heart-to-heart' ? html`<guipu-heart-to-heart></guipu-heart-to-heart>` : ''}
                    ${this.currentTab === 'settings' ? html`<guipu-settings></guipu-settings>` : ''}
                </main>
            </div>
        `
    }

    // 生命周期
    disconnectedCallback() {
        super.disconnectedCallback()
        this.ws.disconnect()
    }
}

customElements.define('guipu-app', GuipuApp)
