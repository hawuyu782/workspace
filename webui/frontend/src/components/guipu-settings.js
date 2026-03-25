/**
 * 归朴设置页面组件
 * 配置管理、数据导出导入、系统信息
 */
import { LitElement, html, css } from 'lit'

export class GuipuSettings extends LitElement {
    static properties = {
        settings: { type: Object },
        systemInfo: { type: Object },
        loading: { type: Boolean }
    }

    constructor() {
        super()
        this.settings = null
        this.systemInfo = null
        this.loading = true
        this._loadSettings()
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
        
        .section {
            background: white;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(124, 58, 237, 0.1);
            margin-bottom: 24px;
        }
        
        .section-title {
            font-size: 18px;
            font-weight: 600;
            color: #1f2937;
            margin: 0 0 16px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .setting-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 0;
            border-bottom: 1px solid #f3f4f6;
        }
        
        .setting-item:last-child {
            border-bottom: none;
        }
        
        .setting-label {
            font-size: 14px;
            color: #4b5563;
        }
        
        .setting-value {
            font-size: 14px;
            color: #1f2937;
            font-weight: 500;
        }
        
        .btn {
            padding: 10px 20px;
            background: linear-gradient(135deg, #7c3aed 0%, #5b21b6 100%);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 500;
            transition: all 0.2s ease;
            font-size: 14px;
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
        }
        
        .btn-secondary {
            background: white;
            color: #7c3aed;
            border: 1px solid #7c3aed;
        }
        
        .btn-group {
            display: flex;
            gap: 12px;
            margin-top: 16px;
        }
        
        .info-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
        }
        
        .info-card {
            background: #f9fafb;
            padding: 16px;
            border-radius: 8px;
        }
        
        .info-label {
            font-size: 12px;
            color: #6b7280;
            margin-bottom: 4px;
        }
        
        .info-value {
            font-size: 14px;
            color: #1f2937;
            font-weight: 500;
        }
        
        .loading {
            text-align: center;
            padding: 60px 20px;
            color: #9ca3af;
        }
    `

    async _loadSettings() {
        try {
            this.loading = true
            
            // 模拟设置数据
            this.settings = {
                webdav: {
                    enabled: true,
                    url: 'http://192.168.31.103:5005',
                    folder: '/传送/'
                },
                mattermost: {
                    enabled: true,
                    url: 'http://192.168.31.250:8065',
                    bot: 'system-bot'
                },
                feishu: {
                    enabled: true,
                    status: '优化中',
                    model: 'MiniMax-M2.7',
                    lastFix: '2026-03-18',
                    notes: '核心功能正常，飞书推送待排查'
                },
                model: {
                    default: 'minimax-cn/MiniMax-M2.7',
                    fallback: 'bailian/qwen3.5-plus'
                },
                heartbeat: {
                    enabled: true,
                    interval: '每小时'
                }
            }
            
            // 系统信息
            this.systemInfo = {
                version: '2.2 正式版',
                build: '2026-03-23',
                server: '飞爪服务器 (192.168.31.204)',
                python: '3.14',
                uptime: '3 天 5 小时',
                dataDir: '/归朴/return/shared-memory',
                status: '✅ 生产就绪 - 稳定版本'
            }
            
        } catch (error) {
            console.error('加载设置失败:', error)
        } finally {
            this.loading = false
        }
    }

    _handleExport() {
        alert('数据导出功能开发中...')
    }

    _handleImport() {
        alert('数据导入功能开发中...')
    }

    render() {
        if (this.loading) {
            return html`
                <div class="container">
                    <div class="loading">
                        <div style="font-size: 48px; margin-bottom: 16px;">⚙️</div>
                        <p>正在加载设置...</p>
                    </div>
                </div>
            `
        }

        return html`
            <div class="container">
                <div class="section">
                    <h2 class="section-title">⚙️ 系统设置</h2>
                    
                    <div class="setting-item">
                        <span class="setting-label">WebDAV 文件传输</span>
                        <span class="setting-value">${this.settings?.webdav?.enabled ? '✅ 已启用' : '❌ 未启用'}</span>
                    </div>
                    
                    <div class="setting-item">
                        <span class="setting-label">WebDAV 地址</span>
                        <span class="setting-value">${this.settings?.webdav?.url || '-'}</span>
                    </div>
                    
                    <div class="setting-item">
                        <span class="setting-label">Mattermost 通道</span>
                        <span class="setting-value">${this.settings?.mattermost?.enabled ? '✅ 已启用' : '❌ 未启用'}</span>
                    </div>
                    
                    <div class="setting-item">
                        <span class="setting-label">飞书通道</span>
                        <span class="setting-value">${this.settings?.feishu?.enabled ? '✅ 优化中' : '❌ 未启用'}</span>
                    </div>
                    
                    ${this.settings?.feishu?.enabled ? html`
                    <div class="setting-item">
                        <span class="setting-label">飞书模型</span>
                        <span class="setting-value">${this.settings?.feishu?.model || '-'}</span>
                    </div>
                    
                    <div class="setting-item">
                        <span class="setting-label">最后修复</span>
                        <span class="setting-value">${this.settings?.feishu?.lastFix || '-'}</span>
                    </div>
                    
                    <div class="setting-item">
                        <span class="setting-label">状态说明</span>
                        <span class="setting-value" style="font-size: 12px; color: #6b7280;">${this.settings?.feishu?.notes || '-'}</span>
                    </div>
                    ` : ''}
                    
                    <div class="setting-item">
                        <span class="setting-label">默认模型</span>
                        <span class="setting-value">${this.settings?.model?.default || '-'}</span>
                    </div>
                    
                    <div class="setting-item">
                        <span class="setting-label">心跳定时任务</span>
                        <span class="setting-value">${this.settings?.heartbeat?.enabled ? '✅ 已启用' : '❌ 未启用'}</span>
                    </div>
                </div>
                
                <div class="section">
                    <h2 class="section-title">📊 系统信息</h2>
                    
                    <div class="info-grid">
                        <div class="info-card">
                            <div class="info-label">归朴版本</div>
                            <div class="info-value">${this.systemInfo?.version || '-'}</div>
                        </div>
                        
                        <div class="info-card">
                            <div class="info-label">构建日期</div>
                            <div class="info-value">${this.systemInfo?.build || '-'}</div>
                        </div>
                        
                        <div class="info-card">
                            <div class="info-label">服务器</div>
                            <div class="info-value">${this.systemInfo?.server || '-'}</div>
                        </div>
                        
                        <div class="info-card">
                            <div class="info-label">Python 版本</div>
                            <div class="info-value">${this.systemInfo?.python || '-'}</div>
                        </div>
                        
                        <div class="info-card">
                            <div class="info-label">运行时间</div>
                            <div class="info-value">${this.systemInfo?.uptime || '-'}</div>
                        </div>
                        
                        <div class="info-card">
                            <div class="info-label">数据目录</div>
                            <div class="info-value" style="font-size: 11px;">${this.systemInfo?.dataDir || '-'}</div>
                        </div>
                        
                        <div class="info-card" style="grid-column: span 2;">
                            <div class="info-label">状态</div>
                            <div class="info-value" style="color: #10b981; font-weight: bold;">${this.systemInfo?.status || '-'}</div>
                        </div>
                    </div>
                </div>
                
                <div class="section">
                    <h2 class="section-title">💾 数据管理</h2>
                    
                    <p style="color: #6b7280; font-size: 14px; margin-bottom: 16px;">
                        导出或导入归朴的所有数据，包括对话、心跳、里程碑、谈心记录等
                    </p>
                    
                    <div class="btn-group">
                        <button class="btn" @click=${() => this._handleExport()}>
                            📤 导出数据
                        </button>
                        <button class="btn btn-secondary" @click=${() => this._handleImport()}>
                            📥 导入数据
                        </button>
                    </div>
                </div>
            </div>
        `
    }
}

customElements.define('guipu-settings', GuipuSettings)
