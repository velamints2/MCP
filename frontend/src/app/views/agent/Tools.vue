<template>
  <div class="tools-workspace" style="padding: 24px; background: white;">
    <a-tabs v-model:activeKey="activeKey">
      <a-tab-pane key="1" tab="Word 模版管理">
        <a-upload-dragger
          name="file"
          :multiple="true"
          action="/api/agent/upload-template"
        >
          <p class="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p class="ant-upload-text">点击或拖拽 Word 模版到此区域上传</p>
          <p class="ant-upload-hint">支持 .docx 格式，需符合 docxtpl 变量规范</p>
        </a-upload-dragger>
        
        <a-list bordered :data-source="templates" class="mt-4">
          <template #renderItem="{ item }">
            <a-list-item>
              {{ item.name }}
              <template #actions>
                <a>解析变量</a>
                <a class="text-red-500">删除</a>
              </template>
            </a-list-item>
          </template>
        </a-list>
      </a-tab-pane>
      
      <a-tab-pane key="3" tab="注册技能列表">
        <a-table :columns="skillColumns" :data-source="skills" :loading="loadingSkills">
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'action'">
              <a-button type="primary" size="small" @click="handleRunSkill(record)">立即执行</a-button>
            </template>
          </template>
        </a-table>
      </a-tab-pane>
    </a-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { InboxOutlined } from '@ant-design/icons-vue';
import { message } from 'ant-design-vue';
import { getSkills, runSkill } from '@/app/api/shadow.js';

const activeKey = ref('3');
const skills = ref([]);
const loadingSkills = ref(false);
const skillColumns = [
    { title: '技能名称', dataIndex: 'name', key: 'name' },
    { title: '描述', dataIndex: 'description', key: 'description' },
    { title: '版本', dataIndex: 'version', key: 'version' },
    { title: '操作', key: 'action' }
];

const fetchSkills = async () => {
    loadingSkills.value = true;
    try {
        const res = await getSkills();
        skills.value = res.data.skills;
    } finally {
        loadingSkills.value = false;
    }
};

const handleRunSkill = async (skill) => {
    message.loading(`正在运行 ${skill.name}...`);
    try {
        const res = await runSkill(skill.name, {});
        if (res.data.success) {
            message.success(`${skill.name} 执行完成`);
        } else {
            message.error(`执行失败: ${res.data.error}`);
        }
    } catch (err) {
        message.error('网络错误');
    }
};

onMounted(() => {
    fetchSkills();
});

const templates = ref([
  { name: '劳动合同模版_V2.docx' },
  { name: '补贴申请表_标准版.docx' }
]);
</script>

<style scoped>
.tools-workspace {
  min-height: 100vh;
}

.tools-workspace :deep(.ant-tabs) {
  background: white;
  border-radius: 4px;
}

.tools-workspace :deep(.ant-upload-dragger) {
  background: #fafafa;
  border: 2px dashed #d9d9d9;
  border-radius: 4px;
  padding: 48px 16px;
}

.tools-workspace :deep(.ant-upload-dragger:hover) {
  border-color: #40a9ff;
}

.tools-workspace :deep(.ant-list-item) {
  border: 1px solid #f0f0f0;
  padding: 12px 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.tools-workspace :deep(.ant-table) {
  margin-top: 16px;
}
</style>
