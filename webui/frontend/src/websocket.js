/**
 * 归朴 WebSocket 客户端
 * 实现与归朴后端的双向通信
 */

export class GuipuWebSocket {
    constructor(url = 'ws://192.168.31.204:8765') {
        this.url = url
        this.ws = null
        this.reconnectAttempts = 0
        this.maxReconnectAttempts = 5
        this.reconnectDelay = 3000
        this.listeners = new Map()
        this.isConnected = false
    }

    // 连接 WebSocket
    connect() {
        return new Promise((resolve, reject) => {
            try {
                this.ws = new WebSocket(this.url)

                this.ws.onopen = () => {
                    this.isConnected = true
                    this.reconnectAttempts = 0
                    console.log('🦞 WebSocket 已连接')
                    this.emit('open')
                    resolve()
                }

                this.ws.onclose = (event) => {
                    this.isConnected = false
                    console.log('❌ WebSocket 已断开', event.code, event.reason)
                    this.emit('close', event)
                    this.attemptReconnect()
                }

                this.ws.onerror = (error) => {
                    console.error('WebSocket 错误:', error)
                    this.emit('error', error)
                    reject(error)
                }

                this.ws.onmessage = (event) => {
                    try {
                        const data = JSON.parse(event.data)
                        console.log('📩 收到消息:', data.type, data)
                        this.emit('message', data)
                    } catch (e) {
                        console.error('解析消息失败:', e)
                        this.emit('message', { type: 'raw', data: event.data })
                    }
                }

            } catch (error) {
                console.error('创建 WebSocket 失败:', error)
                reject(error)
            }
        })
    }

    // 断开连接
    disconnect() {
        if (this.ws) {
            this.ws.close()
            this.ws = null
        }
        this.isConnected = false
    }

    // 发送消息
    send(data) {
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
            console.error('WebSocket 未连接，无法发送消息')
            return false
        }
        
        const message = typeof data === 'string' ? data : JSON.stringify(data)
        this.ws.send(message)
        console.log('📤 发送消息:', message)
        return true
    }

    // 发送聊天消息
    async sendMessage(message, context = []) {
        const runId = `run_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
        
        return new Promise((resolve, reject) => {
            const handler = (data) => {
                if (data.runId === runId) {
                    if (data.type === 'chat.ack') {
                        resolve({ type: 'ack', data })
                    } else if (data.type === 'chat.done') {
                        this.off('message', handler)
                        resolve({ type: 'done', data })
                    }
                }
            }
            
            this.on('message', handler)
            
            this.send({
                type: 'chat.send',
                runId: runId,
                message: message,
                context: context.slice(-50) // 最近 50 条对话
            })
            
            // 超时处理
            setTimeout(() => {
                this.off('message', handler)
                reject(new Error('消息发送超时'))
            }, 60000)
        })
    }

    // 尝试重连
    attemptReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('达到最大重连次数，放弃重连')
            this.emit('max-reconnect')
            return
        }

        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts)
        this.reconnectAttempts++
        
        console.log(`⏳ ${delay/1000}秒后尝试第${this.reconnectAttempts}次重连...`)
        
        setTimeout(() => {
            console.log('🔄 尝试重连...')
            this.connect().catch(console.error)
        }, delay)
    }

    // 事件监听
    on(event, callback) {
        if (!this.listeners.has(event)) {
            this.listeners.set(event, [])
        }
        this.listeners.get(event).push(callback)
    }

    off(event, callback) {
        if (!this.listeners.has(event)) return
        
        const callbacks = this.listeners.get(event)
        const index = callbacks.indexOf(callback)
        if (index > -1) {
            callbacks.splice(index, 1)
        }
    }

    emit(event, data) {
        if (!this.listeners.has(event)) return
        
        this.listeners.get(event).forEach(callback => {
            try {
                callback(data)
            } catch (error) {
                console.error(`事件 ${event} 回调错误:`, error)
            }
        })
    }

    // 获取连接状态
    getState() {
        return {
            isConnected: this.isConnected,
            reconnectAttempts: this.reconnectAttempts,
            readyState: this.ws?.readyState ?? WebSocket.CLOSED
        }
    }
}

// WebSocket 状态常量
GuipuWebSocket.CONNECTING = WebSocket.CONNECTING
GuipuWebSocket.OPEN = WebSocket.OPEN
GuipuWebSocket.CLOSING = WebSocket.CLOSING
GuipuWebSocket.CLOSED = WebSocket.CLOSED
