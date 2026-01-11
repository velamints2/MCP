# 🖼️ 截图AI视觉分析功能使用指南

## 📊 当前状态

✅ **截图功能**: 正常工作，已保存到 `~/Pictures/second_brain_screenshots/`  
⚠️ **AI视觉分析**: 超时（本地视觉模型未运行）

---

## 🔧 问题修复

### 已修复的问题

1. ✅ **datetime导入错误**: 已在 `server.py` 中添加 `from datetime import datetime`
2. ✅ **超时设置优化**: 
   - 连接超时：5秒（快速检测服务是否可用）
   - 总超时：30秒（给模型足够处理时间）
3. ✅ **错误处理细化**: 区分连接超时、读取超时、连接错误，提供更明确的日志信息

---

## 🚀 启用AI视觉分析（可选）

系统默认会尝试使用本地视觉模型分析截图。如果不启用，截图仍会正常保存，只是没有AI分析描述。

### 方案1: 使用 LM Studio（推荐，最简单）

#### 1. 下载安装 LM Studio
- 官网: https://lmstudio.ai/
- 支持 macOS/Windows/Linux
- 免费使用

#### 2. 下载支持视觉的模型
在 LM Studio 中搜索并下载以下模型之一：
- **LLaVA 1.5** (推荐，速度快)
  - `llava-v1.5-7b-Q4_K_M.gguf`
- **LLaVA 1.6** (更准确)
  - `llava-v1.6-mistral-7b-Q4_K_M.gguf`
- **Bakllava** (备选)
  - `bakllava-1-Q4_K_M.gguf`

#### 3. 启动本地服务器
1. 在 LM Studio 中加载已下载的视觉模型
2. 点击 "Start Server" 按钮
3. 确保端口为 **1234** (默认)
4. 测试连接:
   ```bash
   curl http://localhost:1234/v1/models
   ```

#### 4. 验证视觉分析
系统会在下一次截图时（每5分钟）自动调用视觉模型。

---

### 方案2: 使用 Ollama（更灵活）

#### 1. 安装 Ollama
```bash
brew install ollama
```

#### 2. 下载视觉模型
```bash
ollama pull llava
```

#### 3. 修改代码端口
编辑 `second_brain/agent_engine/cognitive_stream_collector/collector.py`:
```python
# 将第543行改为:
"http://localhost:11434/v1/chat/completions",  # Ollama 默认端口
```

#### 4. 启动 Ollama 服务
```bash
ollama serve
```

---

### 方案3: 禁用视觉分析（仅保存截图）

如果不需要AI分析，可以完全禁用以避免超时警告：

编辑 `second_brain/agent_engine/cognitive_stream_collector/collector.py`:

```python
def capture_screenshot(self, analyze: bool = False) -> Dict[str, Any]:  # 改为 False
    """捕获屏幕截图（可选AI分析）"""
```

或在调用时传入 `analyze=False`:
```python
screenshot_result = collector.capture_screenshot(analyze=False)
```

---

## 🧪 测试视觉分析

### 1. 手动测试视觉模型连接
```bash
curl -X POST http://localhost:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "local-model",
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 10
  }'
```

预期输出: JSON格式的响应，包含 `choices` 字段

### 2. 等待下一次自动截图
系统每5分钟（background_ingest_loop的第5次迭代）会自动截图并分析。

### 3. 查看日志
```bash
tail -f /private/tmp/backend.log | grep -E "截图|视觉|screenshot"
```

成功的日志示例:
```
INFO:📸 截图已保存: /Users/xxx/.second_brain/screenshots/screen_20260111_150000.png
INFO:🔍 截图分析完成: 用户正在使用Safari浏览器，打开了GitHub页面，查看代码仓库...
INFO:✅ Screenshot analysis archived.
```

---

## 📂 截图存储

- **位置**: `~/Pictures/second_brain_screenshots/`
- **命名**: `screen_YYYYMMDD_HHMMSS.png`
- **清理策略**: 
  - 保留最近24小时的截图
  - 或最多保留50张截图
  - 自动清理旧截图

---

## 🔍 故障排查

### 问题: 一直显示"视觉分析超时"
**原因**: LM Studio 或 Ollama 未启动，或端口不正确

**解决**:
1. 确认服务运行: `ps aux | grep -E "lm.?studio|ollama"`
2. 测试端口连接: `curl http://localhost:1234/v1/models`
3. 查看错误日志: `tail -100 /private/tmp/backend.log | grep "视觉"`

### 问题: 视觉模型分析很慢
**原因**: 模型太大或图片分辨率过高

**解决**:
1. 使用量化版本（Q4_K_M）而非完整版本
2. 降低截图分辨率（修改 `screencapture` 参数）
3. 增加超时时间（在collector.py中修改 `timeout` 值）

### 问题: 分析内容不准确
**原因**: 模型能力或 prompt 不够好

**解决**:
1. 尝试更大的模型（如 llava-v1.6-vicuna-13b）
2. 优化 prompt（在 `_analyze_screenshot` 方法中修改提示词）
3. 提供更多上下文信息

---

## 💡 最佳实践

1. **选择合适的模型**:
   - 7B 模型：速度快，适合实时分析
   - 13B 模型：准确度高，适合深度分析

2. **优化截图频率**:
   - 默认5分钟截图一次
   - 可在 `server.py` 中修改 `if count % 5 == 0` 调整频率

3. **平衡性能与功能**:
   - 如果机器性能有限，建议禁用视觉分析
   - 截图功能本身开销很小，可以保留

4. **查看分析结果**:
   - 在每日笔记中查看: `~/.second_brain/vault/daily/YYYY-MM-DD.md`
   - 搜索 "📸 屏幕快照分析"

---

## 📊 性能指标

| 模型 | 内存占用 | 分析速度 | 准确度 |
|-----|---------|---------|--------|
| llava-1.5-7b-Q4 | ~4GB | ~5-10秒 | ⭐⭐⭐ |
| llava-1.6-7b-Q4 | ~4GB | ~8-15秒 | ⭐⭐⭐⭐ |
| llava-1.6-13b-Q4 | ~8GB | ~15-30秒 | ⭐⭐⭐⭐⭐ |

---

## ✅ 总结

**当前状态**: 截图正常，视觉分析超时（模型未启动）

**推荐操作**:
1. 如果需要AI分析：安装 LM Studio + 下载 llava-1.5 模型
2. 如果不需要AI分析：忽略超时警告，或修改代码禁用
3. 截图文件会正常保存，可以后续手动查看

**已修复**: datetime 导入错误，优化超时设置，细化错误提示

**下次重启后端生效**: 需要重启 `python -m second_brain.api.server` 使修复生效
