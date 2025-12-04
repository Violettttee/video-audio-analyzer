import os
# Install SDK:  pip install 'volcengine-python-sdk[ark]'
from volcenginesdkarkruntime import Ark

def get_volcengine_response(model, messages):
    ARK_API_KEY = os.environ.get("ARK_API_KEY", "74671d17-56cb-46c5-8695-dbee7ae816e5")
    client = Ark(
        # Get API Key：https://console.volcengine.com/ark/region:ark+cn-beijing/apikey
        api_key=ARK_API_KEY, 
        # The base URL for model invocation
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        )
    completion = client.chat.completions.create(
        # Replace with Model ID
        model=model,
        messages=messages
    )
    return completion.choices[0].message.content

import json
import os
import time

import requests
from concurrent.futures import ThreadPoolExecutor, as_completed 

class ReplyEmptyError(Exception):
    def __init__(self, reply: str):
        self.reply = reply

    def __str__(self):
        return f"reply is empty: {self.reply}"
class ReplySkipError(Exception):
    def __init__(self, reply: str):
        self.reply = reply
    def __str__(self):
        return f"The query is not applicable, maybe consider to skip it: {self.reply}"

class ReplyExitError(Exception):
    def __init__(self, reply: str):
        self.reply = reply
    def __str__(self):
        return f"Fatal error, must exit: {self.reply}"
    
def _construct_data_for_gemini(messages, model_version_proxy, temperature, max_tokens, params = {}): 

    system_instruction = None
    new_messages = [] 
    for message in messages: 
        if message['role'] == 'system': 
            system_instruction = {"parts":[{"text": message['content']}]} 
            continue 
        if message['role'] == 'assistant': 
            message['role'] = 'model' 
        new_message = {"role": message['role'], "parts": [{"text": message['content']}]} 
        new_messages.append(new_message) 

    data = {
        "model": model_version_proxy, 
        "contents": new_messages, 
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens, **params}
    } 
    if system_instruction: 
        data['system_instruction'] = system_instruction 
        
    return data 

def _get_response_from_gemini(response):
    response_dict = json.loads(response.text)['candidates'][0]
    if response_dict.get('finishReason', 'STOP') == "STOP":
        if len(response_dict['content']['parts']) > 1 and response_dict['content']['parts'][0].get('thought', False) is True:
            thinking_text = response_dict['content']['parts'][0]['text']
            response_text = response_dict['content']['parts'][1]['text']
        else:
            thinking_text = ""
            response_text = response_dict['content']['parts'][0]['text']
        if thinking_text:
            response_text = "<think>" + thinking_text + "</think>\n" + response_text
        assert response_text
        return response_text
    elif response_dict.get("finishReason", "STOP") == "SAFETY":
        print(f"SAFETY ERROR: {response.text}")
        raise ReplySkipError(response.text)
    elif "promptFeedback" in response_dict:
        print(f"BLOCK ERROR: {response.text}")
        raise ReplySkipError(response.text)
    else:
        print(f"OTHER ERROR: {response.text}")
        raise ReplyExitError(response.text)
    
