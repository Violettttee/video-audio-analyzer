"""视频下载工具模块"""

import hashlib
import json
import time
import random
import logging
from typing import Dict, Optional
import requests

from src.config import config
from src.utils.proxy_manager import proxy_manager

logger = logging.getLogger(__name__)


# 随机 User-Agent 列表
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]


def generate_g_footer(url: str, locale: str, timestamp: int) -> str:
    """生成 g-footer 签名"""
    secret_key = config.video.snapany_secret_key
    raw = f"{url}{locale}{timestamp}{secret_key}"
    return hashlib.md5(raw.encode()).hexdigest()


def extract_video_info(
    url: str,
    locale: str = "zh",
    use_proxy: Optional[bool] = None,
) -> Dict:
    """
    从 SnapAny API 提取视频信息

    Args:
        url: 视频URL
        locale: 语言代码
        use_proxy: 是否使用代理（None表示使用配置默认值）

    Returns:
        API返回结果
    """
    # 使用配置默认值
    if use_proxy is None:
        use_proxy = config.proxy.use_proxy

    timestamp = int(time.time() * 1000)
    g_footer = generate_g_footer(url, locale, timestamp)

    headers = {
        "Content-Type": "application/json",
        "Accept-Language": locale,
        "G-Timestamp": str(timestamp),
        "G-Footer": g_footer,
        "Origin": "https://snapany.com",
        "Referer": "https://snapany.com/",
        "User-Agent": random.choice(USER_AGENTS),
    }

    data = {"link": url}

    # 获取代理
    if use_proxy:
        # 优先使用默认代理
        if config.proxy.http_proxy:
            http_proxy = config.proxy.http_proxy
            https_proxy = config.proxy.https_proxy or http_proxy  # 如果没设置则使用 http_proxy
            proxies = {
                "http": http_proxy,
                "https": https_proxy,
            }
            logger.info(f"使用默认代理: http={http_proxy}, https={https_proxy}")
        else:
            # 使用免费代理池
            proxies = proxy_manager.get_proxies_dict()
            if proxies:
                logger.info(f"使用免费代理: {proxies.get('http')}")
            else:
                # 没有获取到代理，禁用系统代理
                proxies = {"http": None, "https": None}
    else:
        # 显式禁用系统代理
        proxies = {"http": None, "https": None}

    try:
        logger.debug(f"调用SnapAny API: {url}")

        response = requests.post(
            config.video.snapany_api_url,
            headers=headers,
            json=data,
            proxies=proxies,
            timeout=config.video.download_timeout,
        )

        # 处理业务错误
        if response.status_code == 400:
            result = response.json()
            error_code = result.get("code", "Unknown")
            error_msg = result.get("message", "请求失败")

            if error_code == "ShowSponsorAds":
                return {
                    "success": False,
                    "error": f"{error_msg}\n提示: API 有频率限制，正在尝试使用代理重试..."
                }

            return {"success": False, "error": f"{error_msg} (code: {error_code})"}

        response.raise_for_status()
        result = response.json()
        return {"success": True, "data": result}

    except requests.exceptions.JSONDecodeError:
        return {"success": False, "error": "服务器返回了无效的 JSON 响应"}

    except requests.exceptions.RequestException as e:
        error_detail = str(e)
        if hasattr(e, 'response') and e.response is not None:
            try:
                err_json = e.response.json()
                error_detail = err_json.get("message", e.response.text)
            except:
                error_detail = e.response.text

        return {"success": False, "error": error_detail}


def extract_video_with_retry(url: str, locale: str = "zh") -> Dict:
    """
    提取视频信息，失败时使用代理重试

    Args:
        url: 视频URL
        locale: 语言代码

    Returns:
        API返回结果
    """
    # 首先尝试不使用代理
    logger.info("尝试直接访问API...")
    result = extract_video_info(url, locale, use_proxy=False)

    if result["success"]:
        return result

    # 如果失败且启用了代理，使用代理重试
    if config.proxy.use_proxy and proxy_manager.is_enabled:
        logger.warning(f"直接访问失败: {result['error']}")
        logger.info("尝试使用代理重试...")

        max_retries = config.proxy.proxy_max_retries

        for attempt in range(max_retries):
            logger.info(f"代理重试 {attempt + 1}/{max_retries}...")

            # 获取新代理
            result = extract_video_info(url, locale, use_proxy=True)

            if result["success"]:
                return result

            logger.warning(f"代理请求失败: {result['error']}")

            # 如果还有重试机会，清除当前代理，下次获取新的
            if attempt < max_retries - 1:
                proxy_manager.clear_proxy()
                time.sleep(1)  # 稍微等待

        logger.error("所有代理重试均失败")

    return result


def download_media(
    url: str,
    output_file: str,
    referer: Optional[str] = None,
) -> bool:
    """
    下载媒体文件

    Args:
        url: 媒体文件URL
        output_file: 输出文件路径
        referer: Referer头（可选）

    Returns:
        是否下载成功
    """
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
    }

    if referer:
        headers["Referer"] = referer

    try:
        logger.info(f"开始下载: {output_file}")

        response = requests.get(
            url,
            headers=headers,
            stream=True,
            timeout=config.video.download_timeout,
        )
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0

        with open(output_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)

                    if total_size:
                        percent = (downloaded / total_size) * 100
                        mb_downloaded = downloaded / (1024 * 1024)
                        mb_total = total_size / (1024 * 1024)

                        if downloaded % (1024 * 1024 * 5) == 0:  # 每5MB打印一次
                            logger.debug(
                                f"下载进度: {percent:.1f}% "
                                f"({mb_downloaded:.1f}/{mb_total:.1f} MB)"
                            )

        import os
        file_size_mb = os.path.getsize(output_file) / (1024 * 1024)
        logger.info(f"下载完成: {output_file} ({file_size_mb:.1f} MB)")
        return True

    except requests.exceptions.RequestException as e:
        logger.error(f"下载失败: {e}")
        return False
