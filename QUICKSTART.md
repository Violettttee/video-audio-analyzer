# 快速开始指南

## 5分钟快速上手

### 1. 安装依赖

```bash
# 安装Python依赖（包括free-proxy代理库）
pip install -r requirements.txt

# 确保已安装FFmpeg
ffmpeg -version
```

### 2. 运行第一个示例

```bash
# 分析本地音频文件
python cli.py analyze test.mp3
```

就这么简单！程序会自动：
1. 使用Whisper转录音频
2. 检测内容类型
3. 调用LLM进行分析
4. 保存结果到 `data/transcripts/` 目录

### 3. 查看结果

```bash
# 转录文本
cat data/transcripts/test_transcript.txt

# 分析结果
cat data/transcripts/test_analysis.md
```

## 常用命令速查

### 分析任务

```bash
# 分析音频
python cli.py analyze audio.mp3

# 分析视频
python cli.py analyze video.mp4

# 分析在线视频（会自动下载）
python cli.py analyze https://www.bilibili.com/video/BV1234567890

# 指定内容类型
python cli.py analyze audio.mp3 --content-type algorithm

# 使用Gemini模型
python cli.py analyze audio.mp3 --vendor gemini --model gemini-3-pro-preview
```

### 模型管理

```bash
# 查看支持的厂商
python cli.py list-vendors

# 查看某个厂商的所有模型
python cli.py list-models volcengine
python cli.py list-models gemini
```

### 缓存管理

```bash
# 查看缓存列表
python cli.py cache-list

# 查看缓存统计
python cli.py cache-stats

# 清理无效缓存
python cli.py cache-clean

# 清空所有缓存
python cli.py cache-clean --all
```

## 编程接口使用

### 基础示例

```python
from src.pipeline import AudioAnalysisPipeline

# 创建管道
pipeline = AudioAnalysisPipeline()

# 运行分析
result = pipeline.run("audio.mp3")

# 获取结果
print(result["transcript"])  # 转录文本
print(result["analysis"])    # 分析结果
```

### 自定义配置

```python
# 使用Gemini模型
pipeline = AudioAnalysisPipeline(
    vendor="gemini",
    model_name="gemini-3-pro-preview"
)

# 指定内容类型
result = pipeline.run(
    "audio.mp3",
    content_type="algorithm",
    save_results=True
)
```

### 只做转录

```python
pipeline = AudioAnalysisPipeline()

# 只转录音频
transcript = pipeline.transcribe_audio("audio.mp3")

# 完整文本
print(transcript["text"])

# 分段文本（带时间戳）
for seg in transcript["segments"]:
    print(f"[{seg['start']:.1f}s] {seg['text']}")
```

## 常见问题

### Q1: 转录速度慢怎么办？
使用更小的Whisper模型（如 base 或 small），修改 `src/config.py`:
```python
WHISPER_MODEL_PATH = MODEL_DIR / "base.pt"
```

### Q2: 如何更换默认LLM？
修改 `src/config.py`:
```python
default_vendor = "gemini"
default_model = "gemini-3-pro-preview"
```

### Q3: 视频下载失败？
- 检查网络连接
- 查看 `logs/audio_analysis.log` 获取详细错误信息
- 某些网站可能有访问限制

### Q4: 分析结果不理想？
- 尝试不同的LLM模型
- 编辑 `src/prompts.py` 自定义Prompt模板
- 手动指定内容类型 `--content-type`

### Q5: 如何批量处理？
使用shell脚本：
```bash
for file in *.mp3; do
    python cli.py analyze "$file"
done
```

### Q6: 视频下载总是失败？
- 默认已启用免费代理，会自动重试
- 查看日志 `logs/audio_analysis.log` 了解详情
- 多次尝试（每次都会使用新代理）
- 详细说明见 [PROXY_GUIDE.md](PROXY_GUIDE.md)

## 下一步

- 阅读 [README.md](README.md) 了解完整功能
- 阅读 [ARCHITECTURE.md](ARCHITECTURE.md) 了解项目架构
- 阅读 [PROXY_GUIDE.md](PROXY_GUIDE.md) 了解代理功能
- 查看 [example.py](example.py) 学习更多用法
- 根据需求自定义 `src/config.py` 和 `src/prompts.py`

## 获取帮助

```bash
# 查看命令行帮助
python cli.py --help
python cli.py analyze --help
```

祝使用愉快！
