"""URL缓存管理模块"""

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from src.config import config

logger = logging.getLogger(__name__)


class URLCache:
    """URL下载缓存管理类"""

    def __init__(self, cache_file: Optional[Path] = None):
        """
        初始化缓存管理器

        Args:
            cache_file: 缓存文件路径，默认使用配置中的路径
        """
        self.cache_file = cache_file or config.path.CACHE_DIR / "url_cache.json"
        self.cache: Dict[str, Dict] = self._load_cache()

    def _load_cache(self) -> Dict:
        """从文件加载缓存"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                logger.warning(f"缓存文件损坏，创建新缓存: {self.cache_file}")
                return {}
        return {}

    def _save_cache(self):
        """保存缓存到文件"""
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.cache_file, "w", encoding="utf-8") as f:
            json.dump(self.cache, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _url_hash(url: str) -> str:
        """生成URL的hash值作为缓存key"""
        return hashlib.md5(url.encode()).hexdigest()

    def is_cached(self, url: str) -> bool:
        """
        检查URL是否已缓存

        Args:
            url: 视频URL

        Returns:
            是否已缓存
        """
        url_hash = self._url_hash(url)
        if url_hash in self.cache:
            # 检查缓存的文件是否仍然存在
            cache_entry = self.cache[url_hash]
            video_path = Path(cache_entry.get("video_path", ""))
            if video_path.exists():
                return True
            else:
                # 文件不存在，清除缓存
                logger.warning(f"缓存的文件不存在，清除缓存: {video_path}")
                self.remove(url)
        return False

    def get(self, url: str) -> Optional[Dict]:
        """
        获取URL的缓存信息

        Args:
            url: 视频URL

        Returns:
            缓存信息字典，如果不存在返回None
        """
        url_hash = self._url_hash(url)
        if self.is_cached(url):
            return self.cache[url_hash]
        return None

    def add(
        self,
        url: str,
        video_path: str,
        audio_path: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ):
        """
        添加URL到缓存

        Args:
            url: 视频URL
            video_path: 下载的视频文件路径
            audio_path: 转换的音频文件路径（可选）
            metadata: 额外的元数据（可选）
        """
        url_hash = self._url_hash(url)
        cache_entry = {
            "url": url,
            "video_path": str(video_path),
            "audio_path": str(audio_path) if audio_path else None,
            "cached_at": datetime.now().isoformat(),
            "metadata": metadata or {},
        }
        self.cache[url_hash] = cache_entry
        self._save_cache()
        logger.info(f"已添加URL到缓存: {url}")

    def update_audio_path(self, url: str, audio_path: str):
        """
        更新URL缓存中的音频路径

        Args:
            url: 视频URL
            audio_path: 音频文件路径
        """
        url_hash = self._url_hash(url)
        if url_hash in self.cache:
            self.cache[url_hash]["audio_path"] = str(audio_path)
            self.cache[url_hash]["updated_at"] = datetime.now().isoformat()
            self._save_cache()
            logger.info(f"已更新音频路径: {audio_path}")

    def remove(self, url: str):
        """
        从缓存中移除URL

        Args:
            url: 视频URL
        """
        url_hash = self._url_hash(url)
        if url_hash in self.cache:
            del self.cache[url_hash]
            self._save_cache()
            logger.info(f"已从缓存中移除URL: {url}")

    def clear(self):
        """清空所有缓存"""
        self.cache = {}
        self._save_cache()
        logger.info("已清空所有缓存")

    def list_cached_urls(self) -> list:
        """
        列出所有已缓存的URL

        Returns:
            URL列表
        """
        return [entry["url"] for entry in self.cache.values()]

    def get_stats(self) -> Dict:
        """
        获取缓存统计信息

        Returns:
            统计信息字典
        """
        total_count = len(self.cache)
        valid_count = sum(
            1 for entry in self.cache.values()
            if Path(entry["video_path"]).exists()
        )
        invalid_count = total_count - valid_count

        return {
            "total": total_count,
            "valid": valid_count,
            "invalid": invalid_count,
        }

    def cleanup_invalid(self):
        """清理无效的缓存（文件不存在）"""
        invalid_keys = []
        for url_hash, entry in self.cache.items():
            video_path = Path(entry["video_path"])
            if not video_path.exists():
                invalid_keys.append(url_hash)

        for key in invalid_keys:
            url = self.cache[key]["url"]
            del self.cache[key]
            logger.info(f"清理无效缓存: {url}")

        if invalid_keys:
            self._save_cache()
            logger.info(f"已清理 {len(invalid_keys)} 个无效缓存")


# 全局缓存实例
url_cache = URLCache()
