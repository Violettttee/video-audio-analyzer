"""火山引擎模型实现"""

import os
import logging
from typing import List, Dict
from volcenginesdkarkruntime import Ark

from .base import BaseModel
from src.config import config

logger = logging.getLogger(__name__)


class VolcengineModel(BaseModel):
    """火山引擎（豆包）模型"""

    # 可用模型列表
    AVAILABLE_MODELS = [
        "doubao-seed-1-6-thinking-250715",
    ]

    def __init__(
        self,
        model_name: str = "doubao-seed-1-6-thinking-250715",
        temperature: float = 1.0,
        max_tokens: int = 4096,
        api_key: str = None,
        base_url: str = None,
    ):
        """
        初始化火山引擎模型

        Args:
            model_name: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
            api_key: API密钥
            base_url: API基础URL
        """
        super().__init__(model_name, temperature, max_tokens)

        # API配置
        self.api_key = api_key or config.model.ark_api_key
        self.base_url = base_url or config.model.ark_base_url

        # 初始化客户端
        self.client = Ark(
            api_key=self.api_key,
            base_url=self.base_url,
        )

        logger.info(f"火山引擎模型已初始化: {self.model_name}")

    def generate(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """
        生成回复

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Returns:
            生成的文本
        """
        try:
            # 合并参数
            params = {
                "model": self.model_name,
                "messages": messages,
                "temperature": kwargs.get("temperature", self.temperature),
                "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            }

            # 添加其他参数
            for key, value in kwargs.items():
                if key not in ["temperature", "max_tokens"]:
                    params[key] = value

            logger.debug(f"调用火山引擎API: {params}")

            # 调用API
            completion = self.client.chat.completions.create(**params)

            # 提取回复
            response = completion.choices[0].message.content

            logger.info(f"火山引擎API调用成功，返回 {len(response)} 字符")
            return response

        except Exception as e:
            logger.error(f"火山引擎API调用失败: {e}")
            raise

    def get_available_models(self) -> List[str]:
        """获取可用模型列表"""
        return self.AVAILABLE_MODELS
