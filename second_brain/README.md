# Second Brain - MVP Phase 1

> 基于 LangChain + MCP + Obsidian 的本地 AI 知识管理系统

## 🎯 MVP 核心功能

### Pipeline 1: The Archivist (对话整理)
将杂乱的对话/文本整理成结构化的 Obsidian 笔记

### Pipeline 2: The Reflector (每日复盘)
自动生成每日/每周复盘报告

### Pipeline 3: Shadow Employee (影子员工)
基于 **Claude Skills 范式** 的自治任务引擎，支持文档处理、网页自动化及远程服务器调度。

## 📁 目录结构

```
second_brain/
├── agent_engine/        # 🧩 影子员工核心引擎 (LangGraph)
├── skills/              # 📦 声明式技能包 (Skills Hub)
│   ├── fill-word-template/
│   ├── fill-web-form/
│   └── ...
├── config/
│   ├── settings.py      # 全局配置 & Vault 目录规范
│   └── prompts.py       # 核心 Prompt 模板
├── core/
│   ├── llm.py           # LLM 初始化
│   └── embeddings.py    # Embedding 后端
├── storage/
│   ├── obsidian.py      # Obsidian 文件操作
│   └── vault_scanner.py # Vault 扫描器（获取今日文件）
├── workflows/
│   ├── archivist.py     # Pipeline 1: 对话 -> 笔记
│   └── reflector.py     # Pipeline 2: 每日复盘
└── cli.py               # CLI 入口
```

## 🗂️ Obsidian Vault 目录规范

```
Your Vault/
├── inbox/      # 原始对话、速记（全量写入）
├── daily/      # 每日生成的日报（由 AI 汇总）
├── weekly/     # 每周复盘
├── notes/      # 结构化的原子笔记
├── memory/     # 长期记忆
│   ├── persona.md        # 个人偏好
│   ├── principles.md     # 原则
│   └── glossary.md       # 术语表
└── playbooks/  # 模板与 SOP
```

## 🚀 快速开始

### 1. 环境准备 (虚拟环境)

建议在项目根目录下创建并使用虚拟环境：

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# .env 文件
OBSIDIAN_VAULT_PATH=/path/to/your/vault
OPENAI_API_KEY=your_api_key
BASE_URL=https://api.openai.com/v1  # 或本地 LLM 地址
MODEL=gpt-4-turbo
```

### 2. 初始化 Vault 结构

```bash
python -m second_brain.cli init
```

### 3. 使用 Archivist 整理文本

```bash
# 直接输入文本
python -m second_brain.cli archive "今天学习了 RAG 的原理，它通过检索增强来提高 LLM 的回答准确性..."

# 从文件读取
python -m second_brain.cli archive --file notes.txt

# 指定标题
python -m second_brain.cli archive --title "RAG学习笔记" "..."
```

### 4. 生成每日复盘

```bash
# 生成今日复盘
python -m second_brain.cli daily

# 预览输入数据（不调用 LLM）
python -m second_brain.cli daily --preview

# 指定日期
python -m second_brain.cli daily --date 2024-01-15
```

### 5. 生成每周复盘

```bash
python -m second_brain.cli weekly
```

## 📝 代码示例

### 使用 Archivist

```python
from second_brain.workflows.archivist import Archivist

archivist = Archivist(vault_path="/path/to/vault")

# 同步调用
result = archivist.process("今天学习了 RAG...")
if result.success:
    print(f"笔记已创建: {result.file_path}")

# 异步调用
result = await archivist.aprocess("今天学习了 RAG...")
```

### 使用 Reflector

```python
from second_brain.workflows.reflector import Reflector

reflector = Reflector(vault_path="/path/to/vault")

# 生成今日复盘
result = reflector.generate_daily_review()

# 预览输入数据
inputs = reflector.preview_daily_inputs()
print(inputs["inbox_content"])
```

## 🔧 配置说明

### LLM 配置

支持任何 OpenAI 兼容的 API：
- OpenAI API
- Azure OpenAI
- 本地 LLM (Ollama, vLLM, etc.)

```python
from second_brain.core.llm import LLMClient, LLMConfig

# 自定义配置
config = LLMConfig(
    api_key="your-key",
    base_url="http://localhost:11434/v1",  # Ollama
    model="llama2",
    temperature=0.3
)
llm = LLMClient(config)
```

### Embedding 配置

支持多种 Embedding 后端：
- `st`: SentenceTransformer (本地，推荐)
- `openai`: OpenAI Embedding API
- `ollama`: Ollama Embedding

```bash
EMBED_BACKEND=st
EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

## 🛠️ 开发指南

### 添加新的 Workflow

1. 在 `workflows/` 下创建新模块
2. 继承或组合现有的 `LLMClient` 和 `ObsidianStorage`
3. 在 `prompts.py` 中添加对应的 Prompt 模板

### 扩展 Prompt

修改 `config/prompts.py` 中的模板：
- `NOTE_ORGANIZER_PROMPT`: 笔记整理
- `DAILY_REVIEW_PROMPT`: 每日复盘
- `WEEKLY_REVIEW_PROMPT`: 每周复盘

## 📋 命令参考

| 命令 | 说明 |
|------|------|
| `init` | 初始化 Vault 目录结构 |
| `archive` | 整理文本为笔记 |
| `daily` | 生成每日复盘 |
| `weekly` | 生成每周复盘 |
| `status` | 查看系统状态 |

## 🔗 与现有系统集成

Second Brain 设计为与现有 MCP Server 兼容：
- 可以直接使用 `src/obsidian_mcp/` 中的 MCP Server
- Agent (`Agent_test/`) 可以调用这些 Workflow 作为工具

## 📄 许可证

MIT License

