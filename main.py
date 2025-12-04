import time
import whisper

model = whisper.load_model("/data/minimax-dialogue/users/zenong/algorithm/projecs/AudioAnalysis/model/large-v3.pt")
start_time = time.time()

result = model.transcribe(
    "test_2.mp3",
    language="zh",  # 明确指定中文
    initial_prompt="以下是普通话的句子。",  # 引导输出标点
    verbose=True,
)
end_time = time.time()
print(f"Time taken: {end_time - start_time} seconds")
# 输出完整文本
print("=" * 50)
print("完整文本：")
print(result["text"])

# 分段输出（带时间戳）
print("\n" + "=" * 50)
print("分段内容：")
for seg in result["segments"]:
    print(f"[{seg['start']:>6.1f}s] {seg['text']}")