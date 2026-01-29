#!/usr/bin/env python3
"""
简单的MCP测试脚本，用于验证工具列表
"""
import asyncio
import json
import sys
import os

async def test_mcp_tools():
    """测试MCP工具列表"""
    # 设置环境变量
    os.environ["MCP_TRANSPORT"] = "stdio"

    # 启动MCP服务器
    process = await asyncio.create_subprocess_exec(
        ".venv/bin/python",
        "-m",
        "ceph_mcp.server",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd="/app/auto-mcp-upload/data/2192"
    )

    try:
        # 等待服务器启动
        await asyncio.sleep(2)

        # 发送初始化请求
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "test-client",
                    "version": "1.0.0"
                }
            }
        }

        # 发送请求
        request_str = json.dumps(init_request) + "\n"
        process.stdin.write(request_str.encode())
        await process.stdin.drain()

        # 读取响应
        response_line = await asyncio.wait_for(process.stdout.readline(), timeout=5)
        if response_line:
            response = json.loads(response_line.decode())
            print("✅ 初始化成功")
            print(f"服务器信息: {response.get('result', {}).get('serverInfo', {})}")

        # 发送初始化完成通知
        initialized_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }

        notification_str = json.dumps(initialized_notification) + "\n"
        process.stdin.write(notification_str.encode())
        await process.stdin.drain()

        # 请求工具列表
        tools_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list"
        }

        tools_request_str = json.dumps(tools_request) + "\n"
        process.stdin.write(tools_request_str.encode())
        await process.stdin.drain()

        # 读取工具列表响应
        tools_response_line = await asyncio.wait_for(process.stdout.readline(), timeout=5)
        if tools_response_line:
            tools_response = json.loads(tools_response_line.decode())
            tools = tools_response.get('result', {}).get('tools', [])
            print(f"\n✅ 工具列表获取成功，共 {len(tools)} 个工具:")
            for tool in tools:
                print(f"  - {tool.get('name')}: {tool.get('description', '')[:80]}")
            return len(tools) > 0
        else:
            print("❌ 未能获取工具列表")
            return False

    except asyncio.TimeoutError:
        print("❌ 超时")
        return False
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False
    finally:
        # 终止进程
        process.terminate()
        await asyncio.sleep(1)
        if process.returncode is None:
            process.kill()

if __name__ == "__main__":
    success = asyncio.run(test_mcp_tools())
    sys.exit(0 if success else 1)