# 📑 Agent 执行日志功能 - 文档索引

## 🎯 功能概述

在仪表盘中查看 Agent 执行日志和采集的 AI 对话记录。该功能包括三个主要部分：
1. **🤖 Agent 执行日志** - Agent 任务的完整执行过程
2. **💬 AI 对话快照** - 自动捕获的 DeepSeek、ChatGPT、Claude 等 AI 对话
3. **📈 日期摘要** - 当日的统计数据和关键成就

---

## 📚 文档导航

### 🚀 快速开始 (5 分钟)
**文件**: [AGENT_LOGS_QUICK_START.md](./AGENT_LOGS_QUICK_START.md)

快速上手指南，包含：
- ✅ 访问方式（菜单、直接链接、API）
- ✅ 核心功能演示（3 个标签页）
- ✅ 日期选择和导航
- ✅ 常见问题解答 (Q&A)

**适合**: 想快速了解功能的用户

---

### 📖 完整功能指南 (深度学习)
**文件**: [AGENT_LOGS_GUIDE.md](./AGENT_LOGS_GUIDE.md)

详细的功能说明和技术文档，包含：
- ✅ 三个标签页面的详细功能说明
- ✅ AI 平台自动识别原理
- ✅ 日期选择和历史日志查询
- ✅ 后端 API 接口文档（请求/响应格式）
- ✅ 5 个常见问题的深度解答
- ✅ 架构工作流程和数据流向
- ✅ 高级技巧和优化建议

**适合**: 想深入了解技术细节的用户

---

### ✅ 完成验收报告 (技术细节)
**文件**: [AGENT_LOGS_COMPLETION_REPORT.md](./AGENT_LOGS_COMPLETION_REPORT.md)

功能完成情况和技术实现细节，包含：
- ✅ 功能完成清单
- ✅ 部署文件列表（新建 + 修改）
- ✅ 功能验证结果
- ✅ 技术实现架构
- ✅ 数据流向说明
- ✅ 后续优化方向
- ✅ 验收结论

**适合**: 项目管理、技术审核人员

---

### 📄 快速参考卡 (速查)
在本索引页面下方有快速参考卡片，包含：
- ✅ 快速启动命令
- ✅ 核心功能概览
- ✅ API 端点说明
- ✅ 常见问题快速答案

**适合**: 需要快速查找信息的用户

---

### 🔗 相关项目文档
- **[README.md](./README.md)** - 项目整体说明（已更新）
- **[USAGE.md](./USAGE.md)** - 使用说明
- **[WORD_TOOLS_GUIDE.md](./WORD_TOOLS_GUIDE.md)** - Word 工具手册

---

## 🌍 访问方式

### 1️⃣ 通过菜单导航
```
仪表盘 → 左侧菜单 → 执行日志 (📄 图标)
```

### 2️⃣ 直接访问 URL
```
http://localhost:5100/agent/logs
```

### 3️⃣ API 查询
```bash
curl "http://127.0.0.1:8000/api/agent/logs?date=2026-01-11"
```

---

## 📊 功能速查表

