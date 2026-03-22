/**
 * 归朴聊天组件 - 使用 WebSocket 实时通信
 */
import { LitElement, html, css } from 'lit'

export class GuipuChat extends LitElement {
    static properties = {
        ws: { type: Object },
        messages: { type: Array },
        inputMessage: { type: String },
        isStreaming: { type: Boolean },
        autoScroll: { type: Boolean }
    }

    constructor() {
        super()
        this.messages = []
        this.inputMessage = ''
        this.isStreaming = false
        this.autoScroll = true
        this._currentRunId = null
        this._messageHandler = null
        this._sendMessageTimeout = null
        this.uploadAttachments = []  // 待上传的附件
    }

    static styles = css`
        :host {
            display: flex;
            flex-direction: column;
            height: 600px;
        }
        
        .chat-container {
            display: flex;
            flex-direction: column;
            height: 100%;
        }
        
        .messages-container {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            display: flex;
            flex-direction: column;
        }
        
        .message {
            max-width: fit-content;
            padding: 6px 0;
            margin: 6px 0;
            line-height: 1.6;
            word-wrap: break-word;
            white-space: pre-wrap;
            animation: fadeIn 0.3s ease;
            font-size: 14px;
            background: transparent !important;
            box-shadow: none !important;
            border: none !important;
            border-radius: 0 !important;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(5px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .message.user {
            color: #7c3aed;
            align-self: flex-end;
        }
        
        .message.assistant {  /* 修复：使用 'assistant' 类名 */
            color: #1f2937;
            align-self: flex-start;
        }
        
        .message.system {
            background: #f3f4f6;
            color: #6b7280;
            align-self: center;
            font-size: 12px;
            padding: 8px 16px;
        }
        
        .typing-indicator {
            display: flex;
            gap: 3px;
            padding: 4px 0;
            align-self: flex-start;
        }
        
        .typing-dot {
            width: 5px;
            height: 5px;
            border-radius: 50%;
            background: #9ca3af;
            animation: bounce 1.4s infinite ease-in-out both;
        }
        
        .typing-dot:nth-child(1) { animation-delay: -0.32s; }
        .typing-dot:nth-child(2) { animation-delay: -0.16s; }
        
        @keyframes bounce {
            0%, 80%, 100% { transform: scale(0); }
            40% { transform: scale(1); }
        }
        
        .input-area {
            border-top: 1px solid #e5e7eb;
            padding: 20px;
            background: #f9fafb;
            border-radius: 0 0 12px 12px;
        }
        
        .input-wrapper {
            display: flex;
            gap: 12px;
            align-items: flex-end;
            position: relative;
        }
        
        .attachment-btn {
            padding: 8px 12px;
            background: transparent;
            color: #7c3aed;
            border: 1px solid #7c3aed;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.2s ease;
        }
        
        .attachment-btn:hover {
            background: #f3e8ff;
        }
        
        .attachment-list {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            margin-bottom: 8px;
        }
        
        .attachment-item {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 6px 10px;
            background: #f3e8ff;
            border-radius: 6px;
            font-size: 12px;
            color: #7c3aed;
        }
        
        .attachment-remove {
            cursor: pointer;
            color: #9ca3af;
            font-size: 14px;
        }
        
        .attachment-remove:hover {
            color: #ef4444;
        }
        
        #fileInput {
            display: none;
        }
        
        textarea {
            flex: 1;
            padding: 8px 12px;
            border: 1px solid #d1d5db;
            border-radius: 8px;
            resize: none;
            font-family: inherit;
            font-size: 14px;
            line-height: 1.6;
            transition: all 0.2s ease;
            min-height: 36px;
            max-height: 160px;
        }
        
        textarea:focus {
            outline: none;
            border-color: #7c3aed;
            box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.1);
        }
        
        button {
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
        
        button:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
        }
        
        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .quick-commands {
            display: flex;
            gap: 8px;
            margin-top: 12px;
        }
        
        .quick-command {
            padding: 6px 12px;
            background: #f3e8ff;
            color: #7c3aed;
            border: 1px solid #e9d5ff;
            border-radius: 8px;
            font-size: 12px;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        
        .quick-command:hover {
            background: #e9d5ff;
        }
    `

    connectedCallback() {
        super.connectedCallback()
        // 组件连接到 DOM 时加载历史
        this._loadHistory()
        console.log('🔌 组件已连接')
    }

    async _loadHistory() {
        try {
            const saved = localStorage.getItem('guipu_chat_history')
            if (saved) {
                const messages = JSON.parse(saved)
                this.messages = messages
                console.log('📚 从 localStorage 加载历史:', messages.length, '条')
            } else {
                console.log('📭 没有本地历史')
            }
        } catch (error) {
            console.error('❌ 加载历史失败:', error)
            this.messages = []
        }
    }

