#!/usr/bin/env python3
"""
SnapAny API 直接调用脚本
无需 Selenium，直接调用 API 提取视频/图片
"""

import argparse
import hashlib
import json
import time
import random
import os
import requests


# API 配置
API_URL = "https://api.snapany.com/v1/extract"
SECRET_KEY = "6HTugjCXxR"

# 尝试导入免费代理库
try:
    from fp.fp import FreeProxy
    HAS_FREE_PROXY = True
except ImportError:
    HAS_FREE_PROXY = False


def get_free_proxy() -> str | None:
    """获取一个免费代理"""
    if not HAS_FREE_PROXY:
        print("⚠️ 未安装 free-proxy 库，请运行: pip install free-proxy")
        return None
    
    try:
        print("🔄 正在获取免费代理...")
        proxy = FreeProxy(country_id=['US', 'CA', 'DE', 'FR', 'GB'], timeout=1, rand=True).get()
        print(f"✅ 获取到代理: {proxy}")
        return proxy
    except Exception as e:
        print(f"⚠️ 获取代理失败: {e}")
        return None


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
    raw = f"{url}{locale}{timestamp}{SECRET_KEY}"
    return hashlib.md5(raw.encode()).hexdigest()


def extract_video(url: str, locale: str = "zh", debug: bool = False, use_proxy: bool = False) -> dict:
    """
    从 SnapAny API 提取视频/图片链接
    
    Args:
        url: 要提取的视频链接（如 B站、抖音、YouTube 等）
        locale: 语言代码，默认 zh（中文）
        debug: 是否打印调试信息
        use_proxy: 是否使用免费代理
    
    Returns:
        API 返回的结果
    """
    timestamp = int(time.time() * 1000)  # 毫秒时间戳
    g_footer = generate_g_footer(url, locale, timestamp)
    
    headers = {
        "Content-Type": "application/json",
        "Accept-Language": locale,
        "G-Timestamp": str(timestamp),
        "G-Footer": g_footer,
        "Origin": "https://snapany.com",
        "Referer": "https://snapany.com/",
        "User-Agent": random.choice(USER_AGENTS)  # 随机 User-Agent
    }
    
    data = {"link": url}
    
    # 设置代理
    proxies = None
    if use_proxy:
        proxy_url = get_free_proxy()
        if proxy_url:
            proxies = {"http": proxy_url, "https": proxy_url}
    
    if debug:
        print(f"🔧 Debug - 签名原文: {url}{locale}{timestamp}{SECRET_KEY}")
        print(f"🔧 Debug - G-Footer: {g_footer}")
        print(f"🔧 Debug - G-Timestamp: {timestamp}")
        print(f"🔧 Debug - Headers: {json.dumps(headers, indent=2)}")
        print(f"🔧 Debug - Body: {json.dumps(data)}")
        print(f"🔧 Debug - Proxy: {proxies}")
    
    try:
        response = requests.post(API_URL, headers=headers, json=data, proxies=proxies, timeout=30)
        if debug:
            print(f"🔧 Debug - Status: {response.status_code}")
            print(f"🔧 Debug - Response: {response.text[:500]}")
        
        result = response.json()
        
        # 处理 API 返回的业务错误（如频率限制）
        if response.status_code == 400:
            error_code = result.get("code", "Unknown")
            error_msg = result.get("message", "请求失败")
            
            if error_code == "ShowSponsorAds":
                return {
                    "success": False, 
                    "error": f"⏳ {error_msg}\n💡 提示: API 有频率限制，请等待几分钟后再试，或更换网络/IP"
                }
            return {"success": False, "error": f"{error_msg} (code: {error_code})"}
        
        response.raise_for_status()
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


