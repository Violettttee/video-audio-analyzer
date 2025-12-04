# 作者简介

除去本模块以外的介绍主要是AI写的，做这个项目的目的是b站刷到一些投研会视频，但这类视频通常都要几十分钟，且没有一个提取字幕的工具，所以想着找找市面上的ASR方法，借助一些b站视频下载的网站逆向下载视频，将视频转为mp3，用openai的whisper模型做提取，实际看了一些提取，尽管标点上会有些问题，但是准确率感觉还是可以的，现在的AI模型显然是足够做信息提取和分析的，考虑到国内VPN的情况，项目中的AI分析只通过了火山引擎进行调用；

# 免责申明

1. 本软件只提供视频解析，不提供任何资源上传、存储到服务器的功能。

2. 本软件仅解析来自B站的内容，不会对解析到的音视频进行二次编码，部分视频会进行有限的格式转换、拼接等操作。
本软件解析得到的所有内容均来自B站UP主上传、分享，其版权均归原作者所有。内容提供者、上传者(UP主)应对其提供、上传的内容承担全部责任。

3. **本软件提供的所有内容，仅可用作学习交流使用，未经原作者授权，禁止用于其他用途。请在下载24小时内删除。为尊重作者版权，请前往资源的原始发布网站观看，支持原创，谢谢。**

4. 因使用本软件产生的版权问题，软件作者概不负责。

# 音频/视频分析工具

一个功能强大的音频和视频内容分析工具，支持从在线视频平台下载、音频转录、智能内容分析等功能。

## 功能特性

- **多源输入支持**
  - 本地音频文件 (mp3, wav, m4a, flac, aac)
  - 本地视频文件 (mp4, mkv, avi, mov, flv, webm)
  - 在线视频URL (B站、抖音、YouTube等)

- **智能音频转录**
  - 使用 OpenAI Whisper 模型进行高质量语音识别
  - 支持多语言转录（默认中文）
  - 自动分段和时间戳标注

- **智能内容分析**
  - 自动检测内容类型（算法/编程、金融、通用）
  - 针对不同内容类型使用专业的分析模板
  - 支持多个 LLM 厂商（火山引擎豆包、Google Gemini）

- **高效缓存机制**
  - URL 下载缓存，避免重复下载
  - 自动管理缓存文件

- **智能代理支持**
  - 默认启用免费代理，突破API访问限制
  - 自动重试机制，失败时自动切换代理
  - 可配置代理参数

## 项目结构

```
AudioAnalysis/
├── src/                      # 源代码目录
│   ├── models/              # LLM模型封装
│   │   ├── base.py         # 基础模型类
│   │   ├── volcengine_model.py  # 火山引擎模型
│   │   ├── gemini_model.py      # Gemini模型
│   │   └── factory.py      # 模型工厂
│   ├── utils/              # 工具模块
│   │   ├── cache_manager.py    # 缓存管理
│   │   ├── proxy_manager.py    # 代理管理
│   │   └── video_downloader.py # 视频下载
│   ├── config.py           # 配置管理
│   ├── prompts.py          # Prompt模板管理
│   └── pipeline.py         # 主流程管道
├── data/                    # 数据目录
│   ├── cache/              # 缓存文件
│   ├── videos/             # 下载的视频
│   ├── audios/             # 转换的音频
│   └── transcripts/        # 转录和分析结果
├── logs/                    # 日志文件
├── model/                   # Whisper模型文件
├── cli.py                   # 命令行入口
├── requirements.txt         # 依赖列表
└── README.md               # 项目文档
```

## 安装

### 1. 系统依赖

首先安装 FFmpeg：

```bash
# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# Arch Linux
sudo pacman -S ffmpeg

# MacOS
brew install ffmpeg

# Windows (使用 Chocolatey)
choco install ffmpeg
```

### 2. Python依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 3. 下载 Whisper 模型

将 Whisper 模型文件放置在 `model/` 目录下，例如：
```
model/large-v3.pt
```

## 使用方法

### 基础用法

```bash
# 分析本地音频文件
python cli.py analyze audio.mp3

# 分析本地视频文件
python cli.py analyze video.mp4

# 分析在线视频
python cli.py analyze https://www.bilibili.com/video/BV1234567890
```

### 高级用法

```bash
# 指定 LLM 厂商和模型
python cli.py analyze audio.mp3 --vendor gemini --model gemini-3-pro-preview

# 指定内容类型（跳过自动检测）
python cli.py analyze audio.mp3 --content-type algorithm

# 不保存结果到文件
python cli.py analyze audio.mp3 --no-save

# 启用详细日志
python cli.py analyze audio.mp3 --verbose

# 禁用代理（默认启用）
python cli.py analyze audio.mp3 --no-proxy
```

