<template>
  <div class="agent-logs" style="padding: 24px; background: #fff; min-height: 100vh;">
    <a-card title="🔍 Agent 执行日志与对话记录" :bordered="false">
      <template #extra>
        <a-space>
          <a-button @click="loadLogs" :loading="loading">
            <template #icon><ReloadOutlined /></template>
            刷新
          </a-button>
          <a-date-picker 
            v-model:value="selectedDate"
            @change="loadLogs"
            placeholder="选择日期"
          />
        </a-space>
      </template>

      <a-tabs v-model:activeKey="activeTab">
        <!-- Agent 执行日志 Tab -->
        <a-tab-pane key="agent" tab="🤖 Agent 执行日志">
          <div v-if="loading" style="text-align: center; padding: 40px;">
            <a-spin />
          </div>
          <div v-else>
            <div v-if="agentLogs.length === 0" class="empty-state">
              <a-empty description="暂无日志记录" />
            </div>
            <div v-else class="logs-container">
              <div v-for="(log, idx) in agentLogs" :key="idx" class="log-item">
                <div class="log-header">
                  <span class="log-time">{{ log.timestamp }}</span>
                  <a-tag :color="getLogColor(log.type)">{{ log.type }}</a-tag>
                  <span class="log-title">{{ log.title }}</span>
                </div>
                <div class="log-content">
                  <pre>{{ log.content }}</pre>
                </div>
              </div>
            </div>
          </div>
        </a-tab-pane>

        <!-- AI 对话快照 Tab -->
        <a-tab-pane key="conversation" tab="💬 AI 对话快照">
          <div v-if="loading" style="text-align: center; padding: 40px;">
            <a-spin />
          </div>
          <div v-else>
            <div v-if="conversationLogs.length === 0" class="empty-state">
              <a-empty description="暂无对话记录" />
            </div>
            <div v-else class="logs-container">
              <div v-for="(conv, idx) in conversationLogs" :key="idx" class="conversation-item">
                <div class="conversation-header">
                  <span class="log-time">{{ conv.timestamp }}</span>
                  <a-tag color="blue">{{ conv.source }}</a-tag>
                  <a-tag color="cyan">{{ conv.platform }}</a-tag>
                </div>
                <div class="conversation-title">
                  <strong>{{ conv.title }}</strong>
                  <a v-if="conv.url" :href="conv.url" target="_blank" style="margin-left: 10px;">
                    <LinkOutlined /> 打开原链接
                  </a>
                </div>
                <div class="conversation-preview">
                  <div v-if="conv.content" class="content-preview">
                    {{ conv.content.substring(0, 500) }}
                    <span v-if="conv.content.length > 500">...</span>
                  </div>
                  <a-button 
                    type="text" 
                    size="small"
                    @click="expandedItems[idx] = !expandedItems[idx]"
                  >
                    {{ expandedItems[idx] ? '收起' : '展开全文' }}
                  </a-button>
                </div>
                <div v-if="expandedItems[idx]" class="conversation-fulltext">
                  <pre>{{ conv.content }}</pre>
                </div>
              </div>
            </div>
          </div>
        </a-tab-pane>

        <!-- 每日小结 Tab -->
        <a-tab-pane key="summary" tab="📝 每日小结">
          <div v-if="loading" style="text-align: center; padding: 40px;">
            <a-spin />
          </div>
          <div v-else>
            <div v-if="!summaryStat" class="empty-state">
              <a-empty description="暂无小结数据" />
            </div>
            <div v-else class="summary-card">
              <a-row :gutter="16">
                <a-col :span="6">
                  <a-statistic title="Agent 任务数" :value="summaryStat.agentTasks || 0" />
                </a-col>
                <a-col :span="6">
                  <a-statistic title="工具调用次数" :value="summaryStat.toolCalls || 0" />
                </a-col>
                <a-col :span="6">
                  <a-statistic title="AI 对话次数" :value="summaryStat.conversations || 0" />
                </a-col>
                <a-col :span="6">
                  <a-statistic title="成功率" :value="summaryStat.successRate || 0" suffix="%" />
                </a-col>
              </a-row>
              <a-divider />
              <h3>📌 关键记录</h3>
              <ul v-for="(note, idx) in summaryStat.keyNotes || []" :key="idx">
                <li>{{ note }}</li>
              </ul>
            </div>
          </div>
        </a-tab-pane>
      </a-tabs>
    </a-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ReloadOutlined, LinkOutlined } from '@ant-design/icons-vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'

