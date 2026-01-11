# Agent 执行日志与对话记录 - 完整指南

## 概述

Agent 执行日志功能提供了一个统一的界面来查看和管理 Shadow Employee 系统的所有执行记录，包括：

- **🤖 Agent 执行日志**：任务分解、工具调用、执行历史等
- **💬 AI 对话快照**：自动采集的 DeepSeek、ChatGPT 等大模型对话
- **📝 每日小结**：统计数据和关键记录汇总

---

## 访问日志页面

### 方式 1：通过左侧菜单
1. 点击左侧导航栏的 **"执行日志"** 菜单
2. 页面会自动加载当天的日志记录

### 方式 2：直接访问 URL
```
http://localhost:5100/agent/logs
```

---

## 功能详解

### Tab 1: 🤖 Agent 执行日志

显示 Agent 完整的执行历程，包括：

| 字段 | 说明 |
|------|------|
| **时间** | 任务执行的时间戳 |
| **类型** | PLAN（规划）、EXECUTE（执行）、TOOL（工具）、SUMMARY（总结）、ARCHIVE（归档）等 |
| **标题** | 任务名称或步骤描述 |
| **内容** | 详细的执行信息（可展开查看全文） |

**示例日志内容：**
```
🤖 Shadow Employee Task Archive
Original Task: 当前的系统时间是多少？
Execution Plan: ["获取系统时间", "记录时间"]
Execution History: [{"tool": "local_system_info", "output": "10:31:54"}]
Final Result: 系统时间为 10:31:54
```

### Tab 2: 💬 AI 对话快照

显示自动采集的大模型对话内容，包括：

| 字段 | 说明 |
|------|------|
| **时间** | 采集的时间戳 |
| **来源** | BROWSER（浏览器）、CLIPBOARD（剪贴板）、AGENT（Agent 自身记录）|
| **平台** | 识别的 AI 平台（DeepSeek、ChatGPT、Claude 等） |
| **主题** | 对话分类 |
| **URL** | 原始对话链接（如有） |
| **内容预览** | 前 500 字的内容摘要 |

**支持的平台自动识别：**
- 🟦 DeepSeek (deepseek.com)
- 🟢 ChatGPT / OpenAI (chatgpt.com, openai.com)
- 🟪 Claude (claude.ai)
- 其他兼容 API 的平台

**功能：**
- 点击 **"展开全文"** 查看完整对话内容
- 点击链接图标打开原始对话页面
- 内容自动截断至最后 8000 字符以优化显示

### Tab 3: 📝 每日小结

显示当日的统计数据和关键记录：

**统计指标：**
| 指标 | 说明 |
|------|------|
| Agent 任务数 | 当天执行的 Agent 任务总数 |
| 工具调用次数 | 调用工具的总次数 |
| AI 对话次数 | 采集到的 AI 对话数量 |
| 成功率 | Agent 任务成功比例（%） |

**关键记录：**
- 列出当天最重要的任务和对话内容
- 自动识别的 AI 平台清单

---

## 日期选择

页面顶部的日期选择器允许你查看历史日志：

1. 点击日期选择器
2. 选择要查看的日期
3. 点击 **"刷新"** 按钮或自动加载

**日志存储位置：**
```
~/Obsidian Vault/daily/YYYY-MM-DD.md
```

---

## 后端 API

### 获取指定日期的日志

**端点：**
```
GET /api/agent/logs?date=2026-01-11
```

**参数：**
| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| date | string | 日期（可选，默认为今天） | 2026-01-11 |

**响应格式：**
```json
{
  "success": true,
  "agentLogs": [
    {
      "timestamp": "10:32:19",
      "type": "ARCHIVE",
      "title": "Task: 当前的系统时间是多少？",
      "content": "...",
      "status": "success"
    }
  ],
  "conversationLogs": [
    {
      "timestamp": "10:32:19",
      "source": "BROWSER",
      "platform": "DeepSeek",
      "title": "...",
      "url": "https://...",
      "content": "..."
    }
  ],
  "summary": {
    "agentTasks": 1,
    "conversations": 2,
    "toolCalls": 2,
    "successRate": 100,
    "keyNotes": [...]
  }
}
```

---

## 常见问题

### Q1: 为什么看不到 AI 对话内容？
**A:** 
- 确保浏览器（Chrome、Arc、Safari）中打开了 DeepSeek/ChatGPT 页面
- 系统通过 AppleScript 自动采集浏览器内容（仅 macOS 支持）
- 某些浏览器可能需要授予权限

### Q2: 日志何时自动生成？
**A:** 
- 每次 Agent 任务完成后，系统自动触发 Archivist 节点
- Archivist 采集浏览器、剪贴板等上下文，写入 daily 文件
- 日志应在任务完成后 1-2 秒内生成

### Q3: 可以导出日志吗？
**A:** 
- 日志以 Markdown 格式存储在 `~/Obsidian Vault/daily/` 目录下
- 可直接复制或在 Obsidian 中打开进行编辑
- 计划添加 JSON/CSV 导出功能

### Q4: 如何清理旧日志？
**A:** 
```bash
# 手动删除特定日期的日志（谨慎操作）
rm ~/Obsidian\ Vault/daily/2026-01-01.md

# 或在 Obsidian 中打开 daily 文件夹并删除
```

---

## 工作流程

```
Agent 执行任务
    ↓
Planner（规划）→ 生成执行计划
    ↓
Executor（执行）→ 调用工具，记录历史
    ↓
Summarizer（总结）→ 生成最终结果
    ↓
Archivist（归档）🆕 ← 自动采集并保存
    ├── 采集浏览器内容（DeepSeek/ChatGPT）
    ├── 采集剪贴板内容
    └── 融合 Agent 上下文 → 写入 Obsidian daily
    ↓
日志显示在 Web UI
```

---

## 技术细节

### 前端实现
- **组件：** `frontend/src/app/views/agent/Logs.vue`
- **框架：** Vue 3 + Naive UI
- **功能：** 三个 Tab 页，支持日期选择和实时刷新

### 后端实现
- **解析器：** `second_brain/agent_engine/log_parser.py`
- **API 端点：** `GET /api/agent/logs`
- **数据源：** Obsidian vault 的 daily markdown 文件

### 日志格式
日志文件遵循 Markdown 标准，使用正则表达式解析：

```markdown
## 🧩 AGENT | HH:MM:SS
**Original Task**: ...
**Execution Plan**: [...]
**Execution History**: [...]
**Final Result**: ...

## 🧩 BROWSER | HH:MM:SS
### Topic
**URL**: ...
> 💡 Content

## 🧩 CLIPBOARD | HH:MM:SS
...
```

---

## 未来计划

- [ ] 支持日志搜索和过滤
- [ ] 导出日志为 JSON/CSV/PDF
- [ ] 关键词提取和智能总结
- [ ] 对话对比和版本管理
- [ ] Linux/Windows 浏览器采集支持
- [ ] 实时日志流（WebSocket）

---

## 相关文档

- [第二大脑核心模块](./second_brain/README.md)
- [Archivist 知识归档](./WORD_TOOLS_GUIDE.md)
- [API 参考](./second_brain/api/server.py)
