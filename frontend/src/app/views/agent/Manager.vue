<template>
  <div class="shadow-manager" style="padding: 24px; background: white;">
    <a-row :gutter="16">
      <a-col :span="12">
        <a-card title="数据采集与流式录入" :bordered="false">
          <p>从浏览器、剪贴板、终端及对话记录中采集认知碎片。</p>
          <a-space direction="vertical" style="width: 100%">
            <a-button type="primary" @click="handleIngest" :loading="ingesting" block>
              <template #icon><CloudDownloadOutlined /></template>
              立即同步当前对话 (Manual Ingest)
            </a-button>
            
            <a-divider />
            
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span><strong>后台自动同步 (AI 监听)</strong></span>
              <a-switch 
                v-model:checked="bgEnabled" 
                @change="handleToggleBg" 
                :loading="toggling"
                checked-children="开启" 
                un-checked-children="关闭"
              />
            </div>
            <p style="font-size: 12px; color: #888; margin-top: 8px;">
              开启后，系统将每隔 {{ bgInterval / 60 }} 分钟自动同步浏览器对话内容并监控屏幕活动。
            </p>
          </a-space>
        </a-card>
      </a-col>
      <a-col :span="12">
        <a-card title="任务时长追踪" :bordered="false">
          <div v-if="activeTask" style="margin-bottom: 16px;">
            <a-tag color="green">进行中</a-tag>
            <h3 style="margin: 8px 0;">{{ activeTask.title }}</h3>
            <p style="color: #666;">
              ⏱️ 已计时: <strong>{{ activeTask.total_minutes }}</strong> 分钟
            </p>
            <a-button size="small" @click="handleCompleteTask" :loading="completing">
              ✅ 完成任务
            </a-button>
          </div>
          <div v-else style="color: #999; text-align: center; padding: 20px;">
            暂无活动任务<br/>
            <small>使用「规划任务」开始追踪</small>
          </div>
          <a-divider style="margin: 12px 0" />
          <a-input-group compact>
            <a-input v-model:value="newTaskContent" placeholder="输入今日待办，如：写周报、评审代码..." style="width: calc(100% - 80px)" @keyup.enter="handlePlanTasks" />
            <a-button type="primary" @click="handlePlanTasks" :loading="planning">规划</a-button>
          </a-input-group>
        </a-card>
      </a-col>
    </a-row>
    
    <a-row :gutter="16" style="margin-top: 16px;">
      <a-col :span="12">
        <a-card title="工作流复盘与 SOP 蒸馏" :bordered="false">
          <p>生成每日复盘，并将完成的任务自动蒸馏为 SOP 资产。</p>
          <a-space direction="vertical" style="width: 100%">
            <a-space>
              <a-button type="primary" @click="handleDailyReview(false)" :loading="reflecting">
                生成今日复盘
              </a-button>
              <a-button @click="handleDailyReview(true)" :loading="reflecting">
                强制重算 (Force)
              </a-button>
            </a-space>
            
            <a-divider style="margin: 12px 0" />
            
            <a-button @click="handleSmartDistill" :loading="distilling" block>
              <template #icon><FileSearchOutlined /></template>
              智能整理当前 AI 对话 (Smart Distill)
            </a-button>
            <p style="font-size: 12px; color: #888; margin-top: 4px;">
              使用 Archivist Pipeline 将最近的对话整理为结构化的知识笔记。
            </p>
            
            <a-divider style="margin: 12px 0" />
            
            <a-button @click="handleScreenshot" :loading="screenshotting" block type="dashed">
              <template #icon><CameraOutlined /></template>
              📸 立即截图 + AI 分析
            </a-button>
            <div v-if="lastScreenshot" style="font-size: 12px; color: #52c41a; margin-top: 8px;">
              ✅ 最新截图: {{ lastScreenshot.timestamp }}<br/>
              📝 {{ lastScreenshot.analysis?.slice(0, 80) }}...
            </div>
          </a-space>
        </a-card>
      </a-col>
      <a-col :span="12">
        <a-card title="任务列表" :bordered="false">
          <a-list size="small" :dataSource="taskList" :loading="loadingTasks">
            <template #renderItem="{ item }">
              <a-list-item>
                <a-tag :color="item.status === 'done' ? 'green' : (item.status === 'todo' ? 'blue' : 'orange')">
                  {{ item.status }}
                </a-tag>
                <span>{{ item.title }}</span>
              </a-list-item>
            </template>
            <template #empty>
              <div style="color: #999; text-align: center;">暂无任务</div>
            </template>
          </a-list>
        </a-card>
      </a-col>
    </a-row>

    <a-card title="系统日志" style="margin-top: 24px;">
      <div class="log-container" style="background: #001529; color: #fff; padding: 15px; border-radius: 4px; height: 300px; overflow-y: auto; font-family: monospace;">
        <div v-for="(log, index) in logs" :key="index">
          <span style="color: #52c41a">[{{ log.time }}]</span> {{ log.msg }}
        </div>
        <div v-if="logs.length === 0">等待指令执行...</div>
      </div>
    </a-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { CloudDownloadOutlined, FileSearchOutlined, CameraOutlined } from '@ant-design/icons-vue';
