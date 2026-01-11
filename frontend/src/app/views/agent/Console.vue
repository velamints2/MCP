<template>
  <div style="padding: 24px; background: #fff; min-height: 100vh; color: black !important;">
    <n-card title="Shadow Clerk - 影子员工控制台">
      <template #header-extra>
        <n-tag :type="wsConnected ? 'success' : 'error'">
          {{ wsConnected ? '后端已连接' : '连接断开' }}
        </n-tag>
      </template>
      
      <div v-if="!currentTask" class="chat-placeholder">
        <n-result status="info" title="控制台准备就绪" description="请输入指令开始任务">
          <template #footer>
            <n-input-group>
              <n-input placeholder="输入任务指令 (例如: 查看集群 GPU 状态)" v-model:value="msg" @keyup.enter="send" />
              <n-button type="primary" @click="send" :loading="loading">发送指令</n-button>
            </n-input-group>
          </template>
        </n-result>
      </div>

      <div v-else style="margin-top: 20px;">
        <n-space vertical size="large">
          <n-alert :title="'任务 ID: ' + currentTask.id" type="info">
            {{ currentStatus }}
          </n-alert>
          
          <n-steps :current="currentStep" :status="stepStatus">
            <n-step title="规划" description="任务分解" />
            <n-step title="执行" description="工具调用" />
            <n-step title="总结" description="生成答复" />
          </n-steps>

          <n-collapse default-expanded-names="1">
            <n-collapse-item title="执行日志" name="1">
              <n-log :log="logs" />
            </n-collapse-item>
          </n-collapse>

          <div v-if="result" class="result-box">
             <n-divider>最终结果</n-divider>
             <div style="background: #f9f9f9; padding: 15px; border-radius: 4px; white-space: pre-wrap;">
               {{ result }}
             </div>
             <n-button style="margin-top: 10px" @click="reset">开始新任务</n-button>
          </div>
        </n-space>
      </div>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useMessage } from 'naive-ui'

const msg = ref('')
const loading = ref(false)
const wsConnected = ref(false)
const currentTask = ref(null)
const currentStatus = ref('等待中...')
const currentStep = ref(1)
const stepStatus = ref('process')
const logs = ref('')
const result = ref('')
const sessionId = 'session_' + Math.random().toString(36).substr(2, 9)

let socket = null
let reconnectAttempts = 0
const maxReconnectAttempts = 5
const reconnectDelay = 3000 // 3 秒重连间隔

const connectWS = () => {
  try {
    socket = new WebSocket(`ws://127.0.0.1:8000/ws/agent/stream/${sessionId}`)
    
    socket.onopen = () => {
      wsConnected.value = true
      reconnectAttempts = 0 // 重置重连计数
      console.log('✅ WebSocket 已连接')
      logs.value += '[SYSTEM] WebSocket 连接成功\n'
    }
    
    socket.onclose = () => {
      wsConnected.value = false
      console.log('❌ WebSocket 已断开，准备重连...')
      logs.value += `[SYSTEM] WebSocket 已断开 (尝试: ${reconnectAttempts + 1}/${maxReconnectAttempts})\n`
      
      // 自动重连逻辑
      if (reconnectAttempts < maxReconnectAttempts) {
        reconnectAttempts++
        setTimeout(connectWS, reconnectDelay)
      } else {
        logs.value += '[ERROR] 连接失败，已达最大重试次数。请刷新页面重试。\n'
        currentStatus.value = '❌ 无法连接到后端服务'
      }
    }
    
    socket.onerror = (error) => {
      console.error('❌ WebSocket 错误:', error)
      logs.value += `[ERROR] WebSocket 错误: ${error}\n`
      currentStatus.value = '❌ 连接异常'
    }
    
    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        
        // 处理心跳 ping 消息
        if (data.type === 'ping') {
          // 前端收到 ping，隐式发送 pong（无需显式回复）
          console.log('💓 收到服务器心跳')
          return
        }
        
        if (data.type === 'status') {
          currentStatus.value = data.data
          logs.value += `[STATUS] ${data.data}\n`
        } else if (data.type === 'update') {
          if (data.node === 'planner') {
            currentStep.value = 1
            logs.value += `[PLAN] 计划步骤: ${data.data.plan.join(', ')}\n`
          } else if (data.node === 'executor') {
            currentStep.value = 2
            const hist = data.data.history
            if (hist && hist.length > 0) {
              const last = hist[hist.length - 1]
              logs.value += `[EXE] 工具: ${last.tool} -> ${last.status}\n`
            }
          } else if (data.node === 'summarizer') {
            currentStep.value = 3
            result.value = data.data.final_result
            logs.value += `[FINISH] 任务总结已生成\n`
          }
        }
      } catch (e) {
        console.error('❌ 消息解析错误:', e)
      }
    }
  } catch (error) {
    console.error('❌ WebSocket 连接失败:', error)
    logs.value += `[ERROR] 无法连接: ${error.message}\n`
  }
}

const send = async () => {
  if (!msg.value) {
    return
  }
  loading.value = true
  result.value = ''
  logs.value = '等待后端响应...\n'
  currentStatus.value = '🔄 正在解析任务...'
  
  try {
    const res = await fetch('http://127.0.0.1:8000/api/agent/submit-task', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task: msg.value, session_id: sessionId })
    })
    
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}: ${res.statusText}`)
    }
    
    const data = await res.json()
    
    if (data.success === false) {
      logs.value += `[ERROR] ${data.error || '任务提交失败'}\n`
      currentStatus.value = '❌ 任务提交失败'
      loading.value = false
      return
    }
    
    currentTask.value = { 
      id: data.task_id || `task_${Date.now()}`, 
      content: msg.value 
    }
    msg.value = ''
    logs.value += `[SUCCESS] 任务已提交，ID: ${currentTask.value.id}\n`
    logs.value += `[INFO] 等待后端处理...\n`
  } catch (e) {
    console.error('提交任务失败:', e)
    logs.value += `[ERROR] ${e.message}\n`
    currentStatus.value = `❌ ${e.message}`
    loading.value = false
  }
}

const reset = () => {
  currentTask.value = null
  result.value = ''
  currentStep.value = 1
}

// 监听连接状态变化
const checkConnectionHealth = () => {
  if (socket && socket.readyState === WebSocket.CLOSED) {
    console.warn('⚠️ 检测到 WebSocket 已关闭，尝试重新连接...')
    connectWS()
  }
}

onMounted(() => {
  connectWS()
  // 每 30 秒检查一次连接健康状态
  const healthCheckInterval = setInterval(checkConnectionHealth, 30000)
  
  // 组件卸载时清理
  onUnmounted(() => {
    clearInterval(healthCheckInterval)
    if (socket) {
      socket.close()
      socket = null
    }
  })
})
</script>

<style scoped>
.chat-placeholder { padding: 40px; border: 1px dashed #ccc; border-radius: 8px; }
.result-box { margin-top: 20px; border-top: 1px solid #eee; padding-top: 20px; }
</style>
