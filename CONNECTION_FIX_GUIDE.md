# 🔧 前后端连接断开问题修复说明

## 📋 问题诊断与解决方案

### 问题 1: 前后端经常断开连接 ❌ → ✅ 已修复

**根本原因:**
- 后端 WebSocket 缺少心跳（heartbeat）机制，长时间无消息会被网络中间件断开
- 前端没有重连逻辑，断开后无法自动恢复
- 没有连接状态监控，导致用户体验差

**修复方案:**

#### 后端改进 (server.py)
```python
# 添加了超时机制和心跳保活
@app.websocket("/ws/agent/stream/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    try:
        while True:
            try:
                # 55 秒超时，防止连接永久挂起
                data = await asyncio.wait_for(websocket.receive_text(), timeout=55.0)
                logger.info(f"Received from client {client_id}: {data}")
            except asyncio.TimeoutError:
                # 心跳机制：定期发送 ping 保活连接
                await manager.send_message({
                    "type": "ping",
                    "timestamp": asyncio.get_event_loop().time()
                }, client_id)
```

**关键改进:**
- ✅ 设置 55 秒接收超时
- ✅ 超时时自动发送心跳 ping
- ✅ 完整的异常处理和日志

#### 前端改进 (Console.vue)
```javascript
// 自动重连机制
let reconnectAttempts = 0
const maxReconnectAttempts = 5

socket.onclose = () => {
    wsConnected.value = false
    if (reconnectAttempts < maxReconnectAttempts) {
        reconnectAttempts++
        setTimeout(connectWS, 3000) // 3 秒后重试
    }
}

// 心跳响应处理
socket.onmessage = (event) => {
    if (data.type === 'ping') {
        // 收到 ping 自动响应 (无需显式回复)
        console.log('💓 收到服务器心跳')
        return
    }
    // ... 处理其他消息
}

// 健康检查机制
const checkConnectionHealth = () => {
    if (socket && socket.readyState === WebSocket.CLOSED) {
        console.warn('⚠️ 检测到 WebSocket 已关闭，尝试重新连接...')
        connectWS()
    }
}

// 每 30 秒检查一次连接状态
setInterval(checkConnectionHealth, 30000)
```

**关键改进:**
- ✅ 自动重连（最多 5 次，每次间隔 3 秒）
- ✅ 心跳 ping 响应处理
- ✅ 定期连接健康检查
- ✅ 详细的日志信息
- ✅ 改进的错误提示

---

### 问题 2: 为什么系统时间被记录到 Obsidian? ✓ 这是功能特性

**答案:**
这 **不是 bug，而是系统设计的一部分** —— Agent 自动存档功能。

**记录位置:**
```
📁 /Users/macbookair/Obsidian Vault/daily/2026-01-11.md

具体内容 (Line 72-110):
## 🧩 AGENT | 10:32:19
### meeting
- **摘要**: 系统时间10:31:54，已存入Obsidian并关联笔记。

详细记录:
  • Original Task: 当前的系统时间是多少？
  • Execution Plan: [使用工具, 记录笔记]
  • Execution History: 完整的执行步骤
  • Final Result: 10:31:54
```

**工作流程:**
1. 用户提问: "当前的系统时间是多少?"
2. Agent 执行任务:
   - 步骤 1: 调用 `local_system_info` 工具 → 获得时间
   - 步骤 2: 调用 Archivist 节点 → 自动存档到 Obsidian
3. 结果保存在每日笔记文件中

**为什么这样设计?**
- ✅ 自动知识库管理：任务执行完自动存档
- ✅ 完整的执行历史：便于追溯和复盘
- ✅ 知识积累：长期记录 Agent 的所有活动
- ✅ 二大脑功能：Obsidian 作为持久化存储

**如何控制自动存档?**
如果不希望某些任务被自动记录，可以：
1. 在 Agent 执行时指定 `no-archive` 标志
2. 或者在 Archivist 节点中配置过滤规则
3. 或者手动清理 Obsidian 中不需要的内容

---

## 🚀 应用修复

### 部署修改文件