import { message } from 'ant-design-vue';
import { triggerIngest, runDailyReview, getIngestStatus, toggleIngest, smartDistill, getActiveTask, listTasks, planTasks, updateTask, captureScreenshot } from '@/app/api/shadow.js';

const ingesting = ref(false);
const reflecting = ref(false);
const distilling = ref(false);
const toggling = ref(false);
const planning = ref(false);
const completing = ref(false);
const loadingTasks = ref(false);
const screenshotting = ref(false);
const lastScreenshot = ref(null);
const bgEnabled = ref(false);
const bgInterval = ref(300);
const logs = ref([]);
const activeTask = ref(null);
const taskList = ref([]);
const newTaskContent = ref('');

const fetchBgStatus = async () => {
  try {
    const res = await getIngestStatus();
    bgEnabled.value = res.data.enabled;
    bgInterval.value = res.data.interval;
  } catch (err) {
    console.error('获取同步状态失败:', err);
  }
};

const fetchActiveTask = async () => {
  try {
    const res = await getActiveTask();
    if (res.data.success && res.data.active_task) {
      activeTask.value = res.data.active_task;
    } else {
      activeTask.value = null;
    }
  } catch (err) {
    console.error('获取活动任务失败:', err);
  }
};

const fetchTaskList = async () => {
  loadingTasks.value = true;
  try {
    const res = await listTasks();
    if (res.data.success) {
      taskList.value = res.data.tasks;
    }
  } catch (err) {
    console.error('获取任务列表失败:', err);
  } finally {
    loadingTasks.value = false;
  }
};

const handlePlanTasks = async () => {
  if (!newTaskContent.value.trim()) {
    message.warning('请输入待办内容');
    return;
  }
  planning.value = true;
  addLog(`📋 正在规划任务: ${newTaskContent.value}`);
  try {
    const res = await planTasks(newTaskContent.value);
    if (res.data.success) {
      addLog(`✅ ${res.data.result}`);
      message.success('任务规划成功');
      newTaskContent.value = '';
      await fetchActiveTask();
      await fetchTaskList();
    } else {
      addLog(`❌ 规划失败: ${res.data.error || res.data.result}`);
    }
  } catch (err) {
    addLog(`❌ 规划异常: ${err.message}`);
  } finally {
    planning.value = false;
  }
};

const handleCompleteTask = async () => {
  if (!activeTask.value) return;
  completing.value = true;
  addLog(`🏁 正在完成任务: ${activeTask.value.title}`);
  try {
    const res = await updateTask(activeTask.value.id, 'done', '任务完成');
    if (res.data.success) {
      addLog(`✅ 任务已完成，累计 ${activeTask.value.total_minutes} 分钟`);
      message.success('任务已标记完成');
      activeTask.value = null;
      await fetchTaskList();
    }
  } catch (err) {
    addLog(`❌ 完成任务失败: ${err.message}`);
  } finally {
    completing.value = false;
  }
};

