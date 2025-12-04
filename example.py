#!/usr/bin/env python3
"""使用示例"""

from src.pipeline import AudioAnalysisPipeline
from src.models import ModelFactory

# 示例1：使用默认配置分析音频文件
def example_basic():
    """基础示例：分析本地音频文件"""
    print("=" * 80)
    print("示例1：分析本地音频文件")
    print("=" * 80)

    # 创建管道（使用默认配置）
    pipeline = AudioAnalysisPipeline()

    # 运行分析
    result = pipeline.run("test.mp3")

    # 打印结果
    print("\n转录文本:")
    print(result["transcript"][:500] + "...")

    print("\n分析结果:")
    print(result["analysis"][:500] + "...")


# 示例2：分析在线视频
def example_url():
    """分析在线视频"""
    print("=" * 80)
    print("示例2：分析在线视频")
    print("=" * 80)

    pipeline = AudioAnalysisPipeline()

    # 分析B站视频
    result = pipeline.run(
        "https://www.bilibili.com/video/BV1yxUdBXE2K/",
        content_type="general"  # 指定内容类型，跳过自动检测
    )

    print(f"\n音频路径: {result['audio_path']}")
    print(f"转录路径: {result['transcript_path']}")
    print(f"分析路径: {result['analysis_path']}")


# 示例3：使用不同的LLM厂商
def example_different_llm():
    """使用不同的LLM厂商"""
    print("=" * 80)
    print("示例3：使用Gemini模型分析")
    print("=" * 80)

    # 创建使用Gemini的管道
    pipeline = AudioAnalysisPipeline(
        vendor="gemini",
        model_name="gemini-3-pro-preview"
    )

    result = pipeline.run("test.mp3", content_type="algorithm")

    print("\n分析结果:")
    print(result["analysis"])


# 示例4：只做转录，不做分析
def example_transcribe_only():
    """只做转录"""
    print("=" * 80)
    print("示例4：只做转录")
    print("=" * 80)

    pipeline = AudioAnalysisPipeline()

    # 只转录
    transcript_result = pipeline.transcribe_audio("test.mp3")

    print("\n完整转录文本:")
    print(transcript_result["text"])

    print("\n分段转录:")
    for seg in transcript_result["segments"][:5]:  # 只显示前5段
        print(f"[{seg['start']:>6.1f}s] {seg['text']}")


# 示例5：列出所有支持的模型
def example_list_models():
    """列出所有支持的模型"""
    print("=" * 80)
    print("示例5：列出所有支持的模型")
    print("=" * 80)

    vendors = ModelFactory.list_vendors()
    print("\n支持的厂商:")
    for vendor in vendors:
        print(f"\n{vendor}:")
        models = ModelFactory.list_models(vendor)
        for model in models:
            print(f"  - {model}")


# 示例6：管理缓存
def example_cache_management():
    """管理缓存"""
    print("=" * 80)
    print("示例6：管理缓存")
    print("=" * 80)

    from src.utils import url_cache

    # 获取统计
    stats = url_cache.get_stats()
    print(f"\n缓存统计:")
    print(f"  总数: {stats['total']}")
    print(f"  有效: {stats['valid']}")
    print(f"  无效: {stats['invalid']}")

    # 列出缓存的URL
    urls = url_cache.list_cached_urls()
    print(f"\n已缓存的URL ({len(urls)}个):")
    for url in urls:
        print(f"  - {url}")


if __name__ == "__main__":
    import sys

    # 根据命令行参数选择示例
    examples = {
        "1": example_basic,
        "2": example_url,
        "3": example_different_llm,
        "4": example_transcribe_only,
        "5": example_list_models,
        "6": example_cache_management,
    }

    if len(sys.argv) > 1 and sys.argv[1] in examples:
        examples[sys.argv[1]]()
    else:
        print("使用方法: python example.py [1-6]")
        print("\n可用示例:")
        print("  1 - 分析本地音频文件")
        print("  2 - 分析在线视频")
        print("  3 - 使用Gemini模型分析")
        print("  4 - 只做转录")
        print("  5 - 列出所有支持的模型")
        print("  6 - 管理缓存")
