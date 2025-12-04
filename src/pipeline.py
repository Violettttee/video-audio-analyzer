"""音频/视频分析主流程管道"""

import logging
import time
from pathlib import Path
from typing import Optional, Dict, Tuple
import whisper

from .config import config
from .prompts import PromptTemplates, get_analysis_prompt
from .models import ModelFactory
from .utils import url_cache, extract_video_with_retry, download_media

logger = logging.getLogger(__name__)

# Whisper 可用模型大小列表
WHISPER_AVAILABLE_SIZES = ["tiny", "base", "small", "medium", "large", "turbo"]


class AudioAnalysisPipeline:
    """音频/视频分析流程管道"""

    def __init__(
        self,
        vendor: Optional[str] = None,
        model_name: Optional[str] = None,
        whisper_model_path: Optional[str] = None,
        whisper_model_size: Optional[str] = None,
    ):
        """
        初始化管道

        Args:
            vendor: LLM厂商
            model_name: LLM模型名称
            whisper_model_path: Whisper模型路径（如果指定则直接使用）
            whisper_model_size: Whisper模型大小 (tiny, base, small, medium, large, turbo)
        """
        # 初始化LLM
        self.llm = ModelFactory.create_model(vendor=vendor, model_name=model_name)
        logger.info(f"已加载LLM: {self.llm}")

        # 初始化Whisper
        self.whisper_model = self._load_whisper_model(whisper_model_path, whisper_model_size)
        logger.info("Whisper模型加载完成")

    def _load_whisper_model(
        self,
        whisper_model_path: Optional[str] = None,
        whisper_model_size: Optional[str] = None,
    ):
        """
        加载 Whisper 模型

        优先级:
        1. 如果指定了 whisper_model_path，直接使用该路径
        2. 如果本地存在 large-v3.pt，使用它
        3. 否则使用 whisper_model_size 或配置中的默认大小下载模型

        Args:
            whisper_model_path: 自定义模型路径
            whisper_model_size: 模型大小

        Returns:
            加载的 Whisper 模型
        """
        # 1. 如果指定了具体路径，直接使用
        if whisper_model_path:
            if not Path(whisper_model_path).exists():
                raise FileNotFoundError(f"指定的 Whisper 模型文件不存在: {whisper_model_path}")
            logger.info(f"正在加载指定的 Whisper 模型: {whisper_model_path}")
            return whisper.load_model(whisper_model_path, download_root=str(config.path.MODEL_DIR))

        # 2. 检查本地是否存在 large-v3.pt
        local_large_model = config.path.WHISPER_MODEL_PATH
        if local_large_model.exists():
            logger.info(f"检测到本地 large-v3 模型，正在加载: {local_large_model}")
            return whisper.load_model(str(local_large_model), download_root=str(config.path.MODEL_DIR))

        # 3. 使用指定的 size 或配置中的默认 size
        model_size = whisper_model_size or config.model.whisper_model_size
        if model_size not in WHISPER_AVAILABLE_SIZES:
            raise ValueError(
                f"不支持的 Whisper 模型大小: {model_size}，"
                f"可用大小: {WHISPER_AVAILABLE_SIZES}"
            )

        logger.info(
            f"本地未找到 large-v3.pt 模型，将下载并使用 '{model_size}' 模型。\n"
            f"可用模型大小: {WHISPER_AVAILABLE_SIZES}\n"
            f"提示: 可通过 whisper_model_size 参数指定其他大小，"
            f"或下载 large-v3.pt 到 {config.path.MODEL_DIR} 目录"
        )
        return whisper.load_model(model_size, download_root=str(config.path.MODEL_DIR))

    def is_audio_file(self, file_path: str) -> bool:
        """
        判断是否为音频文件

        Args:
            file_path: 文件路径

        Returns:
            是否为音频文件
        """
        path = Path(file_path)
        return path.suffix.lower() in config.content.audio_formats

    def is_video_file(self, file_path: str) -> bool:
        """
        判断是否为视频文件

        Args:
            file_path: 文件路径

        Returns:
            是否为视频文件
        """
        path = Path(file_path)
        return path.suffix.lower() in config.content.video_formats

    def is_url(self, input_str: str) -> bool:
        """
        判断是否为URL

        Args:
            input_str: 输入字符串

        Returns:
            是否为URL
        """
        return input_str.startswith(("http://", "https://"))

    def download_video(self, url: str, force: bool = False) -> str:
        """
        下载视频（带缓存检查）

        Args:
            url: 视频URL
            force: 是否强制重新下载

        Returns:
            视频文件路径
        """
        # 检查缓存
        if not force and url_cache.is_cached(url):
            cache_entry = url_cache.get(url)
            video_path = cache_entry["video_path"]
            logger.info(f"从缓存获取视频: {video_path}")
            return video_path

        # 下载视频
        logger.info(f"开始下载视频: {url}")
        import hashlib

        # 提取视频信息（自动使用代理重试）
        result = extract_video_with_retry(url, locale="zh")
        if not result["success"]:
            raise Exception(f"视频提取失败: {result['error']}")

        data = result["data"]

        # 找到视频URL
        video_url = None
        for media in data.get("medias", []):
            if media.get("media_type") == "video":
                video_url = media.get("resource_url")
                break

        if not video_url:
            raise Exception("未找到视频下载链接")

        # 生成文件名
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        output_file = config.path.VIDEO_DIR / f"video_{url_hash}.mp4"

        # 下载视频
        success = download_media(video_url, str(output_file))
        if not success:
            raise Exception("视频下载失败")

        # 添加到缓存
        url_cache.add(url, str(output_file), metadata={"title": data.get("text", "")})
        logger.info(f"视频下载完成: {output_file}")

        return str(output_file)

    def convert_to_audio(self, video_path: str) -> str:
        """
        将视频转换为音频

        Args:
            video_path: 视频文件路径

        Returns:
            音频文件路径
        """
        logger.info(f"开始转换视频为音频: {video_path}")
        from audio_convert import video_to_mp3_with_progress

        # 生成音频文件路径
        video_path_obj = Path(video_path)
        audio_path = config.path.AUDIO_DIR / f"{video_path_obj.stem}.mp3"

        # 进度回调
        def show_progress(percent: float):
            logger.debug(f"转换进度: {percent:.1f}%")

        # 转换
        result_path = video_to_mp3_with_progress(
            video_path,
            str(audio_path),
            bitrate=config.video.audio_bitrate,
            overwrite=True,
            progress_callback=show_progress,
        )

        logger.info(f"音频转换完成: {result_path}")
        return result_path

    def transcribe_audio(self, audio_path: str) -> Dict:
        """
        使用Whisper转录音频

        Args:
            audio_path: 音频文件路径

        Returns:
            转录结果字典
        """
        logger.info(f"开始转录音频: {audio_path}")
        start_time = time.time()

        result = self.whisper_model.transcribe(
            audio_path,
            language=config.model.whisper_language,
            initial_prompt=config.model.whisper_initial_prompt,
            verbose=config.model.whisper_verbose,
        )

        elapsed = time.time() - start_time
        logger.info(f"转录完成，耗时: {elapsed:.1f}秒")

        return result

    def detect_content_type(self, transcript: str) -> str:
        """
        检测内容类型

        Args:
            transcript: 转录文本

        Returns:
            内容类型 (algorithm, finance, general)
        """
        logger.info("正在检测内容类型...")

        # 生成检测prompt
        prompt = PromptTemplates.detect_content_type_prompt(transcript)

        # 调用LLM
        response = self.llm.generate_simple(prompt)
        response = response.strip().lower()

        # 验证返回值
        if response in config.content.content_types:
            logger.info(f"内容类型: {response}")
            return response
        else:
            logger.warning(f"未识别的内容类型: {response}，使用默认值 general")
            return "general"

    def analyze_content(
        self,
        transcript: str,
        content_type: Optional[str] = None,
    ) -> str:
        """
        分析内容

        Args:
            transcript: 转录文本
            content_type: 内容类型，如果为None则自动检测

        Returns:
            分析结果
        """
        # 检测内容类型
        if content_type is None:
            content_type = self.detect_content_type(transcript)

        # 生成分析prompt
        prompts = get_analysis_prompt(content_type, transcript)

        # 构建消息
        messages = [
            {"role": "system", "content": prompts["system"]},
            {"role": "user", "content": prompts["user"]},
        ]

        # 调用LLM
        logger.info(f"开始分析内容 (类型: {content_type})...")
        result = self.llm.generate(messages)
        logger.info("内容分析完成")

        return result

    def save_transcript(self, transcript_text: str, audio_path: str) -> str:
        """
        保存转录文本

        Args:
            transcript_text: 转录文本
            audio_path: 音频文件路径

        Returns:
            转录文件路径
        """
        audio_name = Path(audio_path).stem
        transcript_path = config.path.TRANSCRIPT_DIR / f"{audio_name}_transcript.txt"

        with open(transcript_path, "w", encoding="utf-8") as f:
            f.write(transcript_text)

        logger.info(f"转录文本已保存: {transcript_path}")
        return str(transcript_path)

    def save_analysis(self, analysis_text: str, audio_path: str) -> str:
        """
        保存分析结果

        Args:
            analysis_text: 分析文本
            audio_path: 音频文件路径

        Returns:
            分析文件路径
        """
        audio_name = Path(audio_path).stem
        analysis_path = config.path.TRANSCRIPT_DIR / f"{audio_name}_analysis.md"

        with open(analysis_path, "w", encoding="utf-8") as f:
            f.write(analysis_text)

        logger.info(f"分析结果已保存: {analysis_path}")
        return str(analysis_path)

    def run(
        self,
        input_source: str,
        content_type: Optional[str] = None,
        save_results: bool = True,
    ) -> Dict:
        """
        运行完整的分析流程

        Args:
            input_source: 输入源（音频文件路径、视频文件路径或URL）
            content_type: 内容类型，如果为None则自动检测
            save_results: 是否保存结果

        Returns:
            结果字典，包含transcript和analysis
        """
        logger.info(f"开始分析流程，输入: {input_source}")

        audio_path = None

        try:
            # 1. 判断输入类型并获取音频文件
            if self.is_url(input_source):
                # URL: 下载视频 -> 转音频
                video_path = self.download_video(input_source)
                audio_path = self.convert_to_audio(video_path)

            elif self.is_video_file(input_source):
                # 视频文件: 转音频
                audio_path = self.convert_to_audio(input_source)

            elif self.is_audio_file(input_source):
                # 音频文件: 直接使用
                audio_path = input_source

            else:
                raise ValueError(
                    f"不支持的输入类型: {input_source}\n"
                    f"支持的格式: {config.content.audio_formats + config.content.video_formats}"
                )

            # 2. 转录音频
            transcript_result = self.transcribe_audio(audio_path)
            transcript_text = transcript_result["text"]
            segments = transcript_result["segments"]

            # 3. 分析内容
            analysis_text = self.analyze_content(transcript_text, content_type)

            # 4. 保存结果
            transcript_path = None
            analysis_path = None
            if save_results:
                transcript_path = self.save_transcript(transcript_text, audio_path)
                analysis_path = self.save_analysis(analysis_text, audio_path)

            # 5. 返回结果
            result = {
                "input_source": input_source,
                "audio_path": audio_path,
                "transcript": transcript_text,
                "segments": segments,
                "analysis": analysis_text,
                "transcript_path": transcript_path,
                "analysis_path": analysis_path,
            }

            logger.info("分析流程完成")
            return result

        except Exception as e:
            logger.error(f"分析流程失败: {e}", exc_info=True)
            raise
# ~/Downloads/rclone-v1.70.3-osx-arm64/rclone copy -P --s3-upload-cutoff 1G   --s3-upload-concurrency 4 --transfers=4   --checkers=4  --ignore-checksum --fast-list cos:/test/zenong/large-v3.pt ./