def get_gpt_response(messages, model_version_proxy, temperature, max_tokens, params, max_try=100, debug=False):
    """Get response from GPT model using minimax API
    """

    # Check input
    for message in messages:
        assert 'role' in message and 'content' in message
        assert message['role'] in ['developer', 'system', 'user', 'assistant']

    max_try = int(os.environ.get('MINIMAX_GPT_MAX_TRY', max_try))

    # Get token
    model_map_token = {
        'gemini-2.5-pro':
        ('mLWkPNSJuS81soHcbSuWh1MLYZLulq4r71aPaejWYx78m35GMvFxMFRa8eP5dsxlkoHEFS8yNcxlxg66PzmlbvqiByByYnvZAXFsVOjHeqvVuNFPUU1U6pW7yHGrIB3opIJhhkYX9SlPUJWlvInRsg==', '610e4bc50a3c533b5401370fe126b36741872487460328603007d0c014158740'),
        'gemini-3-pro-preview':
        ('VAm0udzlBIw1C5_ynbpG_o7419_u2f4f9VyKfrj6bU3oLuCzbCAht8B4Q_EdPgPuufIZYOxAlPwZgUZ3krEBD-3VjFKlpDeqFK3GMzyHZQLGqnuEL93qYlXeIBZg9LiQqBdmIv0E011Tr8TWku60Sg==', '610e4bc50a3c533b5401370fe126b36741872487460328603007d0c014158740'),
        }
        
    minimax_token = model_map_token[model_version_proxy][0]
    billing_token = model_map_token[model_version_proxy][1]


    # Call API
    url = "http://thirdpart-proxy-prod.xaminim.com/v1/proxy"
    headers = {"Content-Type": "application/json;", "minimax_token": minimax_token, "billing_token": billing_token,
               "Accept-Encoding": "deflate"}
    
    data = _construct_data_for_gemini(messages, model_version_proxy, temperature, max_tokens, params)
    if debug:
        print("=== data ===")
        print(data)
        print("=== headers ===")
        print(headers)

    trial = 0
    while trial < max_try:
        try:
            response = requests.post(url, headers=headers, json=data, timeout=1800)
            if debug:
                print("=== response ===")
                print(response.text)

            reply = _get_response_from_gemini(response)
            return reply
        except (ReplyExitError, ReplySkipError) as e:
            print(e)
            exit(1)
        except (ReplyEmptyError, Exception) as e:
            exception_backoff = min(1.2**trial, 20)  # expontial back off
            print(
                f"*** 模型 {model_version_proxy} 发生错误: {e}, minimax token: '{minimax_token}', 在 AI 数据获取群 @庚辰 反馈 ***",
                f"Retry {trial} after {exception_backoff} sec...",
            )
            time.sleep(exception_backoff)
            trial += 1
    print(f"GPT_CALL FAILED MINIMAX: max_try exceeded, data: {data}, response: {response.text}")
    return None


if __name__ == '__main__':

    # prompt = "什么是微分流形"
    # prompt = "一种文本压缩算法按以下规则工作：给定一个只包含大写英文字母的输入字符串，算法从左到右扫描字符串，将任何连续相同的字母序列替换为形如N[L]的编码，其中N是重复次数，L是重复的字母。例如，序列AAA将被替换为3[A]，BBBB将被替换为4[B]。如果某个字母只出现一次，则保持不变。如果压缩后的编码长度不比原序列短，则保留原始序列。最终，所有压缩后的编码和未压缩的字母连接起来，形成最终的压缩字符串。\n给定输入字符串：AAABCCDDDDDEFGGGHIJKLMMMMNOOPQQQ，请根据上述算法模拟压缩过程，给出最终的压缩字符串，并解释每一步。"
    # sys_prompt = "你是3岁小孩，完全不懂数学"
    
    questions = ["strawberry 有几个r", "9.9 和 9.11 哪个大", "如果你变成了一个人你最想做什么"]
    sys_prompt = "You are a helpful assistant."
    
    
    model = 'gemini-3-pro-preview'
    messages_list_for_gemini = [
        [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": question}
        ]
        for question in questions
    ]
    temperature = 0
    max_tokens = 64000
    extra_params_for_gemini = {
        "thinkingConfig": {"includeThoughts": True}
    }
    
    print(f"单次调用模型: {model}")
    responses_gemini = get_gpt_response(messages_list_for_gemini[0], model, temperature, max_tokens, extra_params_for_gemini, debug=True)
    print(responses_gemini)

    # 批量调用
    print(f"批量调用模型: {model}")
    start_time = time.time()
    print(f'\n\n{model}, test case:')
    
    # 创建参数元组列表 (starmap风格)
    args_list = [(messages, model, temperature, max_tokens, extra_params_for_gemini) 
                 for messages in messages_list_for_gemini]
    
    def call_with_args(args):
        return get_gpt_response(*args)
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(call_with_args, args) for args in args_list]
        for future in as_completed(futures):
            result = future.result()
            print(result)
    print(f"批量调用时间: {time.time() - start_time}")
