# Skill: fill-web-form

## Description
基于 Playwright 实现的浏览器自动化工具。能够自动打开网页、定位表单字段、填充数据并提交。

## Input Specification
- `url`: 目标网页 URL (String)
- `form_data`: 键值对映射，Key 为选择器（如 #id, .class）或字段名，Value 为要填充的文本 (Object)
- `submit_selector`: 提交按钮的选择器 (String)

## Rules
1. 始终在填充前检查元素是否可见。
2. 操作完成后进行截图，以便进行人工审计。
3. 遵循严格的隐私保护，不应在日志中打印敏感填充值。

## 技能元数据
category: "网页自动化"
author: "System"
version: "1.0"
