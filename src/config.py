"""
归朴系统配置模块

集中管理所有路径和配置，避免硬编码
"""
import os
from pathlib import Path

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
