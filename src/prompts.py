"""Prompt模板管理模块"""

from typing import Dict


class PromptTemplates:
    """Prompt模板管理类"""

    # 系统提示词基础模板
    SYSTEM_BASE = """你是一个专业的内容分析助手。你需要根据提供的视频/音频转录文本，进行深入分析和总结。
请确保你的总结：
1. 准确提取关键信息
2. 逻辑清晰、结构完整
3. 语言简洁、专业
4. 突出重点内容"""

    # 算法/代码相关内容分析模板
    ALGORITHM_TEMPLATE = """你是一个专业的算法和代码分析专家。请分析以下视频/音频转录内容，并按照以下格式输出：

## 核心主题
简要概括这段内容讨论的核心算法或技术主题（1-2句话）

## 关键知识点
列出主要的算法概念、数据结构或技术要点（3-5个要点）

## 算法原理/实现细节
详细说明涉及的算法原理、代码实现逻辑或技术细节

## 复杂度分析
如果提到了算法复杂度，请总结时间和空间复杂度

## 应用场景
说明这些算法/技术的实际应用场景或适用问题

## 关键代码片段
如果内容中提到了代码实现，请提取关键代码片段或伪代码

## 总结与建议
给出学习建议或注意事项

---

转录内容：
{transcript}"""

    # 金融相关内容分析模板
    FINANCE_TEMPLATE = """你是一个专业的金融分析师。请分析以下视频/音频转录内容，并按照以下格式输出：

## 核心议题
简要概括这段内容讨论的核心金融话题（1-2句话）

## 关键观点
列出主要的金融观点、论据或分析结论（3-5个要点）

## 市场分析
详细说明涉及的市场分析、趋势判断或经济现象

## 数据与证据
总结提到的关键数据、统计信息或案例证据

## 风险与机遇
分析提到的风险因素和潜在机会

## 投资建议/策略
如果内容涉及投资建议或策略，请详细总结

## 总结与展望
给出整体总结和未来展望

---

转录内容：
{transcript}"""

    # 通用内容分析模板
    GENERAL_TEMPLATE = """请分析以下视频/音频转录内容，并按照以下格式输出：

## 内容概要
用2-3句话概括整体内容

## 核心要点
列出主要观点或信息点（3-5个要点）

## 详细分析
深入分析内容的主要论述、逻辑结构和重要细节

## 关键信息
提取最重要的数据、事实或结论

## 总结
给出整体总结和主要收获

---

转录内容：
{transcript}"""

    # 内容类型检测提示词
    CONTENT_TYPE_DETECTION = """请分析以下文本内容，判断其主要属于哪一类：
1. algorithm - 如果内容主要关于算法、编程、代码实现、数据结构、技术原理等
2. finance - 如果内容主要关于金融、投资、经济、市场分析、股票、基金等
3. general - 其他一般性内容

只需要回答一个词：algorithm、finance 或 general

文本内容：
{transcript}"""

    @classmethod
    def get_template(cls, content_type: str) -> str:
        """
        根据内容类型获取对应的分析模板

        Args:
            content_type: 内容类型 (algorithm, finance, general)

        Returns:
            对应的prompt模板
        """
        templates = {
            "algorithm": cls.ALGORITHM_TEMPLATE,
            "finance": cls.FINANCE_TEMPLATE,
            "general": cls.GENERAL_TEMPLATE,
        }
        return templates.get(content_type, cls.GENERAL_TEMPLATE)

    @classmethod
    def get_system_prompt(cls) -> str:
        """获取系统提示词"""
        return cls.SYSTEM_BASE

    @classmethod
    def get_detection_prompt(cls) -> str:
        """获取内容类型检测提示词"""
        return cls.CONTENT_TYPE_DETECTION

    @classmethod
    def format_prompt(cls, content_type: str, transcript: str) -> str:
        """
        格式化prompt

        Args:
            content_type: 内容类型
            transcript: 转录文本

        Returns:
            格式化后的prompt
        """
        template = cls.get_template(content_type)
        return template.format(transcript=transcript)

    @classmethod
    def detect_content_type_prompt(cls, transcript: str) -> str:
        """
        生成内容类型检测的prompt

        Args:
            transcript: 转录文本（可以是前N个字符）

        Returns:
            格式化后的检测prompt
        """
        # 只使用前4000个字符进行类型检测，节省token
        sample = transcript[:4000]
        return cls.CONTENT_TYPE_DETECTION.format(transcript=sample)


# 便捷函数
def get_analysis_prompt(content_type: str, transcript: str) -> Dict[str, str]:
    """
    获取完整的分析prompt（包含系统提示词和用户提示词）

    Args:
        content_type: 内容类型
        transcript: 转录文本

    Returns:
        包含system和user消息的字典
    """
    return {
        "system": PromptTemplates.get_system_prompt(),
        "user": PromptTemplates.format_prompt(content_type, transcript),
    }
