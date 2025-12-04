#!/usr/bin/env python3
"""
Snapany 视频提取爬虫
使用 Selenium 自动化提取视频/图片链接
"""

import argparse
import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

# 尝试导入 webdriver-manager（可选）
try:
    from webdriver_manager.chrome import ChromeDriverManager
    HAS_WEBDRIVER_MANAGER = True
except ImportError:
    HAS_WEBDRIVER_MANAGER = False


def create_driver(headless: bool = False) -> webdriver.Chrome:
    """创建 Chrome 浏览器驱动"""
    options = Options()
    
    if headless:
        options.add_argument("--headless=new")
    
    # 常用配置（服务器环境必需）
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-software-rasterizer")
    
    # 模拟真实浏览器
    options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36")
    
    # 禁用自动化检测x
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    # 创建驱动（优先使用 webdriver-manager 自动管理版本）
    if HAS_WEBDRIVER_MANAGER:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)
    
    # 执行 CDP 命令隐藏 webdriver 特征
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            })
        """
    })
    
    return driver


def extract_video(url: str, headless: bool = False, timeout: int = 30) -> dict:
    """
    从 snapany.com 提取视频/图片链接
    
    Args:
        url: 要提取的视频链接（如 B站、抖音等）
        headless: 是否无头模式运行
        timeout: 等待超时时间（秒）
    
    Returns:
        提取结果字典
    """
    driver = None
    result = {"success": False, "url": url, "data": None, "error": None}
    
    try:
        driver = create_driver(headless=headless)
        wait = WebDriverWait(driver, timeout)
        
        # 1. 打开网站
        print("🌐 正在打开 snapany.com ...")
        driver.get("https://snapany.com/zh")
        
        # 2. 等待输入框出现并输入链接
        print(f"📝 正在输入链接: {url}")
        input_box = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[name="link"]'))
        )
        input_box.clear()
        input_box.send_keys(url)
        
        # 3. 点击提取按钮
        print("🔘 点击提取按钮...")
        submit_btn = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
        )
        submit_btn.click()
        
        # 4. 等待结果加载
        print("⏳ 等待提取结果...")
        time.sleep(3)  # 给页面一些加载时间
        
        # 5. 尝试获取结果（根据页面结构调整选择器）
        # 等待可能出现的视频/图片元素
        try:
            # 等待结果区域出现（可能是视频或图片）
            result_area = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'video, img[src*="http"], a[href*="download"], .download-btn, [class*="result"]'))
            )
            
            # 获取页面上所有可能的媒体链接
            media_links = []
            
            # 查找视频元素
            videos = driver.find_elements(By.TAG_NAME, "video")
            for video in videos:
                src = video.get_attribute("src")
                if src and src.startswith("http"):
                    media_links.append({"type": "video", "url": src})
                # 检查 source 标签
                sources = video.find_elements(By.TAG_NAME, "source")
                for source in sources:
                    src = source.get_attribute("src")
                    if src and src.startswith("http"):
                        media_links.append({"type": "video", "url": src})
            
            # 查找下载链接
            download_links = driver.find_elements(By.CSS_SELECTOR, 'a[href*="download"], a[download], button[class*="download"]')
            for link in download_links:
                href = link.get_attribute("href")
                if href and href.startswith("http"):
                    text = link.text.strip() or "download"
                    media_links.append({"type": "download", "url": href, "text": text})
            
            # 查找图片
            images = driver.find_elements(By.CSS_SELECTOR, 'img[src*="http"]')
            for img in images:
                src = img.get_attribute("src")
                # 过滤掉小图标和 logo
                if src and "logo" not in src.lower() and "icon" not in src.lower():
                    width = img.get_attribute("width")
                    height = img.get_attribute("height")
                    if width and int(width) > 100:  # 只要大图
                        media_links.append({"type": "image", "url": src})
            
            result["success"] = True
            result["data"] = {
                "media_links": media_links,
                "page_title": driver.title,
                "current_url": driver.current_url
            }
            
            print(f"✅ 提取成功！找到 {len(media_links)} 个媒体链接")
            
        except Exception as e:
            # 如果没找到预期的结果元素，截图保存以便调试
            screenshot_path = "./tmp/snapany_result.png"
            driver.save_screenshot(screenshot_path)
            print(f"⚠️ 未找到预期结果，已保存截图: {screenshot_path}")
            
            # 获取页面源码以便调试
            result["data"] = {
                "page_source_preview": driver.page_source[:2000],
                "screenshot": screenshot_path
            }
            result["error"] = f"未找到媒体元素: {str(e)}"
            
    except Exception as e:
        result["error"] = str(e)
        print(f"❌ 错误: {e}")
        
    finally:
        if driver:
            driver.quit()
    
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Snapany 视频/图片提取工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python snapany_crawler.py -u "https://www.bilibili.com/video/BV1yxUdBXE2K/"
  python snapany_crawler.py -u "https://www.douyin.com/video/xxx" --headless
  python snapany_crawler.py -u "https://www.bilibili.com/video/xxx" --timeout 60
        """
    )
    parser.add_argument("-u", "--url", required=True, help="要提取的视频/图片链接")
    parser.add_argument("--headless", action="store_true", help="无头模式运行（不显示浏览器窗口）")
    parser.add_argument("--timeout", type=int, default=30, help="等待超时时间（秒），默认30秒")
    
    args = parser.parse_args()
    
    result = extract_video(args.url, headless=args.headless, timeout=args.timeout)
    
    print("\n" + "=" * 50)
    print("提取结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

