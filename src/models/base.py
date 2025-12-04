"""基础模型类"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BaseModel(ABC):
    """LLM基础抽象类"""

    def __init__(
        self,
        model_name: str,
        temperature: float = 1.0,
        max_tokens: int = 4096,
    ):
        """
        初始化模型

        Args:
            model_name: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
        """
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        logger.info(f"初始化模型: {model_name}")

    @abstractmethod
    def generate(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """
        生成回复

        Args:
            messages: 消息列表，格式: [{"role": "user/assistant/system", "content": "..."}]
            **kwargs: 额外参数

        Returns:
            模型生成的文本
        """
        pass

    def generate_simple(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        简化的生成接口

        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词（可选）
            **kwargs: 额外参数

        Returns:
            模型生成的文本
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return self.generate(messages, **kwargs)

    @abstractmethod
    def get_available_models(self) -> List[str]:
        """
        获取可用的模型列表

        Returns:
            模型名称列表
        """
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(model={self.model_name})"
