<template>
  <div class="knowledge-vault" style="padding: 24px; background: white;">
    <a-input-search
      placeholder="在第二大脑中搜索笔记..."
      enter-button
      size="large"
      v-model:value="searchQuery"
      @search="onSearch"
    />
    
    <a-list item-layout="horizontal" :data-source="results" class="mt-4">
      <template #renderItem="{ item }">
        <a-list-item>
          <a-list-item-meta
            :description="item.summary"
          >
            <template #title>
              <a href="#">{{ item.title }}</a>
              <a-tag class="ml-2">{{ item.category }}</a-tag>
            </template>
          </a-list-item-meta>
        </a-list-item>
      </template>
    </a-list>
  </div>
</template>

<script setup>
import { ref } from 'vue';

const searchQuery = ref('');
const results = ref([
  { title: '项目原则.md', summary: '关于影子员工系统的设计原则和安全边界...', category: 'memory' },
  { title: 'Playwright常用指令.md', summary: '记录了如何使用 CSS 选择器进行表单填充的技巧...', category: 'notes' },
]);

const onSearch = () => {
  console.log('搜索', searchQuery.value);
};
</script>

<style scoped>
.knowledge-vault {
  min-height: 100vh;
}

.knowledge-vault :deep(.ant-input-search) {
  margin-bottom: 24px;
}

.knowledge-vault :deep(.ant-list-item) {
  background: white;
  border: 1px solid #f0f0f0;
  border-radius: 4px;
  margin-bottom: 12px;
  padding: 16px !important;
}

.knowledge-vault :deep(.ant-list-item:hover) {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}
</style>
