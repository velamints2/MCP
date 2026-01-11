# Skill: archive-conversation-to-note

## Description
作为“知识档案员 (Archivist)”，分析用户提供的原始文本/对话，将其整理成一篇符合 Obsidian 规范（Zettelkasten 风格）的结构化笔记。

## Input Specification
- `raw_text`: 原始文本或对话内容 (String)

## Rules
1. 自动提取核心主题作为标题。
2. 生成符合项目规范的 YAML Frontmatter。
3. 提取关键概念并添加双链 [[]]。
4. 提炼一句话总结（TL;DR）。
5. 默认归档至 notes 目录。
