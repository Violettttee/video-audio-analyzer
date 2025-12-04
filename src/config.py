"""配置管理模块"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class PathConfig:
    """路径配置"""
    # 项目根目录
    ROOT_DIR: Path = Path(__file__).parent.parent

    # 数据目录
    DATA_DIR: Path = ROOT_DIR / "data"
    CACHE_DIR: Path = DATA_DIR / "cache"
    VIDEO_DIR: Path = DATA_DIR / "videos"
    AUDIO_DIR: Path = DATA_DIR / "audios"
    TRANSCRIPT_DIR: Path = DATA_DIR / "transcripts"

    # 模型目录
    MODEL_DIR: Path = ROOT_DIR / "model"
    WHISPER_MODEL_PATH: Path = MODEL_DIR / "large-v3.pt"

    # 日志目录
    LOG_DIR: Path = ROOT_DIR / "logs"

    def __post_init__(self):
        """创建所有必需的目录"""
        for path in [
            self.DATA_DIR,
            self.CACHE_DIR,
            self.VIDEO_DIR,
            self.AUDIO_DIR,
            self.TRANSCRIPT_DIR,
            self.LOG_DIR,
        ]:
            path.mkdir(parents=True, exist_ok=True)


@dataclass
class ModelConfig:
    """模型配置"""
    # Whisper配置
    whisper_language: str = "zh"
    whisper_initial_prompt: str = "以下是普通话的句子。"
    whisper_verbose: bool = False
    # Whisper模型大小：tiny, base, small, medium, large, turbo
    # 如果本地有 large-v3.pt 则默认使用，否则使用 turbo
    whisper_model_size: str = "turbo"

    # LLM配置
    default_vendor: str = "volcengine"  # 仅支持 volcengine
    default_model: str = "doubao-seed-1-6-thinking-250715"
    temperature: float = 1.0
    max_tokens: int = 4096

    # Volcengine配置
    ark_api_key: Optional[str] = None
    ark_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"

    def __post_init__(self):
        """从环境变量加载配置"""
        self.ark_api_key = os.environ.get("ARK_API_KEY")
        if not self.ark_api_key:
            raise ValueError(
                "缺少 ARK_API_KEY 环境变量。"
                "请设置: export ARK_API_KEY=your_api_key"
            )


@dataclass
class VideoConfig:
    """视频下载配置"""
    # SnapAny API配置
    snapany_api_url: str = "https://api.snapany.com/v1/extract"
    snapany_secret_key: str = "6HTugjCXxR"

    # 下载配置
    download_timeout: int = 60
    max_retries: int = 3

    # 音频转换配置
    audio_bitrate: str = "192k"
    audio_format: str = "mp3"


@dataclass
class ProxyConfig:
    """代理配置"""
    # 是否启用代理
    use_proxy: bool = True

    # 默认代理地址（设置后会优先使用，不设置则使用免费代理）
    # 如果 https_proxy 为 None，则 HTTPS 请求也使用 http_proxy
    http_proxy: Optional[str] = "http://pac-internal.xaminim.com:3129"
    https_proxy: Optional[str] = None  # None 表示与 http_proxy 相同

    # 代理超时时间
    proxy_timeout: float = 1.0

    # 代理国家（用于FreeProxy）
    proxy_countries: tuple = ('US', 'CA', 'DE', 'FR', 'GB')

    # 是否随机选择代理
    proxy_random: bool = True

    # 代理重试次数
    proxy_max_retries: int = 3


@dataclass
class ContentConfig:
    """内容分析配置"""
    # 支持的音频格式
    audio_formats: tuple = (".mp3", ".wav", ".m4a", ".flac", ".aac")

    # 支持的视频格式
    video_formats: tuple = (".mp4", ".mkv", ".avi", ".mov", ".flv", ".webm")

    # 内容类型
    content_types: tuple = ("algorithm", "finance", "general")


class Config:
    """全局配置类"""

    def __init__(self):
        self.path = PathConfig()
        self.model = ModelConfig()
        self.video = VideoConfig()
        self.content = ContentConfig()
        self.proxy = ProxyConfig()

    @classmethod
    def load(cls) -> "Config":
        """加载配置"""
        return cls()


# 全局配置实例
config = Config.load()
