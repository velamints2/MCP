# Skill: knowledge-distiller

## Description
从高密度的数字流水记录中识别“金子”（高价值的深度对话或技术笔记），并自动将其持久化为结构化的双链笔记。

## Input Specification
- `logs`: 原始流水记录 (String)
- `vault_path`: Obsidian Vault 的绝对路径 (String)

## Rules
1. 识别长度超过 1500 字且具有逻辑结构的对话段落。
2. 忽略剪贴板中的纯代码片段或短消息。
3. 重点识别带有 `Source: Browser` 标签的 AI 对话记录。
4. 使用系统内置的 Archivist 管道执行标准化整理。
