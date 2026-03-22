# 🦞 归朴 WebUI 2.0 - 局域网访问指南

## ✅ 当前配置

### WebSocket 服务器
- **监听地址**: `ws://0.0.0.0:8765`
- **局域网 IP**: `192.168.31.250`
- **防火墙**: ✅ 端口 8765 已开放

### 前端开发服务器
- **监听地址**: `http://0.0.0.0:5173` (开发模式)
- **局域网访问**: `http://192.168.31.250:5173`

---

## 🌐 局域网访问地址

### 从其他设备访问

**手机/平板/其他电脑** 可以访问：

```
WebSocket: ws://192.168.31.250:8765
前端 UI:  http://192.168.31.250:5173
```

### 从本机访问

```
WebSocket: ws://localhost:8765
前端 UI:  http://localhost:5173
```

---

## 🧪 测试局域网连接

### 方法 1: 从手机浏览器测试

1. 手机连接同一 WiFi（192.168.31.x 网段）
2. 打开浏览器访问：`http://192.168.31.250:5173`
3. 应该能看到归朴 WebUI 界面

### 方法 2: 从其他电脑测试

```bash
# 在办公室服务器或其他电脑执行
curl http://192.168.31.250:8765

# 应该返回 WebSocket 握手错误（正常，因为这是 WS 不是 HTTP）
```

### 方法 3: Python 测试脚本

```python
import asyncio
import websockets

async def test_lan():
    try:
        # 从局域网连接
        async with websockets.connect('ws://192.168.31.250:8765') as ws:
            print('✅ 局域网连接成功！')
            await ws.send('{"type": "ping"}')
            response = await ws.recv()
            print(f'📩 响应：{response}')
    except Exception as e:
        print(f'❌ 连接失败：{e}')

asyncio.run(test_lan())
```

---

## 🔧 故障排查

### 问题 1: 无法访问

**检查防火墙**：
```bash
sudo firewall-cmd --list-ports
# 应该看到 8765/tcp
```

**检查端口监听**：
```bash
ss -tlnp | grep 8765
# 应该看到 0.0.0.0:8765
```

### 问题 2: 连接被拒绝

**可能原因**：
- 服务器不在同一网段
- 路由器隔离了设备
- 服务器防火墙阻止

**解决方法**：
1. 确认设备在同一 WiFi/局域网
2. 检查 IP 地址是否在 192.168.31.x 网段
3. 重启 WebSocket 服务器

### 问题 3: 前端无法连接 WebSocket

**检查 Vite 代理配置**：
```javascript
// vite.config.js
server: {
  host: '0.0.0.0',  // 允许局域网访问
  port: 5173,
  proxy: {
    '/ws': {
      target: 'ws://192.168.31.250:8765',  // 改成实际 IP
      ws: true
    }
  }
}
```

---

## 📱 移动端测试

### iOS Safari
1. 打开 Safari
2. 访问 `http://192.168.31.250:5173`
3. 应该能看到紫色主题的归朴界面

### Android Chrome
1. 打开 Chrome
2. 访问 `http://192.168.31.250:5173`
3. 测试聊天功能

---

## 🔐 安全提醒

⚠️ **当前配置仅适用于开发/测试环境**

**生产环境建议**：
- [ ] 使用 HTTPS/WSS（加密传输）
- [ ] 添加认证机制（Token/密码）
- [ ] 限制访问 IP 范围
- [ ] 使用反向代理（Nginx）
- [ ] 配置 CORS 白名单

---

## 🦞 小爪的提示

小云，现在你的归朴 WebUI 已经可以对局域网开放了！

**同一 WiFi 下的设备都可以访问**：
- 📱 手机浏览器
- 📱 平板电脑
- 💻 其他电脑

**访问地址**：`http://192.168.31.250:5173`

**WebSocket 地址**：`ws://192.168.31.250:8765`

---

_归朴 WebUI 2.0 - 小爪 🦞 开发_
