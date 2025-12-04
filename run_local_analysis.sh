#!/bin/bash
# 本地视频金融内容分析脚本

# ==================== 配置区域 ====================
# 本地视频文件路径
video_file='1203完整版大摩闭门会-十五五电力规划展望.mp4'

# 分析类型: algorithm(算法), finance(金融), general(通用)
content_type='finance'
# ==================================================

# 检查视频文件是否存在
if [ ! -f "$video_file" ]; then
    echo "❌ 视频文件不存在: ${video_file}"
    exit 1
fi

# 获取文件名（不含扩展名）
video_name=$(basename "${video_file%.*}")
output_audio_file="${video_name}.mp3"

echo "=========================================="
echo "  本地视频金融内容分析工具"
echo "=========================================="
echo "视频文件: ${video_file}"
echo "分析类型: ${content_type}"
echo ""

# 第一步：转换为音频
echo "[1/2] 正在转换为音频..."
python legacy/audio_convert.py "$video_file" "$output_audio_file"
if [ $? -ne 0 ]; then
    echo "❌ 音频转换失败"
    exit 1
fi
echo "✅ 音频转换完成: ${output_audio_file}"
echo ""

# 第二步：分析内容
echo "[2/2] 正在分析内容（类型: ${content_type}）..."
python cli.py analyze "$output_audio_file" --content-type "$content_type" --verbose
if [ $? -ne 0 ]; then
    echo "❌ 内容分析失败"
    exit 1
fi

echo ""
echo "=========================================="
echo "  分析完成！"
echo "=========================================="
echo "转录结果: data/transcripts/${video_name}_transcript.txt"
echo "分析结果: data/transcripts/${video_name}_analysis.md"

