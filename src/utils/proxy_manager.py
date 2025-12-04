"""代理管理模块"""

import logging
from typing import Optional, Dict

from src.config import config

logger = logging.getLogger(__name__)


class ProxyManager:
    """代理管理器"""

    def __init__(self):
        """初始化代理管理器"""
        self._has_free_proxy = self._check_free_proxy_available()
        self._current_proxy: Optional[str] = None

    def _check_free_proxy_available(self) -> bool:
        """检查是否安装了free-proxy库"""
        try:
            from fp.fp import FreeProxy
            return True
        except ImportError:
            logger.warning(
                "未安装 free-proxy 库，代理功能将被禁用。"
                "安装方法: pip install free-proxy"
            )
            return False

    def get_proxy(self, force_new: bool = False) -> Optional[str]:
        """
        获取代理地址

        Args:
            force_new: 是否强制获取新代理

        Returns:
            代理URL，如果获取失败返回None
        """
        if not config.proxy.use_proxy:
            logger.debug("代理功能已禁用")
            return None

        if not self._has_free_proxy:
            logger.debug("free-proxy库未安装，无法使用代理")
            return None

        # 如果有缓存的代理且不强制获取新的，直接返回
        if self._current_proxy and not force_new:
            logger.debug(f"使用缓存的代理: {self._current_proxy}")
            return self._current_proxy

        # 获取新代理
        try:
            from fp.fp import FreeProxy

            logger.info("正在获取免费代理...")

            proxy = FreeProxy(
                country_id=list(config.proxy.proxy_countries),
                timeout=config.proxy.proxy_timeout,
                rand=config.proxy.proxy_random,
            ).get()

            self._current_proxy = proxy
            logger.info(f"获取到代理: {proxy}")
            return proxy

        except Exception as e:
            logger.warning(f"获取代理失败: {e}")
            self._current_proxy = None
            return None

    def get_proxies_dict(self, force_new: bool = False) -> Optional[Dict[str, str]]:
        """
        获取requests库使用的代理字典

        Args:
            force_new: 是否强制获取新代理

        Returns:
            代理字典，格式: {"http": "...", "https": "..."}
        """
        proxy_url = self.get_proxy(force_new=force_new)

        if proxy_url:
            return {
                "http": proxy_url,
                "https": proxy_url,
            }

        return None

    def clear_proxy(self):
        """清除缓存的代理"""
        self._current_proxy = None
        logger.debug("已清除缓存的代理")

    def retry_with_new_proxy(self, func, *args, **kwargs):
        """
        使用新代理重试函数调用

        Args:
            func: 要调用的函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            函数返回值
        """
        max_retries = config.proxy.proxy_max_retries

        for attempt in range(max_retries):
            try:
                # 获取新代理
                proxies = self.get_proxies_dict(force_new=True)

                # 将代理传入kwargs
                kwargs['proxies'] = proxies

                # 调用函数
                logger.info(f"尝试 {attempt + 1}/{max_retries}...")
                result = func(*args, **kwargs)

                return result

            except Exception as e:
                logger.warning(f"调用失败 ({attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    logger.info("尝试使用新代理重试...")
                    self.clear_proxy()
                else:
                    logger.error("已达到最大重试次数")
                    raise

    @property
    def is_enabled(self) -> bool:
        """代理功能是否启用"""
        return config.proxy.use_proxy and self._has_free_proxy


# 全局代理管理器实例
proxy_manager = ProxyManager()
