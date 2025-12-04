#!/bin/bash
# 视频下载与金融内容分析脚本

# ==================== 配置区域 ====================
# 视频URL
url='https://www.bilibili.com/video/BV1dVSeBLELQ/?spm_id_from=333.337.search-card.all.click&vd_source=cb92c6c772a87518647a422efef6768a'

# 视频名称（用于生成文件名）
video_name='1203完整版大摩闭门会-十五五电力规划展望'

# 分析类型: algorithm(算法), finance(金融), general(通用)
content_type='finance'
# ==================================================

# 生成文件路径
output_video_file="${video_name}.mp4"
output_audio_file="${video_name}.mp3"

echo "=========================================="
echo "  视频下载与金融内容分析工具"
echo "=========================================="
echo "视频名称: ${video_name}"
echo "分析类型: ${content_type}"
echo ""

# 第一步：下载视频
echo "[1/3] 正在下载视频..."
python snapany_api.py -u "$url" -d --output "$output_video_file"
if [ $? -ne 0 ]; then
    echo "❌ 视频下载失败，请检查URL或网络"
    exit 1
fi
echo "✅ 视频下载完成: ${output_video_file}"
echo ""

# 第二步：转换为音频
echo "[2/3] 正在转换为音频..."
python legacy/audio_convert.py "$output_video_file" "$output_audio_file"
if [ $? -ne 0 ]; then
    echo "❌ 音频转换失败"
    exit 1
fi
echo "✅ 音频转换完成: ${output_audio_file}"
echo ""

# 第三步：分析内容
echo "[3/3] 正在分析内容（类型: ${content_type}）..."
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

