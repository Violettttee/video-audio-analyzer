#!/usr/bin/env python3
"""音频/视频分析工具 - 命令行接口"""

import argparse
import logging
import sys
from pathlib import Path

from src.pipeline import AudioAnalysisPipeline
from src.models import ModelFactory
from src.utils import url_cache
from src.config import config


def setup_logging(verbose: bool = False):
    """配置日志"""
    level = logging.DEBUG if verbose else logging.INFO

    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    # 文件处理器
    log_file = config.path.LOG_DIR / "audio_analysis.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # 根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)


def cmd_analyze(args):
    """分析命令"""
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    try:
        # 处理代理设置
        if hasattr(args, 'no_proxy') and args.no_proxy:
            from src.config import config
            config.proxy.use_proxy = False
            logger.info("代理功能已禁用")

        # 创建管道
        pipeline = AudioAnalysisPipeline(
            vendor=args.vendor,
            model_name=args.model,
        )

        # 运行分析
        result = pipeline.run(
            input_source=args.input,
            content_type=args.content_type,
            save_results=not args.no_save,
        )

        # 输出结果
        print("\n" + "=" * 80)
        print("转录结果:")
        print("=" * 80)
        print(result["transcript"])

        print("\n" + "=" * 80)
        print("分析结果:")
        print("=" * 80)
        print(result["analysis"])

        if result.get("transcript_path"):
            print(f"\n转录文本已保存: {result['transcript_path']}")
        if result.get("analysis_path"):
            print(f"分析结果已保存: {result['analysis_path']}")

        logger.info("分析完成")

    except Exception as e:
        logger.error(f"分析失败: {e}", exc_info=args.verbose)
        sys.exit(1)


def cmd_list_vendors(args):
    """列出所有支持的厂商"""
    vendors = ModelFactory.list_vendors()
    print("支持的厂商:")
    for vendor in vendors:
        print(f"  - {vendor}")


def cmd_list_models(args):
    """列出指定厂商的所有模型"""
    try:
        models = ModelFactory.list_models(args.vendor)
        print(f"{args.vendor} 支持的模型:")
        for model in models:
            print(f"  - {model}")
    except ValueError as e:
        print(f"错误: {e}")
        sys.exit(1)


def cmd_cache_list(args):
    """列出缓存"""
    urls = url_cache.list_cached_urls()
    if not urls:
        print("缓存为空")
        return

    print(f"已缓存的URL ({len(urls)}个):")
    for i, url in enumerate(urls, 1):
        cache_entry = url_cache.get(url)
        print(f"\n{i}. {url}")
        print(f"   视频路径: {cache_entry['video_path']}")
        if cache_entry.get('audio_path'):
            print(f"   音频路径: {cache_entry['audio_path']}")
        print(f"   缓存时间: {cache_entry['cached_at']}")


def cmd_cache_stats(args):
    """显示缓存统计"""
    stats = url_cache.get_stats()
    print("缓存统计:")
    print(f"  总数: {stats['total']}")
    print(f"  有效: {stats['valid']}")
    print(f"  无效: {stats['invalid']}")


def cmd_cache_clean(args):
    """清理缓存"""
    if args.all:
        url_cache.clear()
        print("已清空所有缓存")
    else:
        url_cache.cleanup_invalid()
        print("已清理无效缓存")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="音频/视频分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 分析音频文件
  python cli.py analyze audio.mp3

  # 分析视频文件
  python cli.py analyze video.mp4

  # 分析在线视频
  python cli.py analyze https://www.bilibili.com/video/BV1234567890

  # 指定厂商和模型
  python cli.py analyze audio.mp3 --vendor gemini --model gemini-3-pro-preview

  # 指定内容类型
  python cli.py analyze audio.mp3 --content-type algorithm

  # 禁用代理
  python cli.py analyze audio.mp3 --no-proxy

  # 列出支持的厂商
  python cli.py list-vendors

  # 列出指定厂商的模型
  python cli.py list-models volcengine

  # 查看缓存
  python cli.py cache-list
  python cli.py cache-stats
  python cli.py cache-clean
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # analyze命令
    analyze_parser = subparsers.add_parser('analyze', help='分析音频/视频')
    analyze_parser.add_argument('input', help='输入源（音频/视频文件或URL）')
    analyze_parser.add_argument(
        '--vendor',
        choices=['volcengine', 'gemini'],
        help=f'LLM厂商 (默认: {config.model.default_vendor})'
    )
    analyze_parser.add_argument('--model', help='模型名称')
    analyze_parser.add_argument(
        '--content-type',
        choices=['algorithm', 'finance', 'general'],
        help='内容类型（默认自动检测）'
    )
    analyze_parser.add_argument('--no-save', action='store_true', help='不保存结果')
    analyze_parser.add_argument('--no-proxy', action='store_true', help='禁用代理（默认启用）')
    analyze_parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')
    analyze_parser.set_defaults(func=cmd_analyze)

    # list-vendors命令
    list_vendors_parser = subparsers.add_parser('list-vendors', help='列出所有支持的厂商')
    list_vendors_parser.set_defaults(func=cmd_list_vendors)

    # list-models命令
    list_models_parser = subparsers.add_parser('list-models', help='列出指定厂商的所有模型')
    list_models_parser.add_argument('vendor', help='厂商名称')
    list_models_parser.set_defaults(func=cmd_list_models)

    # cache-list命令
    cache_list_parser = subparsers.add_parser('cache-list', help='列出缓存的URL')
    cache_list_parser.set_defaults(func=cmd_cache_list)

    # cache-stats命令
    cache_stats_parser = subparsers.add_parser('cache-stats', help='显示缓存统计')
    cache_stats_parser.set_defaults(func=cmd_cache_stats)

    # cache-clean命令
    cache_clean_parser = subparsers.add_parser('cache-clean', help='清理缓存')
    cache_clean_parser.add_argument('--all', action='store_true', help='清空所有缓存')
    cache_clean_parser.set_defaults(func=cmd_cache_clean)

    # 解析参数
    args = parser.parse_args()

    # 如果没有指定命令，显示帮助
    if not args.command:
        parser.print_help()
        sys.exit(0)

    # 执行命令
    args.func(args)


if __name__ == "__main__":
    main()
