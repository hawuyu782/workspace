"""
MCP 客户端 - 通过 stdio 与 MCP 服务通信
"""

import subprocess
import json
import os
import logging
import time
from typing import Dict, Any, Optional, List
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class MCPTool:
    name: str
    description: str
    inputSchema: dict


class MCPClient:
    """MCP 客户端（每次调用启动一个独立进程）"""
    
    def __init__(self, api_key: str, api_host: str = 'https://api.minimaxi.com'):
        self.api_key = api_key
        self.api_host = api_host
        self.uvx_path = '/home/shangguanyun1/.local/bin/uvx'
    
    def _send_messages(self, messages: List[dict], wait_time: int = 10) -> List[dict]:
        """发送消息并等待响应"""
        env = os.environ.copy()
        env['MINIMAX_API_KEY'] = self.api_key
        env['MINIMAX_API_HOST'] = self.api_host
        
        proc = subprocess.Popen(
            [self.uvx_path, 'minimax-coding-plan-mcp'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # 发送所有消息
        for msg in messages:
            proc.stdin.write((json.dumps(msg) + '\n').encode('utf-8'))
            proc.stdin.flush()
            time.sleep(0.5)
        
        # 等待工具执行
        time.sleep(wait_time)
        
        # 关闭输入并读取所有输出
        proc.stdin.close()
        output = []
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            output.append(line.decode('utf-8').strip())
        
        proc.wait()
        return output
    
    def list_tools(self) -> List[MCPTool]:
        """列出可用工具"""
        messages = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
                'protocolVersion': '2024-11-05',
                'capabilities': {},
                'clientInfo': {'name': 'guipu', 'version': '1.0'}
            }},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list', 'params': {}}
        ]
        
        output_lines = self._send_messages(messages, wait_time=5)
        
        tools = []
        for line in output_lines:
            if not line.strip():
                continue
            try:
                resp = json.loads(line)
                if resp.get('id') == 2 and 'result' in resp:
                    for tool in resp['result'].get('tools', []):
                        tools.append(MCPTool(
                            name=tool['name'],
                            description=tool.get('description', ''),
                            inputSchema=tool.get('inputSchema', {})
                        ))
            except json.JSONDecodeError:
                continue
        
        return tools
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        messages = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
                'protocolVersion': '2024-11-05',
                'capabilities': {},
                'clientInfo': {'name': 'guipu', 'version': '1.0'}
            }},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {
                'name': tool_name,
                'arguments': arguments
            }}
        ]
        
        output_lines = self._send_messages(messages, wait_time=10)
        
        # 解析响应 - 找到 id=2 的响应
        for line in output_lines:
            if not line.strip():
                continue
            try:
                resp = json.loads(line)
                if resp.get('id') == 2:
                    if 'result' in resp:
                        content = resp['result'].get('content', [])
                        if content and content[0].get('type') == 'text':
                            try:
                                return {'success': True, 'result': json.loads(content[0]['text'])}
                            except json.JSONDecodeError:
                                return {'success': True, 'result': content[0]['text']}
                    elif 'error' in resp:
                        return {'success': False, 'error': resp['error'].get('message', 'Unknown error')}
            except (json.JSONDecodeError, KeyError, IndexError):
                continue
        
        return {'success': False, 'error': 'No valid response received', 'raw': output_lines[:3]}


# 全局客户端实例
_client: Optional[MCPClient] = None


def get_client() -> MCPClient:
    global _client
    if _client is None:
        api_key = os.environ.get('MINIMAX_API_KEY', '')
        if not api_key:
            env_path = Path('/归朴/return/.env')
            if env_path.exists():
                with open(env_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith('MINIMAX_API_KEY='):
                            api_key = line.split('=', 1)[1].strip()
                            break
        _client = MCPClient(api_key)
    return _client


def web_search(query: str) -> Dict[str, Any]:
    """网络搜索"""
    client = get_client()
    return client.call_tool('web_search', {'query': query})


def understand_image(prompt: str, image_url: str) -> Dict[str, Any]:
    """图片理解"""
    client = get_client()
    return client.call_tool('understand_image', {'prompt': prompt, 'image_url': image_url})


if __name__ == '__main__':
    print("MCP 客户端测试")
    client = get_client()
    print("Available tools:", [t.name for t in client.list_tools()])
    print("\nTesting web_search:")
    result = web_search('hello')
    print(json.dumps(result, ensure_ascii=False, indent=2)[:1000])