| 功能 | 说明 | 文档 |
|------|------|------|
| 访问日志页面 | 如何进入执行日志功能 | [快速开始](./AGENT_LOGS_QUICK_START.md#访问方式) |
| Agent 执行日志 | 查看 Agent 任务执行过程 | [Tab 1 详解](./AGENT_LOGS_GUIDE.md#agent-执行日志) |
| AI 对话快照 | 查看自动采集的 AI 对话 | [Tab 2 详解](./AGENT_LOGS_GUIDE.md#ai-对话快照) |
| 日期摘要统计 | 查看当日统计数据 | [Tab 3 详解](./AGENT_LOGS_GUIDE.md#日期摘要) |
| 日期选择 | 查看历史日期的日志 | [日期导航](./AGENT_LOGS_QUICK_START.md#日期选择) |
| 平台识别 | AI 平台自动识别原理 | [平台识别](./AGENT_LOGS_GUIDE.md#ai-平台识别) |
| API 接口 | 获取日志数据的 API | [API 文档](./AGENT_LOGS_GUIDE.md#api-接口) |
| 常见问题 | FAQ 和故障排查 | [FAQ](./AGENT_LOGS_QUICK_START.md#常见问题) |
| 技术实现 | 架构和实现细节 | [技术实现](./AGENT_LOGS_COMPLETION_REPORT.md#技术实现) |

---

## 🎯 按需求查找文档

### 👤 **我是普通用户，想快速了解**
→ 阅读: [AGENT_LOGS_QUICK_START.md](./AGENT_LOGS_QUICK_START.md)
- 2-3 分钟了解基本功能
- 5 分钟学会所有操作

### 👨‍💻 **我是开发者，想了解技术细节**
→ 阅读: [AGENT_LOGS_GUIDE.md](./AGENT_LOGS_GUIDE.md) + [AGENT_LOGS_COMPLETION_REPORT.md](./AGENT_LOGS_COMPLETION_REPORT.md)
- 完整的架构说明
- API 接口文档
- 数据格式规范

### 👔 **我是项目经理，想了解完成情况**
→ 阅读: [AGENT_LOGS_COMPLETION_REPORT.md](./AGENT_LOGS_COMPLETION_REPORT.md)
- 功能完成清单
- 测试结果和验收结论
- 后续优化方向

### 🐛 **我遇到了问题，需要排查**
→ 查看: [AGENT_LOGS_QUICK_START.md#常见问题](./AGENT_LOGS_QUICK_START.md#常见问题)
→ 或: [AGENT_LOGS_GUIDE.md#常见问题](./AGENT_LOGS_GUIDE.md#常见问题)

### ⏱️ **我只有 2 分钟，需要速查**
→ 看下方的[快速参考卡](#快速参考卡)

---

## ⚡ 快速参考卡

```
╔════════════════════════════════════════════════════════════════╗
║                  Agent 执行日志 - 快速参考                   ║
╚════════════════════════════════════════════════════════════════╝

🚀 快速启动:
   $ bash start-all.sh
   访问: http://localhost:5100/agent/logs

📋 三大功能:
   1️⃣  Agent 执行日志 - 任务执行过程
   2️⃣  AI 对话快照 - DeepSeek/ChatGPT 对话
   3️⃣  日期摘要 - 统计数据和成就

🔍 使用步骤:
   1. 选择日期
   2. 点击 "刷新" 加载
   3. 切换标签页查看
   4. 点击 "展开全文" 看完整内容

📁 数据来源:
   /Users/macbookair/Obsidian Vault/daily/YYYY-MM-DD.md

🛠️  API 端点:
   GET /api/agent/logs?date=2026-01-11

❓ 问题:
   • 看不到日志? → 点击刷新，检查日期
   • 看不完整? → 点击 "展开全文"
   • 要导出? → 用浏览器 "保存网页"

✨ 关键特性:
   ✅ 自动采集日志和对话
   ✅ 自动识别 AI 平台
   ✅ 支持历史日期查询
   ✅ 零配置开箱即用
```

---

## 📞 需要帮助？

### 按问题类型查找答案

**"功能不工作"** 
→ [FAQ - 为什么看不到最新日志？](./AGENT_LOGS_QUICK_START.md#q1-为什么看不到最新的日志)

**"我想导出数据"**
→ [FAQ - 如何导出日志？](./AGENT_LOGS_QUICK_START.md#q2-如何导出日志)

**"对话内容不显示"**
→ [FAQ - 对话内容不显示怎么办？](./AGENT_LOGS_QUICK_START.md#q4-对话内容不显示怎么办)

**"如何 API 调用"**
→ [API 接口文档](./AGENT_LOGS_GUIDE.md#api-接口)

**"想理解架构"**
→ [数据流向和架构](./AGENT_LOGS_GUIDE.md#数据流向) + [技术实现](./AGENT_LOGS_COMPLETION_REPORT.md#技术实现)

---

## 📊 部署文件一览

**后端实现** (2 个文件):
- `second_brain/agent_engine/log_parser.py` - 日志解析模块
- `second_brain/api/server.py` - API 端点实现

**前端实现** (3 个文件):
- `frontend/src/app/views/agent/Logs.vue` - 日志查看组件
- `frontend/src/app/api/shadow.js` - API 调用包装
- `frontend/src/app/router/menus.js` - 菜单配置

**文档** (4 个文件):
- `AGENT_LOGS_QUICK_START.md` - 快速开始
- `AGENT_LOGS_GUIDE.md` - 完整指南
- `AGENT_LOGS_COMPLETION_REPORT.md` - 完成报告
- `README.md` - 已更新

---

## 🔄 文档更新历史

| 日期 | 内容 | 版本 |
|------|------|------|
| 2025-01-11 | 初次发布，功能完成 | 1.0 |

---

## 🎉 功能已就绪！

所有文档、代码和测试都已完成。立即开始使用：

```bash
$ bash start-all.sh
# 然后访问: http://localhost:5100/agent/logs
```

祝你使用愉快！ 🚀

---

*最后更新: 2025-01-11*
