import re

# 读取原文件
with open('/归朴/return/channel/feishu.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 在 send_emoji 方法后添加新方法
insert_after = '    def get_chat_info(self, chat_id: str)'

new_methods = '''    def _upload_file(self, file_path: str, type: str = file) -> Optional[str]:
        
