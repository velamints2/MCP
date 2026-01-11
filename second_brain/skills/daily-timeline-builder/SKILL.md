# Skill: daily-timeline-builder

## Description
分析原始数字足迹（Cognitive Stream），根据时间戳整理出一份小时级的时间轴总结。

## Input Specification
- `logs`: 包含时间戳的原始流水记录文本 (String)

## Rules
1. 每个小时总结为一段简洁的描述。
2. 识别关键的技术讨论和操作行为。
3. 过滤掉重复性或低价值的系统通知。
4. 输出格式为标准的 Markdown 列表。
