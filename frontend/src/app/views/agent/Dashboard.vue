<template>
  <div class="task-dashboard" style="background: white !important; min-height: 100vh;">
    <h1 style="color: black;">Shadow Clerk Dashboard</h1>
    <a-row :gutter="16">
      <a-col :span="6">
        <a-statistic title="已完成任务" :value="112" />
      </a-col>
      <a-col :span="6">
        <a-statistic title="进行中" :value="1" />
      </a-col>
      <a-col :span="6">
        <a-statistic title="成功率" :value="98" suffix="%" />
      </a-col>
      <a-col :span="6">
        <a-statistic title="节省工时" :value="24" suffix="h" />
      </a-col>
    </a-row>

    <a-divider />

    <div style="margin-bottom: 16px;">
      <a-input-search
        v-model:value="newTaskContent"
        placeholder="输入任务描述进行 AI 规划 (例如: 研究 RAG 并撰写文档)"
        enter-button="规划新任务"
        size="large"
        @search="handlePlanTasks"
        :loading="planning"
      />
    </div>

    <a-table :columns="columns" :data-source="taskHistory" row-key="id">
      <template #bodyCell="{ column, record }">
        <template v-if="column.key === 'status'">
          <a-tag :color="getStatusColor(record.status)">
            {{ record.status }}
          </a-tag>
        </template>
        <template v-else-if="column.key === 'action'">
          <a-space>
            <a @click="handleUpdateStatus(record, 'in-progress')">开始</a>
            <a @click="handleUpdateStatus(record, 'done')" style="color: green">完成</a>
            <a @click="viewDetail(record)">日志</a>
          </a-space>
        </template>
      </template>
    </a-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { message } from 'ant-design-vue';
import { planTasks, updateTask } from '@/app/api/shadow.js';

const newTaskContent = ref('');
const planning = ref(false);
const columns = [
  { title: '任务 ID', dataIndex: 'id', key: 'id' },
  { title: '任务标题', dataIndex: 'title', key: 'title' },
  { title: '状态', dataIndex: 'status', key: 'status' },
  { title: '操作', key: 'action' },
];

const taskHistory = ref([
  { id: 'task_1', title: '示例任务: 请先规划新任务', status: 'todo' }
]);

const getStatusColor = (status) => {
  if (status === 'done') return 'green';
  if (status === 'in-progress') return 'blue';
  return 'orange';
};

const handlePlanTasks = async () => {
  if (!newTaskContent.value) return;
  planning.value = true;
  try {
    const res = await planTasks(newTaskContent.value);
    if (res.data.success) {
      message.success('任务规划成功');
      newTaskContent.value = '';
      // 实际生产中应从后端重新拉取列表，这里简化演示
      addLogToLocalPreview(res.data.result);
    }
  } finally {
    planning.value = false;
  }
};

const handleUpdateStatus = async (record, status) => {
  try {
    const res = await updateTask(record.id, status, `通过 Web 端更新状态为 ${status}`);
    if (res.data.success) {
      message.success(`任务状态已更新为 ${status}`);
      record.status = status;
    }
  } catch (err) {
    message.error('更新失败');
  }
};

const addLogToLocalPreview = (result) => {
    // 简单解析返回的字符串并更新列表
    console.log(result);
};

const viewDetail = (record) => {
  message.info('详情功能开发中，请在 Obsidian 中查看 markdown 文件');
};
</script>

<style scoped>
.task-dashboard {
  background: white;
  padding: 24px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.task-dashboard :deep(.ant-statistic) {
  text-align: center;
}

.task-dashboard :deep(.ant-statistic-title) {
  font-size: 14px;
  color: #666;
  margin-bottom: 8px;
}

.task-dashboard :deep(.ant-statistic-content) {
  font-size: 28px;
  font-weight: bold;
  color: #1890ff;
}

.task-dashboard :deep(.ant-divider) {
  margin: 24px 0;
}

.task-dashboard :deep(.ant-input-search) {
  margin-bottom: 24px;
}

.task-dashboard :deep(.ant-table) {
  margin-top: 24px;
}
</style>
