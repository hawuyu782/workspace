"""
归朴 - 配置模块

从环境变量加载敏感配置，避免硬编码
"""
import os
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)

# 基础路径（优先使用环境变量）
GUIPU_BASE = Path(os.getenv("GUIPU_BASE", "/归朴/return"))

# 核心路径
MEMORY_BASE = GUIPU_BASE / "shared-memory"
CONFIG_BASE = GUIPU_BASE / "config"
LOG_BASE = GUIPU_BASE / "logs"

# 关系系统路径
RELATIONSHIP_CONFIG = CONFIG_BASE / "relationship.yaml"
HEARTBEAT_DIR = MEMORY_BASE / "heartbeat"
MILESTONE_DIR = MEMORY_BASE / "milestones"
HEART_TO_HEART_DIR = MEMORY_BASE / "heart-to-heart"
TRUST_DIR = GUIPU_BASE / "data" / "trust"

# 对话系统路径
CATEGORIES_CONFIG = CONFIG_BASE / "categories.yaml"
CONVERSATION_DIR = MEMORY_BASE / "conversations"

# 个人文件路径
PERSONAL_DIR = MEMORY_BASE / "personal"
SOUL_FILE = PERSONAL_DIR / "炁-SOUL.md"
USER_FILE = PERSONAL_DIR / "炁-USER.md"

# 工具输出路径
OUTPUT_BASE = GUIPU_BASE / "minimax-output"

# 日志文件路径
FEISHU_LOG = LOG_BASE / "feishu.log"

def ensure_dirs():
    """确保所有必要目录存在"""
    for dir_path in [
        MEMORY_BASE,
        CONFIG_BASE,
        LOG_BASE,
        HEARTBEAT_DIR,
        MILESTONE_DIR,
        HEART_TO_HEART_DIR,
        TRUST_DIR,
        CONVERSATION_DIR,
        PERSONAL_DIR,
        OUTPUT_BASE
    ]:
        dir_path.mkdir(parents=True, exist_ok=True)

# 验证配置
print(f"[配置] 归朴根目录: {GUIPU_BASE}")
print(f"[配置] 记忆目录: {MEMORY_BASE}")
print(f"[配置] 配置目录: {CONFIG_BASE}")