const activeTab = ref('agent')
const loading = ref(false)
const selectedDate = ref(dayjs())
const agentLogs = ref([])
const conversationLogs = ref([])
const summaryStat = ref(null)
const expandedItems = ref({})

const getLogColor = (type) => {
  const colors = {
    'PLAN': 'blue',
    'EXECUTE': 'cyan',
    'TOOL': 'green',
    'SUMMARY': 'purple',
    'ARCHIVE': 'orange',
    'ERROR': 'red',
  }
  return colors[type] || 'default'
}

const loadLogs = async () => {
  loading.value = true
  try {
    const dateStr = selectedDate.value ? selectedDate.value.format('YYYY-MM-DD') : dayjs().format('YYYY-MM-DD')
    
    // 调用后端 API 获取日志
    const response = await fetch(`/api/agent/logs?date=${dateStr}`)
    if (!response.ok) throw new Error('Failed to fetch logs')
    
    const data = await response.json()
    
    if (data.success) {
      agentLogs.value = data.agentLogs || []
      conversationLogs.value = data.conversationLogs || []
      summaryStat.value = data.summary || {}
    } else {
      message.error(data.error || '加载日志失败')
    }
  } catch (err) {
    console.error('加载日志出错:', err)
    message.error('加载日志失败: ' + err.message)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadLogs()
})
</script>

<style scoped>
.agent-logs {
  background: #f5f5f5;
}

.logs-container {
  max-height: 800px;
  overflow-y: auto;
}

.log-item {
  margin-bottom: 16px;
  border: 1px solid #d9d9d9;
  border-radius: 4px;
  padding: 12px;
  background: #fafafa;
  transition: all 0.3s;
}

.log-item:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.log-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.log-time {
  font-weight: bold;
  color: #666;
  min-width: 120px;
}

.log-title {
  flex: 1;
  color: #333;
  font-weight: 500;
}

.log-content {
  background: #fff;
  border: 1px solid #e8e8e8;
  border-radius: 2px;
  padding: 8px;
  overflow-x: auto;
}

.log-content pre {
  margin: 0;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow-y: auto;
}

.conversation-item {
  margin-bottom: 16px;
  border: 1px solid #d9d9d9;
  border-radius: 4px;
  padding: 12px;
  background: #fafafa;
  transition: all 0.3s;
}

.conversation-item:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.conversation-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.conversation-title {
  margin: 8px 0;
  color: #333;
  font-size: 14px;
}

.conversation-preview {
  background: #fff;
  border: 1px solid #e8e8e8;
  border-radius: 2px;
  padding: 8px;
  margin: 8px 0;
  color: #666;
  font-size: 12px;
  line-height: 1.5;
  max-height: 150px;
  overflow: hidden;
}

.conversation-fulltext {
  background: #fff;
  border: 1px solid #e8e8e8;
  border-radius: 2px;
  padding: 12px;
  margin-top: 8px;
}

.conversation-fulltext pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 400px;
  overflow-y: auto;
  font-size: 12px;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.summary-card {
  background: #fff;
  padding: 20px;
  border-radius: 4px;
}

.summary-card ul {
  margin: 12px 0;
  padding-left: 20px;
}

.summary-card li {
  margin: 8px 0;
  line-height: 1.6;
}
</style>