def download_media(url: str, output_file: str = None, referer: str = None) -> bool:
    """
    下载媒体文件
    
    Args:
        url: 媒体文件的直链
        output_file: 输出文件名，默认自动生成
        referer: Referer 头，某些源需要
    
    Returns:
        是否下载成功
    """
    if not output_file:
        # 从 URL 或时间戳生成文件名
        output_file = f"video_{int(time.time())}.mp4"
    
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
    }
    
    # 某些源可能需要 Referer
    if referer:
        headers["Referer"] = referer
    
    try:
        print(f"⬇️  开始下载: {output_file}")
        response = requests.get(url, headers=headers, stream=True, timeout=60)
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
                        print(f"\r⬇️  下载进度: {percent:.1f}% ({mb_downloaded:.1f}/{mb_total:.1f} MB)", end="", flush=True)
        
        print(f"\n✅ 下载完成: {output_file} ({os.path.getsize(output_file) / (1024*1024):.1f} MB)")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"\n❌ 下载失败: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="SnapAny 视频/图片提取工具（API 直接调用）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python snapany_api.py -u "https://www.bilibili.com/video/BV1yxUdBXE2K/"
  python snapany_api.py -u "https://www.youtube.com/watch?v=xxx" -l en
  python snapany_api.py -u "https://www.tiktok.com/@xxx/video/xxx"
        """
    )
    parser.add_argument("-u", "--url", required=True, help="要提取的视频/图片链接")
    parser.add_argument("-l", "--locale", default="zh", 
                        choices=["en", "zh", "zh-Hant", "es", "pt", "ru", "ja", "ko", "fr", "de", "it"],
                        help="语言代码，默认 zh（中文）")
    parser.add_argument("--no-proxy", action="store_true", help="禁用系统代理")
    parser.add_argument("--use-proxy", action="store_true", help="使用免费代理（绕过频率限制）")
    parser.add_argument("--debug", action="store_true", help="显示调试信息")
    parser.add_argument("-d", "--download", action="store_true", help="自动下载第一个视频")
    parser.add_argument("-o", "--output", help="下载文件名（配合 -d 使用）")
    
    args = parser.parse_args()
    
    # 禁用代理
    if args.no_proxy:
        import os
        os.environ.pop("http_proxy", None)
        os.environ.pop("https_proxy", None)
        os.environ.pop("HTTP_PROXY", None)
        os.environ.pop("HTTPS_PROXY", None)
    
    print(f"🔗 正在提取: {args.url}")
    print(f"🌍 语言: {args.locale}")
    print("-" * 50)
    
    result = extract_video(args.url, args.locale, debug=args.debug, use_proxy=args.use_proxy)
    
    if result["success"]:
        data = result["data"]
        print("✅ 提取成功！\n")
        
        # 显示文本描述
        if "text" in data:
            print(f"📝 描述: {data['text'][:100]}..." if len(data.get('text', '')) > 100 else f"📝 描述: {data.get('text', 'N/A')}")
        
        # 显示媒体链接
        if "medias" in data:
            print(f"\n📦 找到 {len(data['medias'])} 个媒体文件:\n")
            for i, media in enumerate(data["medias"], 1):
                media_type = media.get("media_type", "unknown")
                resource_url = media.get("resource_url", "N/A")
                
                if media_type == "video":
                    print(f"  🎬 [{i}] 视频: {resource_url[:80]}...")
                elif media_type == "audio":
                    print(f"  🎵 [{i}] 音频: {resource_url[:80]}...")
                elif media_type == "image":
                    print(f"  🖼️  [{i}] 图片: {resource_url[:80]}...")
                
                # 显示更多质量选项
                if "formats" in media and media["formats"]:
                    print(f"      └── 可用格式: {len(media['formats'])} 种")
        
        print("\n" + "=" * 50)
        print("完整 JSON 响应:")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        
        # 如果指定了下载
        if args.download and "medias" in data:
            # 找到第一个视频
            video_url = None
            for media in data["medias"]:
                if media.get("media_type") == "video":
                    video_url = media.get("resource_url")
                    break
            
            if video_url:
                print("\n" + "-" * 50)
                download_media(video_url, args.output)
            else:
                print("\n⚠️ 未找到可下载的视频")
    else:
        print(f"❌ 提取失败: {result['error']}")


if __name__ == "__main__":
    main()

# python snapany_api.py -u "https://www.bilibili.com/video/BV1yxUdBXE2K/" -d -o "我的视频.mp4" --use-proxy