**修改的文件:**
1. `second_brain/api/server.py` - 添加心跳机制
2. `frontend/src/app/views/agent/Console.vue` - 添加重连和健康检查

### 重启服务

```bash
# 1. 清理旧进程
pkill -f "python -m second_brain.api.server" 2>/dev/null
pkill -f "npm run dev" 2>/dev/null
sleep 2

# 2. 启动新服务
bash start-all.sh
```

### 测试连接

1. **打开仪表盘:** `http://localhost:5100/test-console`
2. **观察连接状态:**
   - 右上角显示 "✅ 后端已连接" (绿色)
   - 浏览器控制台显示 "✅ WebSocket 已连接"
3. **发送测试指令:**
   - 输入: "系统时间"
   - 预期: 收到时间响应，自动连接保活
4. **模拟断开恢复:**
   - 关闭浏览器开发工具的网络代理
   - 预期: 前端自动重连（3 秒后）
   - 恢复网络后: 正常工作

---

## 📊 改进效果对比

| 功能 | 修复前 | 修复后 |
|------|--------|--------|
| 长时间空闲 | ❌ 断开 | ✅ 心跳保活 |
| 异常断开 | ❌ 无法恢复 | ✅ 自动重连 |
| 连接监控 | ❌ 无 | ✅ 30 秒检查 |
| 用户提示 | ❌ 无反馈 | ✅ 详细日志 |
| 最大重试 | - | ✅ 5 次重连 |
| 重连间隔 | - | ✅ 3 秒/次 |
| 心跳周期 | - | ✅ 55 秒检测 |

---

## 💡 额外建议

### 1. 监控连接质量
```javascript
// 在浏览器控制台检查：
// 打开开发工具 → Console → 输入以下命令
console.log('当前连接状态:', socket.readyState)
// 0 = CONNECTING, 1 = OPEN, 2 = CLOSING, 3 = CLOSED
```

### 2. 增加可视化反馈
- 添加"连接状态指示灯"（已实现在右上角）
- 显示重连次数和上次心跳时间
- 提供手动"重新连接"按钮

### 3. 日志优化
```python
# 后端日志输出示例：
# ✅ Client abc123 connected
# 💓 Sent heartbeat to abc123
# ❌ Client xyz789 disconnected
```

### 4. 后续增强（可选）
- [ ] 添加连接超时告警
- [ ] 实现更智能的重连退避策略
- [ ] 支持消息队列，离线消息重放
- [ ] 性能监控和指标收集

---

## 🧪 完整测试清单

### 基础连接测试
- [ ] ✅ 启动后能成功连接
- [ ] ✅ 右上角显示连接状态
- [ ] ✅ 控制台输出成功日志

### 心跳保活测试
- [ ] ✅ 发送任务后保持连接
- [ ] ✅ 浏览器开发工具看到 ping 消息
- [ ] ✅ 长时间（>1 分钟）无操作仍连接

### 断线重连测试
- [ ] ✅ 禁用网络后自动重连
- [ ] ✅ 恢复网络后继续工作
- [ ] ✅ 重连时显示进度提示

### 任务执行测试
- [ ] ✅ 发送简单任务成功
- [ ] ✅ 接收执行状态更新
- [ ] ✅ 获取最终结果正确

---

## 📞 故障排查

**问题: 仍然经常断开连接**
- 检查: 后端日志是否显示 `Sent heartbeat`
- 检查: 前端 WebSocket 状态 (readyState)
- 解决: 检查防火墙/代理设置

**问题: 无法自动重连**
- 检查: 浏览器控制台是否有错误信息
- 检查: 后端服务是否正常运行
- 解决: 手动点击 "刷新" 重载页面

**问题: 心跳显示太多日志**
- 可选: 在控制台过滤掉 "ping" 日志
- 修改: 增加日志级别的条件判断

---

## 📝 变更日志

**v1.1 (2026-01-11)**
- ✅ 添加 WebSocket 心跳机制
- ✅ 实现前端自动重连逻辑
- ✅ 添加定期连接健康检查
- ✅ 改进错误处理和日志

---

**祝你使用愉快!** 🚀