const handleToggleBg = async (checked) => {
  toggling.value = true;
  const action = checked ? '开启' : '关闭';
  addLog(`🔄 正在${action}后台自动采集...`);
  try {
    const res = await toggleIngest(checked, bgInterval.value);
    if (res.data.success) {
      bgEnabled.value = res.data.enabled;
      addLog(`✅ 后端自动采集已${action}`);
      message.success(`自动同步已${action}`);
    }
  } catch (err) {
    addLog(`❌ 切换失败: ${err.message}`);
    bgEnabled.value = !checked; // 回滚
  } finally {
    toggling.value = false;
  }
};

onMounted(() => {
  fetchBgStatus();
  fetchActiveTask();
  fetchTaskList();
  
  // 每 15 秒刷新活动任务状态（无论后台采集是否开启）
  setInterval(() => {
    fetchActiveTask();
  }, 15000);
  
  // 每 60 秒刷新任务列表
  setInterval(() => {
    fetchTaskList();
  }, 60000);
});

const addLog = (msg) => {
  logs.value.push({
    time: new Date().toLocaleTimeString(),
    msg: msg
  });
};

const handleIngest = async () => {
  ingesting.value = true;
  addLog('🚀 开始执行数据采集...');
  try {
    const res = await triggerIngest();
    if (res.data.success) {
      addLog(`✅ ${res.data.message || '采集任务已提交'}`);
      message.success(res.data.message || '采集已启动');
    } else {
      addLog(`❌ 采集失败: ${res.data.error}`);
    }
  } catch (err) {
    addLog(`❌ 请求错误: ${err.message}`);
  } finally {
    ingesting.value = false;
  }
};
const handleSmartDistill = async () => {
  distilling.value = true;
  addLog('💎 正在启动智能精炼 (Archivist Pipeline)...');
  try {
    const res = await smartDistill();
    if (res.data.success) {
      addLog(`✅ ${res.data.message || '整理任务已提交'}`);
      message.success(res.data.message || '整理任务已启动');
    } else {
      addLog(`❌ 整理失败: ${res.data.error}`);
    }
  } catch (err) {
    addLog(`❌ 异常: ${err.message}`);
  } finally {
    distilling.value = false;
  }
};

const handleScreenshot = async () => {
  screenshotting.value = true;
  addLog('📸 正在截取屏幕并进行 AI 分析...');
  try {
    const res = await captureScreenshot(true);
    if (res.data.success) {
      lastScreenshot.value = res.data;
      addLog(`✅ 截图成功: ${res.data.path}`);
      if (res.data.analysis) {
        addLog(`🔍 分析结果: ${res.data.analysis}`);
      }
      message.success('截图已保存并分析完成');
    } else {
      addLog(`❌ 截图失败: ${res.data.error}`);
      message.error(res.data.error || '截图失败');
    }
  } catch (err) {
    addLog(`❌ 异常: ${err.message}`);
    message.error(err.message);
  } finally {
    screenshotting.value = false;
  }
};

const handleDailyReview = async (force) => {
  reflecting.value = true;
  addLog(`🔄 正在触发复盘 (force=${force})...`);
  try {
    const res = await runDailyReview(force);
    if (res.data.success) {
      addLog(`✅ ${res.data.message || '复盘任务已提交'}`);
      message.success(res.data.message || '复盘已启动');
    } else {
      addLog(`❌ 触发失败: ${res.data.error}`);
    }
  } catch (err) {
    addLog(`❌ 请求错误: ${err.message}`);
  } finally {
    reflecting.value = false;
  }
};
</script>

<style scoped>
.log-container::-webkit-scrollbar {
  width: 6px;
}
.log-container::-webkit-scrollbar-thumb {
  background: #333;
}
</style>
