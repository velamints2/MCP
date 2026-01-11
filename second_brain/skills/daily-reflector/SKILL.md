# Skill: daily-reflector

## Description
作为“每日反思官”，基于认知流碎片的原始流水记录、新增笔记和长期记忆，自动生成一份深度复盘报告。

## Input Specification
- `date`: 复盘日期 (YYYY-MM-DD)，如果不填则解析今天 (String)
- `force`: 是否强制重新生成并覆盖已存在的复盘，默认为 false (Boolean)

## Rules
1. 必须调用内部的认知蒸馏逻辑。
2. 报告应包含时间轴、自动整理的笔记链接和深度总结。
3. 遵循用户在 memory/ 中的个人原则。
