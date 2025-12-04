"""音频处理工具函数"""

import os
import re
import subprocess
from pathlib import Path
from typing import Optional, Callable


def get_media_duration(file_path: str) -> float:
    """获取媒体文件时长（秒）"""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def video_to_mp3(
    video_path: str,
    output_path: Optional[str] = None,
    bitrate: str = "192k",
    overwrite: bool = False,
) -> str:
    """
    将视频文件转换为 MP3 音频文件。

    Args:
        video_path: 输入视频文件的路径（支持 mp4, mkv, avi, mov 等格式）
        output_path: 输出 MP3 文件的路径。如果不指定，则在视频同目录下生成同名 .mp3 文件
        bitrate: 音频比特率，默认 "192k"（可选 "128k", "256k", "320k" 等）
        overwrite: 是否覆盖已存在的输出文件，默认 False

    Returns:
        str: 生成的 MP3 文件路径

    Raises:
        FileNotFoundError: 输入视频文件不存在
        FileExistsError: 输出文件已存在且 overwrite=False
        RuntimeError: FFmpeg 转换失败

    Example:
        >>> video_to_mp3("video.mp4")
        'video.mp3'
        >>> video_to_mp3("video.mp4", output_path="audio/output.mp3", bitrate="320k")
        'audio/output.mp3'
    """
    # 验证输入文件
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"视频文件不存在: {video_path}")

    # 确定输出路径
    if output_path is None:
        output_path = video_path.with_suffix(".mp3")
    else:
        output_path = Path(output_path)
        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # 检查输出文件是否已存在
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"输出文件已存在: {output_path}，设置 overwrite=True 可覆盖")

    # 构建 ffmpeg 命令
    cmd = [
        "ffmpeg",
        "-i", str(video_path),      # 输入文件
        "-vn",                       # 不处理视频流
        "-acodec", "libmp3lame",     # 使用 MP3 编码器
        "-b:a", bitrate,             # 设置比特率
        "-y" if overwrite else "-n", # 覆盖或不覆盖
        str(output_path),            # 输出文件
    ]

    # 执行转换
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"FFmpeg 转换失败: {e.stderr}")
    except FileNotFoundError:
        raise RuntimeError("未找到 FFmpeg，请先安装: sudo apt install ffmpeg")

    return str(output_path)


def video_to_mp3_with_progress(
    video_path: str,
    output_path: Optional[str] = None,
    bitrate: str = "192k",
    overwrite: bool = False,
    progress_callback: Optional[Callable[[float], None]] = None,
) -> str:
    """
    将视频文件转换为 MP3 音频文件（带进度显示）。

    Args:
        video_path: 输入视频文件的路径
        output_path: 输出 MP3 文件的路径
        bitrate: 音频比特率，默认 "192k"
        overwrite: 是否覆盖已存在的输出文件
        progress_callback: 进度回调函数，接收 0-100 的进度值

    Returns:
        str: 生成的 MP3 文件路径

    Example:
        >>> def show_progress(percent):
        ...     print(f"\\r转换进度: {percent:.1f}%", end="", flush=True)
        >>> video_to_mp3_with_progress("video.mp4", progress_callback=show_progress)
    """
    # 验证输入文件
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"视频文件不存在: {video_path}")

    # 确定输出路径
    if output_path is None:
        output_path = video_path.with_suffix(".mp3")
    else:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # 检查输出文件是否已存在
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"输出文件已存在: {output_path}")

    # 获取视频总时长
    try:
        total_duration = get_media_duration(str(video_path))
    except Exception:
        total_duration = None

    # 构建 ffmpeg 命令（添加进度输出）
    cmd = [
        "ffmpeg",
        "-i", str(video_path),
        "-vn",
        "-acodec", "libmp3lame",
        "-b:a", bitrate,
        "-y" if overwrite else "-n",
        "-progress", "pipe:1",  # 输出进度到 stdout
        "-nostats",             # 禁用默认统计
        str(output_path),
    ]

    # 执行转换并解析进度
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        # 实时读取进度
        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break

            if line.startswith("out_time_ms="):
                try:
                    current_time = int(line.split("=")[1]) / 1_000_000  # 转为秒
                    if total_duration and progress_callback:
                        progress = min(100, (current_time / total_duration) * 100)
                        progress_callback(progress)
                except ValueError:
                    pass

        if process.returncode != 0:
            stderr = process.stderr.read()
            raise RuntimeError(f"FFmpeg 转换失败: {stderr}")

        # 确保显示 100%
        if progress_callback:
            progress_callback(100.0)

    except FileNotFoundError:
        raise RuntimeError("未找到 FFmpeg，请先安装: sudo apt install ffmpeg")

    return str(output_path)


if __name__ == "__main__":
    # 使用示例
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python utils.py <视频文件路径> [输出路径]")
        sys.exit(1)
    
    video = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else None
    
    # 进度显示回调
    def show_progress(percent: float):
        bar_length = 40
        filled = int(bar_length * percent / 100)
        bar = "█" * filled + "░" * (bar_length - filled)
        print(f"\r转换中: [{bar}] {percent:.1f}%", end="", flush=True)
    
    try:
        print(f"开始转换: {video}")
        result_path = video_to_mp3_with_progress(
            video, output, overwrite=True, progress_callback=show_progress
        )
        print(f"\n✅ 转换成功: {result_path}")
    except Exception as e:
        print(f"\n❌ 转换失败: {e}")
        sys.exit(1)

