url='https://www.bilibili.com/video/BV1dVSeBLELQ/?spm_id_from=333.337.search-card.all.click&vd_source=cb92c6c772a87518647a422efef6768a' 

video_name='1203完整版大摩闭门会-十五五电力规划展望'

output_video_file="${video_name}.mp4"
output_audio_file="${video_name}.mp3"

python snapany_api.py -u $url -d --output $output_video_file

python legacy/audio_convert.py $output_video_file $output_audio_file