# 🚀 第二大脑增强功能快速参考

## 📊 功能总览

| 增强功能 | 作用 | 触发方式 | 数据存储 |
|---------|------|---------|---------|
| 🔗 思想连接者 | 建立笔记间异质连接 | 自动（写入笔记后） | 追加到每日笔记末尾 |
| 🧠 批判性思考 | 识别认知偏差、挑战假设 | 自动（每日复盘） | 追加到复盘报告 + `memory/bias_history.md` |
| 🤔 元认知监控 | 监控AI思考质量 | 自动（后台） | `memory/metacognition_log.jsonl` |
| 📈 思想演化追踪 | 追踪主题认知变化 | 手动调用 | `memory/thought_evolution.json` |

---

## ⚡ 快速使用

### 自动功能（无需操作）
```bash
# 正常使用系统，增强功能会自动触发
# ✅ 每次写入笔记 → 自动建立思想连接
# ✅ 每日复盘 → 自动添加批判性思考分析
# ✅ 每次AI回答 → 后台记录元认知质量评分
```

### 手动功能
```python
# 1. 追踪某个主题的思想演化
from second_brain.agent_engine.thought_evolution_tracker import ThoughtEvolutionTracker
tracker = ThoughtEvolutionTracker()
print(tracker.track_evolution("工作流程优化"))

# 2. 生成元认知改进报告
from second_brain.agent_engine.metacognition_monitor import MetacognitionMonitor
monitor = MetacognitionMonitor()
print(monitor.generate_improvement_report(days=7))

# 3. 挑战一个假设
from second_brain.agent_engine.critical_thinker import CriticalThinker
thinker = CriticalThinker()
print(thinker.challenge_assumption("这个项目一定会成功"))

# 4. 手动建立连接
from second_brain.agent_engine.thought_connector import ThoughtConnector
connector = ThoughtConnector()
connections = connector.build_connections(
    new_note_path="path/to/note.md",
    related_notes_paths=["path/to/related.md"]
)
```

---

## 🧪 测试

```bash
# 运行完整测试
python test_enhancements.py

# 预期结果：测试4个增强功能，输出分析示例
```

---

## 🎛️ 配置开关

### 启用/禁用思想连接者
```python
# 在 second_brain/agent_engine/cognitive_stream_collector/archivist_adapter.py
archivist = ArchivistAdapter(
    vault_path="~/.second_brain/vault",
    enable_connector=True  # False 禁用
)
```

### 启用/禁用批判性思考和元认知监控
```python
# 在 second_brain/workflows/reflector.py
reflector = Reflector(
    vault_path="~/.second_brain/vault",
    enable_critical_thinking=True,  # False 禁用
    enable_metacognition=True       # False 禁用
)
```

---

## 📂 数据位置

```
~/.second_brain/vault/
├── daily/
│   └── 2024-XX-XX.md              # 📝 包含思想连接 + 批判性分析
├── memory/
│   ├── bias_history.md            # 🧠 认知偏差历史
│   ├── metacognition_log.jsonl    # 🤔 元认知质量日志
│   ├── thought_evolution.json     # 📈 思想演化数据库
│   └── user_interests.md          # 🎯 用户兴趣档案
```

---

## 🔍 常见问题

### Q: 如何查看思想连接？
A: 打开任意每日笔记（`daily/YYYY-MM-DD.md`），滚动到末尾查看 `## 🔗 思想连接` 章节。

### Q: 如何查看批判性思考分析？
A: 打开复盘报告，滚动到末尾查看 `## 🧠 批判性思考` 章节。

### Q: 元认知监控在哪里？
A: 不会直接显示在笔记中，运行以下代码查看报告：
```python
from second_brain.agent_engine.metacognition_monitor import MetacognitionMonitor
print(MetacognitionMonitor().generate_improvement_report(days=7))
```

### Q: 如何手动追踪思想演化？
A: 运行以下代码：
```python
from second_brain.agent_engine.thought_evolution_tracker import ThoughtEvolutionTracker
print(ThoughtEvolutionTracker().track_evolution("你的主题"))
```

### Q: 如果不想要某个功能怎么办？
A: 修改对应的 `enable_xxx=False` 参数（见上方配置开关部分）。

---

## 📚 完整文档

- **详细使用指南**: [ENHANCEMENTS_GUIDE.md](ENHANCEMENTS_GUIDE.md)
- **实施报告**: [ENHANCEMENTS_COMPLETION_REPORT.md](ENHANCEMENTS_COMPLETION_REPORT.md)
- **项目README**: [README.md](README.md)

---

## 🎯 推荐工作流

### 每日
1. ✅ 正常使用系统（自动收集、整理、复盘）
2. ✅ 查看复盘报告中的批判性思考部分
3. ✅ 对重要决策手动调用 `challenge_assumption()`

### 每周
1. ✅ 回顾 `memory/bias_history.md`，识别重复模式
2. ✅ 生成元认知改进报告，设定下周目标
3. ✅ 查看笔记中的思想连接，选择感兴趣的探索

### 每月
1. ✅ 追踪核心主题的思想演化
2. ✅ 识别跨主题的认知模式
3. ✅ 对比不同时期的认知状态

---

**享受更智能的第二大脑！** 🎉
