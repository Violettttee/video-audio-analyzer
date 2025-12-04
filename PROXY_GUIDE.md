# 代理功能使用指南

## 概述

本项目默认启用智能代理功能，可以帮助你：
- 突破API访问限制
- 绕过频率限制
- 提高下载成功率

## 工作原理

### 智能重试机制

```
用户请求下载视频
    ↓
首次尝试：直接访问API（不使用代理）
    ↓
成功？
├─ 是 → 直接返回结果 ✓
└─ 否 → 启用代理重试
    ↓
尝试1：获取代理A → 请求API
    ↓
成功？
├─ 是 → 返回结果 ✓
└─ 否 → 尝试2：获取代理B → 请求API
    ↓
成功？
├─ 是 → 返回结果 ✓
└─ 否 → 尝试3：获取代理C → 请求API
    ↓
成功/失败
```

### 关键特性

1. **无感知切换**：默认先尝试直接访问，失败后自动启用代理
2. **智能重试**：每次重试使用不同的代理
3. **可配置**：可以调整重试次数、超时时间、代理国家等

## 使用方法

### 1. 默认使用（推荐）

```bash
# 默认启用代理，无需额外参数
python cli.py analyze https://www.bilibili.com/video/BV1234567890
```

程序会自动：
1. 尝试直接访问
2. 失败时自动使用代理
3. 最多重试3次（可配置）

### 2. 禁用代理

有时候你可能想禁用代理：

```bash
# 方式1：命令行参数
python cli.py analyze video.mp4 --no-proxy

# 方式2：修改配置文件
# 编辑 src/config.py
use_proxy: bool = False
```

### 3. 编程接口

```python
from src.pipeline import AudioAnalysisPipeline
from src.config import config

# 禁用代理
config.proxy.use_proxy = False

# 创建管道
pipeline = AudioAnalysisPipeline()

# 运行分析
result = pipeline.run("https://example.com/video")
```

## 配置选项

编辑 `src/config.py` 中的 `ProxyConfig` 类：

```python
@dataclass
class ProxyConfig:
    # 是否启用代理
    use_proxy: bool = True

    # 代理超时时间（秒）
    proxy_timeout: float = 1.0

    # 代理国家列表
    proxy_countries: tuple = ('US', 'CA', 'DE', 'FR', 'GB')

    # 是否随机选择代理
    proxy_random: bool = True

    # 最大重试次数
    proxy_max_retries: int = 3
```

### 配置说明

- **use_proxy**: 全局开关，False则完全禁用代理功能
- **proxy_timeout**: 获取代理的超时时间，太长会影响速度
- **proxy_countries**: 代理服务器所在国家，可根据需要调整
- **proxy_random**: 是否随机选择，建议开启以提高成功率
- **proxy_max_retries**: 重试次数，建议3-5次

## 安装依赖

```bash
pip install free-proxy
```

如果未安装，代理功能会自动禁用，程序仍可正常运行（仅直接访问）。

## 日志查看

查看代理工作情况：

```bash
# 启用详细日志
python cli.py analyze video.mp4 --verbose

# 或查看日志文件
tail -f logs/audio_analysis.log
```

日志示例：

```
2025-12-01 14:30:00 - src.utils.proxy_manager - INFO - 正在获取免费代理...
2025-12-01 14:30:02 - src.utils.proxy_manager - INFO - 获取到代理: http://123.45.67.89:8080
2025-12-01 14:30:02 - src.utils.video_downloader - INFO - 使用代理: http://123.45.67.89:8080
2025-12-01 14:30:05 - src.utils.video_downloader - INFO - 调用SnapAny API: https://...
```

## 常见问题

### Q: 代理获取失败？

**现象**: 日志显示 "获取代理失败"

**原因**:
- 网络问题
- 免费代理源暂时不可用
- 被墙

**解决**:
1. 多试几次（每次都会尝试新代理）
2. 检查网络连接
3. 如不需要代理，使用 `--no-proxy`

### Q: 使用代理后还是失败？

**原因**:
- 获取的免费代理质量不佳
- API有更严格的限制

**解决**:
1. 增加重试次数（修改 `proxy_max_retries`）
2. 多次运行程序（每次都会尝试新代理）
3. 调整代理国家列表

### Q: 代理影响速度？

**答**: 不会。程序首先尝试直接访问，只有失败时才使用代理。

### Q: 想使用自己的代理？

目前版本使用免费代理。如需自定义代理，可修改 `src/utils/proxy_manager.py`：

```python
def get_proxy(self) -> Optional[str]:
    # 返回你自己的代理地址
    return "http://your-proxy:port"
```

## 高级用法

### 单独使用代理管理器

```python
from src.utils import proxy_manager

# 获取代理
proxy = proxy_manager.get_proxy()
print(f"代理地址: {proxy}")

# 获取requests格式的代理字典
proxies = proxy_manager.get_proxies_dict()
# {'http': 'http://...', 'https': 'http://...'}

# 使用代理发送请求
import requests
response = requests.get(url, proxies=proxies)

# 清除缓存的代理
proxy_manager.clear_proxy()
```

### 代理重试装饰器

```python
from src.utils import proxy_manager
import requests

def download_file(url, proxies=None):
    return requests.get(url, proxies=proxies)

# 使用代理重试
result = proxy_manager.retry_with_new_proxy(
    download_file,
    url="https://example.com/file"
)
```

## 技术细节

### 代理来源

使用 `free-proxy` 库，该库从以下来源获取免费代理：
- ProxyScrape
- FreeProxyList
- SSL Proxies
- 等等

### 代理验证

每个代理在返回前都会经过验证：
- 连接测试
- 超时检查
- 可用性验证

### 缓存机制

- 成功的代理会被缓存
- 失败时自动清除并获取新代理
- 每次重试使用不同代理

## 最佳实践

1. **保持默认配置**：默认配置已经优化过，适合大多数场景
2. **查看日志**：遇到问题时查看日志了解详情
3. **适度重试**：不要设置过多重试次数，3-5次足够
4. **合理使用**：仅在需要时启用代理，直接访问速度更快

## 贡献

如果你发现更好的免费代理源或有改进建议，欢迎提交PR！
