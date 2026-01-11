# Skill: semantic-search

## Description
基于本地 FAISS 向量库，对 Obsidian 全库笔记进行秒级语义检索。支持自然语言查询，能够跨越关键词限制找到含义最相关的笔记片段。

## Input Specification
- `query`: 自然语言查询词 (String)
- `k`: 返回的最相关结果数量，默认为 5 (Number)

## Rules
1. 优先返回得分（Score）最高的结果。
2. 每个结果应包含笔记标题、路径以及匹配文本的片段预览。
3. 如果结果得分低于 0.3，应提醒用户可能相关度较低。