    _saveHistory() {
        try {
            if (this.messages && this.messages.length > 0) {
                localStorage.setItem('guipu_chat_history', JSON.stringify(this.messages))
                console.log('💾 已保存历史:', this.messages.length, '条')
            }
        } catch (error) {
            console.error('❌ 保存历史失败:', error)
        }
    }

    _resetStreaming() {
        // 重置流式状态
        this.isStreaming = false
        if (this._sendMessageTimeout) {
            clearTimeout(this._sendMessageTimeout)
            this._sendMessageTimeout = null
        }
        console.log('🔄 流式状态已重置')
    }

    disconnectedCallback() {
        super.disconnectedCallback()
        console.log('🔌 组件断开连接')
        // 保存历史
        this._saveHistory()
        // 清理定时器
        if (this._sendMessageTimeout) {
            clearTimeout(this._sendMessageTimeout)
        }
        // 清理监听器
        if (this._messageHandler) {
            this.ws.off('message', this._messageHandler)
        }
    }

    async _sendMessage() {
        const content = this.inputMessage.trim()
        if (!content || !this.ws || !this.ws.isConnected) return

        // 添加用户消息
        const userMessage = {
            role: 'user',
            content: content,
            timestamp: new Date().toISOString()
        }
        this.messages = [...this.messages, userMessage]
        this._saveHistory()

        // 清空输入框
        this.inputMessage = ''

        // 添加占位助手消息（用于流式更新）
        const assistantMessage = {
            role: 'assistant',  // 修复：使用 'assistant' 而不是 'xiaozhua'
            content: '',
            timestamp: new Date().toISOString(),
            isStreaming: true
        }
        this.messages = [...this.messages, assistantMessage]
        this.isStreaming = true
        this._currentRunId = `run_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

        console.log('📤 发送消息:', content, 'runId:', this._currentRunId)

        // 处理附件
        let messageWithAttachments = content
        if (this.uploadAttachments.length > 0) {
            messageWithAttachments += '\n\n[附件内容]:'
            for (let att of this.uploadAttachments) {
                messageWithAttachments += `\n\n📎 ${att.name}:\n${att.content}`
            }
            console.log('📎 添加附件:', this.uploadAttachments.length, '个')
        }
        
        // 通过 WebSocket 发送
        this.ws.send({
            type: 'chat.send',
            runId: this._currentRunId,
            message: messageWithAttachments,
            // 修复：确保 role 是 'user' 或 'assistant'
            context: this.messages.slice(-50).map(m => ({ 
                role: m.role === 'xiaozhua' ? 'assistant' : m.role, 
                content: m.content 
            }))
        })
        
        // 清空附件
        this.uploadAttachments = []
        
        console.log('📡 消息已发送，等待响应...')
        
        // 移除旧的监听器（避免重复处理）
        if (this._messageHandler) {
            this.ws.off('message', this._messageHandler)
        }
        
        // 监听流式响应
        const messageHandler = (data) => {
            console.log('📩 收到响应:', data.type, data.runId)
            
            if (data.runId === this._currentRunId) {
                if (data.type === 'chat.chunk') {
                    const lastMsg = this.messages[this.messages.length - 1]
                    if (lastMsg && lastMsg.role === 'assistant') {
                        lastMsg.content += data.content
                        this.messages = [...this.messages]
                        this._scrollToBottom()
                    }
                } else if (data.type === 'chat.done') {
                    console.log('✅ 收到完成信号')
                    // 重置最后一条消息的 isStreaming 状态
                    const lastMsg = this.messages[this.messages.length - 1]
                    if (lastMsg) {
                        lastMsg.isStreaming = false
                        this.messages = [...this.messages]
                        console.log('📝 消息完成:', lastMsg.content.substring(0, 50))
                    }
                    this._resetStreaming()
                    if (this._messageHandler) {
                        this.ws.off('message', this._messageHandler)
                    }
                } else if (data.type === 'chat.error') {
                    console.error('❌ 收到错误:', data.message)
                    // 重置最后一条消息的 isStreaming 状态
                    const lastMsg = this.messages[this.messages.length - 1]
                    if (lastMsg) {
                        lastMsg.content = '❌ 错误：' + data.message
                        lastMsg.isStreaming = false
                        this.messages = [...this.messages]
                    }
                    this._resetStreaming()
                    if (this._messageHandler) {
                        this.ws.off('message', this._messageHandler)
                    }
                }
            }
        }
        
        // 保存监听器引用
        this._messageHandler = messageHandler
        this.ws.on('message', messageHandler)
        
        // 设置超时（30 秒后自动重置状态）
        if (this._sendMessageTimeout) {
            clearTimeout(this._sendMessageTimeout)
        }
        this._sendMessageTimeout = setTimeout(() => {
            console.log('⏰ 响应超时，重置状态')
            this._resetStreaming()
        }, 30000)
    }

    _scrollToBottom() {
        if (!this.autoScroll) return
        
        requestAnimationFrame(() => {
            const container = this.shadowRoot?.querySelector('.messages-container')
            if (container) {
                container.scrollTop = container.scrollHeight
            }
        })
    }

    _handleKeydown(event) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault()
            this._sendMessage()
        }
    }

    _triggerFileSelect() {
        // 在 Shadow DOM 中查找 file input
        const fileInput = this.shadowRoot?.getElementById('fileInput')
        if (fileInput) {
            fileInput.click()
        }
    }

    _handleFileSelect(event) {
        const files = event.target.files
        if (!files || files.length === 0) return
        
        for (let file of files) {
            // 限制文件大小（最大 1MB）
            if (file.size > 1024 * 1024) {
                alert(`文件 ${file.name} 超过 1MB 限制`)
                continue
            }
            
            // 读取文件内容
            const reader = new FileReader()
            reader.onload = (e) => {
                this.uploadAttachments.push({
                    name: file.name,
                    type: file.type,
                    content: e.target.result
                })
                this.requestUpdate()
            }
            reader.readAsText(file)
        }
        
        // 清空 input，允许重复选择同一文件
        event.target.value = ''
    }

    _removeAttachment(index) {
        this.uploadAttachments.splice(index, 1)
        this.requestUpdate()
    }

    render() {
        return html`
            <div class="chat-container">
                <div class="messages-container">
                    ${this.messages.length === 0 ? html`
                        <div style="text-align: center; color: #9ca3af; margin-top: 100px;">
                            <p>🦞 和小爪开始聊天吧！</p>
                            <p style="font-size: 12px; margin-top: 8px;">试试说："你好" 或 "/心跳"</p>
                        </div>
                    ` : ''}
                    
                    ${this.messages.map((msg, index) => html`
                        <div class="message ${msg.role === 'xiaozhua' ? 'assistant' : msg.role}">
                            ${msg.content}
                            ${msg.isStreaming && index === this.messages.length - 1 ? html`
                                <div class="typing-indicator">
                                    <span class="typing-dot"></span>
                                    <span class="typing-dot"></span>
                                    <span class="typing-dot"></span>
                                </div>
                            ` : ''}
                        </div>
                    `)}
                </div>
                
                <div class="input-area">
                    <!-- 附件列表 -->
                    ${this.uploadAttachments.length > 0 ? html`
                        <div class="attachment-list">
                            ${this.uploadAttachments.map((att, index) => html`
                                <div class="attachment-item">
                                    <span>📎 ${att.name}</span>
                                    <span class="attachment-remove" @click=${() => this._removeAttachment(index)}>×</span>
                                </div>
                            `)}
                        </div>
                    ` : ''}
                    
                    <div class="input-wrapper">
                        <input 
                            type="file" 
                            id="fileInput" 
                            @change=${this._handleFileSelect}
                            accept=".txt,.md,.json,.csv,.py,.js"
                        />
                        <button 
                            class="attachment-btn"
                            @click=${this._triggerFileSelect}
                            title="上传附件"
                        >
                            📎
                        </button>
                        <textarea
                            .value=${this.inputMessage}
                            @input=${(e) => this.inputMessage = e.target.value}
                            @keydown=${this._handleKeydown}
                            placeholder="和小爪聊天...（支持上传 txt/md/json 等文本文件）"
                            rows="1"
                            ?disabled=${!this.ws?.isConnected}
                        ></textarea>
                        <button 
                            @click=${() => this._sendMessage()}
                            ?disabled=${!this.inputMessage.trim() && this.uploadAttachments.length === 0 || !this.ws?.isConnected}
                        >
                            发送
                        </button>
                    </div>
                    
                    <div class="quick-commands">
                        <span class="quick-command" @click=${() => this.inputMessage = '/心跳'}>/心跳</span>
                        <span class="quick-command" @click=${() => this.inputMessage = '/里程碑'}>/里程碑</span>
                        <span class="quick-command" @click=${() => this.inputMessage = '/报告'}>/报告</span>
                    </div>
                </div>
            </div>
        `
    }

    updated() {
        this._scrollToBottom()
    }
}

customElements.define('guipu-chat', GuipuChat)
