"""模型工厂类"""

import logging
from typing import Optional

from .base import BaseModel
from .volcengine_model import VolcengineModel
from src.config import config

logger = logging.getLogger(__name__)


class ModelFactory:
    """模型工厂类"""

    # 支持的厂商
    VENDORS = {
        "volcengine": VolcengineModel,
    }

    @classmethod
    def create_model(
        cls,
        vendor: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs
    ) -> BaseModel:
        """
        创建模型实例

        Args:
            vendor: 厂商名称 (volcengine)，默认使用配置中的值
            model_name: 模型名称，默认使用各厂商的默认模型
            **kwargs: 其他参数（temperature, max_tokens等）

        Returns:
            模型实例

        Raises:
            ValueError: 不支持的厂商
        """
        # 使用默认配置
        vendor = vendor or config.model.default_vendor
        vendor = vendor.lower()

        # 检查厂商是否支持
        if vendor not in cls.VENDORS:
            raise ValueError(
                f"不支持的厂商: {vendor}，"
                f"支持的厂商: {list(cls.VENDORS.keys())}"
            )

        # 获取模型类
        model_class = cls.VENDORS[vendor]

        # 创建模型实例
        if model_name:
            kwargs["model_name"] = model_name

        # 添加默认配置
        if "temperature" not in kwargs:
            kwargs["temperature"] = config.model.temperature
        if "max_tokens" not in kwargs:
            kwargs["max_tokens"] = config.model.max_tokens

        logger.info(f"创建模型: vendor={vendor}, model={model_name}, kwargs={kwargs}")
        return model_class(**kwargs)

    @classmethod
    def list_vendors(cls) -> list:
        """列出所有支持的厂商"""
        return list(cls.VENDORS.keys())

    @classmethod
    def list_models(cls, vendor: str) -> list:
        """
        列出指定厂商的所有可用模型

        Args:
            vendor: 厂商名称

        Returns:
            模型名称列表
        """
        vendor = vendor.lower()
        if vendor not in cls.VENDORS:
            raise ValueError(f"不支持的厂商: {vendor}")

        model_class = cls.VENDORS[vendor]
        # 创建临时实例获取可用模型列表
        temp_instance = model_class()
        return temp_instance.get_available_models()