### 管理工具

```bash
# 列出所有支持的厂商
python cli.py list-vendors

# 列出指定厂商的所有模型
python cli.py list-models volcengine
python cli.py list-models gemini

# 查看缓存列表
python cli.py cache-list

# 查看缓存统计
python cli.py cache-stats

# 清理无效缓存
python cli.py cache-clean

# 清空所有缓存
python cli.py cache-clean --all
```

## 配置

### 环境变量

```bash
# 火山引擎 API Key（可选，有默认值）
export ARK_API_KEY="your_api_key_here"
```

### 修改默认配置

编辑 `src/config.py` 文件可以修改：

- Whisper 模型路径
- 默认 LLM 厂商和模型
- 音频转换参数
- 文件存储路径
- 代理配置（是否启用、超时时间、重试次数等）
- 等等

### 代理配置

默认启用免费代理功能，可在 `src/config.py` 中修改：

```python
@dataclass
class ProxyConfig:
    use_proxy: bool = True              # 是否启用代理
    proxy_timeout: float = 1.0          # 代理超时时间
    proxy_countries: tuple = ('US', 'CA', 'DE', 'FR', 'GB')  # 代理国家
    proxy_random: bool = True           # 是否随机选择
    proxy_max_retries: int = 3          # 最大重试次数
```

## 工作流程

1. **输入处理**
   - 判断输入类型（URL/视频/音频）
   - 如果是 URL，检查缓存并下载视频（自动使用代理，失败时重试）
   - 如果是视频，转换为音频

2. **音频转录**
   - 使用 Whisper 模型将音频转换为文字
   - 生成分段文本和时间戳

3. **内容分析**
   - 自动检测内容类型（或使用指定类型）
   - 根据内容类型选择合适的分析模板
   - 调用 LLM 进行深度分析

4. **结果保存**
   - 保存转录文本（.txt）
   - 保存分析结果（.md）

## 支持的内容类型

### algorithm - 算法/编程类
适用于：算法讲解、代码实现、技术教程等内容

分析维度：
- 核心主题
- 关键知识点
- 算法原理/实现细节
- 复杂度分析
- 应用场景
- 关键代码片段
- 总结与建议

### finance - 金融类
适用于：金融分析、投资建议、市场解读等内容

分析维度：
- 核心议题
- 关键观点
- 市场分析
- 数据与证据
- 风险与机遇
- 投资建议/策略
- 总结与展望

### general - 通用类
适用于：其他一般性内容

分析维度：
- 内容概要
- 核心要点
- 详细分析
- 关键信息
- 总结

## 支持的 LLM

### 火山引擎（豆包）
- doubao-seed-1-6-thinking-250715

### Google Gemini
- gemini-2.5-pro
- gemini-3-pro-preview

## 示例输出

```
================================================================================
转录结果:
================================================================================
今天我们来讲解一个经典的算法问题：如何实现快速排序...

================================================================================
分析结果:
================================================================================
## 核心主题
本段内容介绍了快速排序算法的基本原理和实现方法。

## 关键知识点
1. 分治策略
2. 基准元素选择
3. 分区操作
...
```

## 开发者

### 添加新的 LLM 厂商

1. 在 `src/models/` 下创建新的模型类，继承 `BaseModel`
2. 实现 `generate()` 和 `get_available_models()` 方法
3. 在 `src/models/factory.py` 的 `VENDORS` 字典中注册

### 自定义 Prompt 模板

编辑 `src/prompts.py` 文件，添加或修改分析模板。

## 常见问题

**Q: Whisper 模型在哪里下载？**
A: 可以从 OpenAI 官方仓库下载：https://github.com/openai/whisper

**Q: 如何更换默认的 LLM？**
A: 编辑 `src/config.py` 中的 `default_vendor` 和 `default_model` 配置。

**Q: 缓存文件在哪里？**
A: 默认在 `data/cache/url_cache.json`。

**Q: 如何清理磁盘空间？**
A: 使用 `python cli.py cache-clean --all` 清理缓存，或手动删除 `data/` 目录下的文件。

**Q: 视频下载失败怎么办？**
A: 程序默认启用免费代理，会自动重试。如果仍失败：
- 查看日志 `logs/audio_analysis.log` 了解详细错误
- 多次重试（代理每次都会更换）
- 确保已安装 `pip install free-proxy`
- 如不需要代理，可使用 `--no-proxy` 参数

**Q: 如何禁用代理？**
A: 两种方式：
1. 命令行：`python cli.py analyze <文件> --no-proxy`
2. 配置文件：编辑 `src/config.py`，设置 `use_proxy = False`

**Q: 代理功能是否影响性能？**
A: 首次尝试不使用代理直接访问，失败后才启用代理。正常情况下不影响性能。

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
