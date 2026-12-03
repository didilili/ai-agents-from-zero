
import os
import json
import requests

# =========================
# 1. 基础配置
# =========================

# 响应返回模式
STREAMING_MODE = "streaming"
BLOCKING_MODE = "blocking"

# 从环境变量读取 Dify 应用 API Key
API_KEY = os.getenv("DIFY_API_KEY")

# Dify 官方云端 API 地址
BASE_URL = "https://api.dify.ai/v1"

# Dify 工作流开始节点的输入变量名
# 必须与你在 Dify 开始节点中设置的变量名一致
INPUT_VARIABLE = "input_text"

# 工作流事件标识
WORKFLOW_FINISHED = "workflow_finished"
WORKFLOW_SUCCESS = "succeeded"


# =========================
# 2. 启动 Dify 工作流
# =========================

def stream_dify_workflow(
    target,
    api_key=API_KEY,
    base_url=BASE_URL,
    username="python_request",
    mode=STREAMING_MODE,
    input_name=INPUT_VARIABLE
):
    """
    通过 POST 请求启动 Dify 工作流，
    使用 SSE 接收工作流执行结果。

    target: 传入工作流的文本
    api_key: Dify 应用 API Key
    base_url: Dify API 地址
    username: 用户标识
    mode: 响应模式
    input_name: Dify 开始节点的输入变量名
    """

    # 检查 API Key
    if not api_key:
        print("错误：没有设置 DIFY_API_KEY 环境变量")
        return None

    # 拼接工作流运行 URL
    url = f"{base_url.rstrip('/')}/workflows/run"

    # 请求头
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # 请求体
    payload = {
        "inputs": {
            input_name: target
        },
        "response_mode": mode,
        "user": username
    }

    try:
        # 发送 POST 请求
        with requests.post(
            url,
            headers=headers,
            json=payload,
            stream=True,
            timeout=(10, 120)
        ) as response:

            # 检查 HTTP 状态码
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                print("错误信息：", response.text)
                return None

            response.encoding = "utf-8"

            print("=== 开始接收流式响应 ===")

            # 逐行接收 SSE 数据
            for line in response.iter_lines(decode_unicode=True):

                if not line:
                    continue

                # 兼容返回字节数据的情况
                if isinstance(line, bytes):
                    line = line.decode("utf-8")

                # 只处理 SSE 中的 data 数据
                if not line.startswith("data:"):
                    continue

                # 去除 SSE 前缀
                json_text = line[len("data:"):].strip()

                try:
                    # 将 JSON 字符串转换为 Python 字典
                    json_data = json.loads(json_text)

                except json.JSONDecodeError as e:
                    print("JSON 解析失败：", e)
                    print("原始数据：", line)
                    continue

                # 获取事件名称
                event = json_data.get("event")

                # 工作流执行完成
                if event == WORKFLOW_FINISHED:

                    print("\n---> 工作流执行完毕 <---")

                    data = json_data.get("data") or {}

                    workflow_status = data.get("status")

                    # 判断工作流是否执行成功
                    if workflow_status == WORKFLOW_SUCCESS:

                        print("---> 工作流执行成功 <---")

                        # 获取所有最终输出变量
                        outputs = data.get("outputs") or {}

                        print("\n=== 工作流最终输出 ===")

                        print(
                            json.dumps(
                                outputs,
                                ensure_ascii=False,
                                indent=4
                            )
                        )

                        return outputs

                    else:
                        print("---> 工作流执行失败 <---")
                        print("执行状态：", workflow_status)
                        print("错误信息：", data.get("error"))

                        return None

                # 工作流执行失败事件
                elif event == "error":

                    print("工作流返回错误：")
                    print(json.dumps(
                        json_data,
                        ensure_ascii=False,
                        indent=4
                    ))

                    return None

            print("=== 流式响应结束，但未收到完成事件 ===")
            return None

    except requests.exceptions.Timeout:
        print("请求超时，请检查工作流执行时间和网络连接。")
        return None

    except requests.exceptions.RequestException as e:
        print("请求发生错误：", e)
        return None

    except Exception as e:
        print("程序发生异常：", e)
        return None


# =========================
# 3. 主程序入口
# =========================

if __name__ == "__main__":

    # 测试输入
    test_text = "新能源发展现状"

    # 启动工作流
    result = stream_dify_workflow(test_text)

    print("\n---------- 最终结果 ----------")

    if result is not None:
        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        ))
    else:
        print("工作流没有返回有效结果。")
