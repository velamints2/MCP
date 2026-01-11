# 🔍 Agent 执行日志功能 - 快速开始指南

## 📍 访问方式

### 方式 1️⃣: 菜单导航
1. 启动仪表盘: `http://localhost:5100/agent/logs`
2. 左侧菜单 → **执行日志** (📄 图标)

### 方式 2️⃣: 直接访问
```
http://localhost:5100/agent/logs
```

---

## 🎯 核心功能

### 📊 Tab 1: Agent 执行日志
显示 AI Agent 执行任务的完整日志：
- **执行时间**: Agent 任务执行的具体时刻
- **日志类型**: PLAN (规划) / EXECUTE (执行) / SUMMARIZE (总结) / ARCHIVE (存档)
- **任务标题**: 当前执行的任务描述
- **执行细节**: 完整的执行过程、工具调用、结果等

**示例：**
```
10:32:19 [ARCHIVE] Task: 当前的系统时间是多少？
└─ 执行计划: 调用系统工具获取当前时间
└─ 工具调用: sys_time_query
└─ 执行结果: 系统时间10:31:54，已存入Obsidian
```

### 💬 Tab 2: AI 对话快照
显示 Agent 自动捕获的 AI 对话记录：
- **来源**: BROWSER (浏览器) / CLIPBOARD (剪贴板) / API (API 调用)
- **AI 平台**: DeepSeek / ChatGPT / Claude 等
- **对话主题**: 自动识别的对话主题
- **捕获时间**: 对话被捕获的时刻
- **内容预览**: 对话内容的前 500 字预览
- **完整内容**: 点击 "展开全文" 查看完整对话

**示例：**
```
💻 BROWSER | DeepSeek | 10:32:19 | coding
DeepSeek - 探索未至之境
URL: https://chat.deepseek.com/a/chat/s/bb0fef8c-a3cf-436e-8713-710baec6e7b6
[点击展开全文查看完整对话内容]
```

### 📈 Tab 3: 日期摘要
显示当日 Agent 活动的汇总统计：
- **Agent 任务数**: 今天执行的 Agent 任务总数
- **AI 对话数**: 捕获的 AI 对话总数
- **工具调用数**: Agent 调用的工具总数
- **成功率**: 任务成功执行的百分比
- **关键笔记**: 今天的核心成就和发现

**示例：**
```
📊 统计数据 (2026-01-11)
├─ Agent 任务: 1 个
├─ AI 对话: 3 次
├─ 工具调用: 2 次
└─ 成功率: 0% (数据计算中)

🎯 关键笔记:
  • Task: 当前的系统时间是多少？
  • AI 对话平台: DeepSeek, Unknown
```

---

## 🗓️ 日期选择

### 查看历史日志
1. 点击 **日期选择器** (右上角)
2. 选择想查看的日期
3. 点击 **刷新** 按钮或自动加载

### 日期格式
- 支持格式: YYYY-MM-DD (如 2026-01-11)
- 默认显示: 今天的日志

### 查看可用日志
Obsidian 日志存储在: `/Users/macbookair/Obsidian Vault/daily/`

```bash
# 查看可用的日志文件
ls /Users/macbookair/Obsidian Vault/daily/ | grep "^2026"
```

---

## 🔄 自动数据流

### 数据来源
日志数据从 **Obsidian Vault** 的每日笔记文件自动读取：
```
/Users/macbookair/Obsidian Vault/daily/2026-01-11.md
```

### 文件结构
```markdown
## 🧩 CLIPBOARD | 08:58:44
内容...

## 🧩 BROWSER | 10:32:19
### 主题
**标题**
URL: https://...
> 💡 快照内容...

## 🧩 AGENT | 10:32:19
### 对话主题
**总结**
- 执行细节...
```

### 更新机制
- ⏱️ **实时更新**: 刷新按钮可即时加载最新日志
- 🔄 **自动归档**: Agent 任务完成后自动存档到日期文件
- 📝 **无需手动**: 无需手动创建日志文件，系统自动管理

---

## 🛠️ API 接口

### 获取日志数据
```bash
GET /api/agent/logs?date=2026-01-11
```

### 请求参数
| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `date` | string | 查询日期 (YYYY-MM-DD) | `2026-01-11` |

### 响应格式
```json
{
  "success": true,
  "agentLogs": [
    {
      "timestamp": "10:32:19",
      "type": "ARCHIVE",
      "title": "Task: 当前的系统时间是多少？",
      "content": "执行详情..."
    }
  ],
  "conversationLogs": [
    {
      "timestamp": "10:32:19",
      "source": "BROWSER",
      "platform": "DeepSeek",
      "topic": "coding",
      "title": "DeepSeek - 探索未至之境",
      "url": "https://...",
      "content": "对话内容..."
    }
  ],
  "summary": {
    "agentTasks": 1,
    "conversations": 3,
    "toolCalls": 2,
    "successRate": 0,
    "keyNotes": ["..."]
  }
}
```

---

## ❓ 常见问题

### Q1: 为什么看不到最新的日志？
**A:** 点击右上角 **刷新** 按钮重新加载数据。如果仍然没有，检查：
1. 日期选择是否正确
2. Obsidian Vault 中是否存在该日期的文件
3. Agent 是否已完成任务并归档

### Q2: 如何导出日志？
**A:** 当前支持：
- 📋 **复制**: 选中内容后右键复制
- 💾 **保存**: 浏览器"保存网页"功能
- 🔗 **导出链接**: 分享日志 URL (如包含日期参数)

### Q3: 如何清理旧日志？
**A:** 日志由 Obsidian Vault 管理。要删除旧日志：
```bash
# 备份后删除
rm /Users/macbookair/Obsidian\ Vault/daily/2026-01-01.md
```

### Q4: 对话内容不显示？
**A:** 检查：
- 浏览器是否已被 Agent 捕获 (需启用 Playwright 采集)
- Obsidian 日志文件中是否包含 `## 🧩 BROWSER` 部分
- 日志格式是否符合规范

### Q5: 如何让 Agent 自动捕获浏览器内容？
**A:** Agent 执行时会自动通过以下机制采集：
1. **Playwright**: 自动截图和内容抓取
2. **数据收集器**: 捕获浏览器页面内容
3. **归档处理**: 自动存储到 Obsidian daily 文件

无需额外配置，保持 Agent 运行即可。

---

## 📚 相关文档

- 🔗 [完整 Agent 日志指南](./AGENT_LOGS_GUIDE.md)
- 🔗 [主项目 README](./README.md)
- 🔗 [影子员工使用说明](./USAGE.md)
- 🔗 [Word 工具完整手册](./WORD_TOOLS_GUIDE.md)

---

## 🚀 下一步

- ✅ 在仪表盘查看今天的 Agent 执行日志
- 📊 查看 AI 对话快照和学习内容
- 📈 每日检查摘要统计，了解 Agent 活动
- 🔄 利用日志调整 Agent 任务和技能配置

**祝你使用愉快！** 🎉
