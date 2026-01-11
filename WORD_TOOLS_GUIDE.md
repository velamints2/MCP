# Word 文档工具使用指南

## 🎯 功能概述

Agent 现在拥有以下 **Word 文档填充工具**：

### 1. **fill_word_document** - 填充 Word 文档
在已有格式的 Word 模板中填充信息，完全保留原有格式、样式、表格、图片等。

**使用场景：**
- 公司合同填充（法律顾问保留格式，只填空白处）
- 报表生成（表格结构完整，只更新数值）
- 证书颁发（模板固定，批量填充姓名等信息）

### 2. **list_word_templates** - 列出可用模板
查看 `templates/` 目录中所有可用的 Word 模板文件。

### 3. **extract_word_fields** - 提取模板字段
自动分析 Word 模板中的所有占位符字段，帮助您了解需要填充哪些信息。

---

## 📋 快速开始

### 第 1 步：安装依赖
```bash
pip install docxtpl python-docx
```

### 第 2 步：准备 Word 模板
1. 用 Microsoft Word / WPS / LibreOffice 打开您的文档
2. 在需要填充的位置插入占位符，格式为：`{{ 字段名 }}`
3. 保存文件为 `.docx` 格式
4. 将模板放入 `Agent_test/templates/` 目录

### 第 3 步：通过 Agent 调用工具
```
对 Agent 说：列出所有可用的 Word 模板

对 Agent 说：从 "company_form.docx" 中提取字段

对 Agent 说：使用以下数据填充 company_form.docx：
- 公司名：某某有限公司
- 地址：北京市朝阳区
- 联系人：张三
- 电话：010-12345678
输出到 output/company_filled.docx
```

---

## 📝 模板编写示例

### 简单表单模板
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
公司信息表
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

公司名称：{{ company_name }}
公司地址：{{ company_address }}
联系电话：{{ phone }}
法人代表：{{ legal_representative }}
成立日期：{{ established_date }}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 表格模板
```
| 项目编号 | 项目名称 | 负责人 | 状态 |
|---------|---------|--------|------|
| 1 | {{ project_1_name }} | {{ project_1_owner }} | {{ project_1_status }} |
| 2 | {{ project_2_name }} | {{ project_2_owner }} | {{ project_2_status }} |
| 3 | {{ project_3_name }} | {{ project_3_owner }} | {{ project_3_status }} |
```

---

## ⚙️ 工作原理

### 内部流程
```
用户 Word 模板 (.docx)
    ↓
DocxTemplate 加载 (保留所有格式)
    ↓
Jinja2 模板引擎替换占位符
    ↓
生成新 Word 文档
    ↓
完全保留原有的：格式、样式、表格、图片、页眉页脚等
```

### 支持的字段类型
```python
# 简单字符串
{{ company_name }}  →  某某公司

# 数字
{{ amount }}  →  10000

# 日期
{{ date }}  →  2026-01-09

# 布尔值（条件）
{% if is_vip %}VIP 客户{% endif %}

# 列表（表格）
{% for item in items %}
  项目：{{ item.name }} - {{ item.price }}
{% endfor %}
```

---

## 💡 最佳实践

1. **占位符命名**
   - 使用有意义的英文或中文，如 `{{ company_name }}` 而不是 `{{ var1 }}`
   - 使用下划线连接多个单词

2. **格式保留**
   - 占位符可以在任何地方：正文、表格、页眉、页脚
   - 原文档的所有格式（字体、颜色、对齐等）都会被保留

3. **错误处理**
   - 如果模板中的占位符在数据中找不到，会被替换为空字符串
   - 缺少的字段不会导致错误，只会显示为空

4. **批量操作**
   - 多个占位符使用同一个字段名，会同时更新
   - 适合在一个模板中多次使用同一个信息

---

## 🔧 高级用法

### 条件内容块（可选字段）
如果某些内容只在特定条件下显示：

```
{% if is_business_customer %}
开票信息：
增值税号：{{ vat_number }}
{% endif %}
```

### 列表循环（批量数据）
如果需要在模板中重复填充列表项：

```
员工信息：
{% for employee in employees %}
- {{ employee.name }}: {{ employee.position }}
{% endfor %}
```

---

## 📚 相关文档

- [docxtpl 官方文档](https://docxtpl.readthedocs.io/)
- [Jinja2 模板语法](https://jinja.palletsprojects.com/)

---

## 🎓 示例项目结构
```
Agent_test/
├── templates/
│   ├── company_form.docx          # 公司信息表模板
│   ├── contract_template.docx     # 合同模板
│   └── report_template.docx       # 报告模板
└── output/
    └── company_filled.docx        # 生成的已填充文档
```
