#!/usr/bin/env python3
"""
API POST 请求脚本
支持通过命令行输入 key-value 对发送 POST 请求
"""

import argparse
import json
import requests


def send_post_request(url: str, data: dict, headers: dict = None, no_proxy: bool = False) -> dict:
    """发送 POST 请求"""
    default_headers = {"Content-Type": "application/json"}
    if headers:
        default_headers.update(headers)
    
    # 如果禁用代理，设置 proxies 为空
    proxies = {"http": None, "https": None} if no_proxy else None
    
    try:
        response = requests.post(url, json=data, headers=default_headers, proxies=proxies)
        response.raise_for_status()
        return {
            "status_code": response.status_code,
            "response": response.json() if response.text else {}
        }
    except requests.exceptions.JSONDecodeError:
        return {
            "status_code": response.status_code,
            "response": response.text
        }
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}


def parse_key_value(kv_pairs: list) -> dict:
    """解析 key=value 格式的参数"""
    data = {}
    for pair in kv_pairs:
        if "=" in pair:
            key, value = pair.split("=", 1)
            # 尝试解析 JSON 值（支持数字、布尔值、数组等）
            try:
                data[key] = json.loads(value)
            except json.JSONDecodeError:
                data[key] = value
        else:
            print(f"警告: 忽略无效参数 '{pair}'，格式应为 key=value")
    return data


def main():
    parser = argparse.ArgumentParser(
        description="发送 POST 请求到 API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python api_post.py -u https://api.example.com/endpoint -d name=张三 age=25
  python api_post.py -u https://api.example.com/endpoint -d key1=value1 key2=value2 -H "Authorization=Bearer token123"
  python api_post.py -u https://api.example.com/endpoint -d items='["a","b","c"]' count=3
        """
    )
    parser.add_argument("-u", "--url", required=True, help="API URL 地址")
    parser.add_argument("-d", "--data", nargs="+", required=True, 
                        help="请求数据，格式: key1=value1 key2=value2")
    parser.add_argument("-H", "--header", nargs="*", default=[],
                        help="自定义请求头，格式: Header-Name=value")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="显示详细输出")
    parser.add_argument("--no-proxy", action="store_true",
                        help="禁用代理")

    args = parser.parse_args()

    # 解析数据参数
    data = parse_key_value(args.data)
    
    # 解析请求头
    headers = parse_key_value(args.header) if args.header else None

    if args.verbose:
        print(f"请求 URL: {args.url}")
        print(f"请求数据: {json.dumps(data, ensure_ascii=False, indent=2)}")
        if headers:
            print(f"自定义请求头: {headers}")
        print("-" * 50)

    # 发送请求
    result = send_post_request(args.url, data, headers, no_proxy=args.no_proxy)

    # 输出结果
    if "error" in result:
        print(f"❌ 请求失败: {result['error']}")
    else:
        print(f"✅ 状态码: {result['status_code']}")
        print("响应内容:")
        if isinstance(result['response'], dict):
            print(json.dumps(result['response'], ensure_ascii=False, indent=2))
        else:
            print(result['response'])


if __name__ == "__main__":
    main()

