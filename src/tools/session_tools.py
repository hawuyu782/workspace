"""
归朴 - 会话工具

创建子代理处理专门任务
"""

from typing import Dict, Any
from loguru import logger
from datetime import datetime
from pathlib import Path
import json
import uuid
import subprocess
import sys


def create_subagent(task: str, agent_type: str = "coder") -> Dict[str, Any]:
    """
    创建子代理来处理专门任务
    
    Args:
        task: 任务描述
        agent_type: 代理类型（coder、writer、researcher）
    
    Returns:
        创建结果和执行状态
    """
    logger.info(f"🤖 创建子代理：{agent_type} - {task[:50]}...")
    
    # 子代理类型对应的提示词
    agent_prompts = {
        "coder": "你是一个专业的代码助手，擅长编程、调试和代码审查。",
        "writer": "你是一个专业的写作助手，擅长文章撰写、文案创作和内容优化。",
        "researcher": "你是一个专业的研究助手，擅长信息搜集、数据分析和报告撰写。"
    }
    
    # 生成子代理 ID
    subagent_id = f"subagent_{agent_type}_{uuid.uuid4().hex[:8]}"
    
    # 创建子代理工作目录
    subagent_dir = Path("/归朴/return/shared-memory/subagents")
    subagent_dir.mkdir(parents=True, exist_ok=True)
    
    work_dir = subagent_dir / subagent_id
    work_dir.mkdir(parents=True, exist_ok=True)
    
    # 构建完整的任务提示
    system_prompt = agent_prompts.get(agent_type, agent_prompts["coder"])
    full_task = f"{system_prompt}\n\n任务：{task}\n\n请完成上述任务，并输出结果。"
    
    # 调用模型执行任务
    try:
        # 导入模型调用模块
        sys.path.insert(0, str(Path("/归朴/return/src")))
        from model_caller import call_minimax
        
        # 调用模型
        logger.info(f"🚀 子代理开始执行任务...")
        result = call_minimax(full_task, context=None, channel="subagent")
        
        # 保存结果
        result_file = work_dir / "result.md"
        result_file.write_text(f"# 子代理执行结果\n\n**任务**: {task}\n\n**结果**:\n\n{result}")
        
        # 保存元数据
        meta = {
            "id": subagent_id,
            "type": agent_type,
            "task": task,
            "status": "completed",
            "created_at": datetime.now().isoformat(),
            "result_file": str(result_file)
        }
        (work_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        
        logger.info(f"✅ 子代理执行完成：{subagent_id}")
        
        return {
            "success": True,
            "subagent_id": subagent_id,
            "agent_type": agent_type,
            "task": task,
            "result": result[:500] + "..." if len(result) > 500 else result,
            "result_file": str(result_file)
        }
        
    except Exception as e:
        logger.error(f"❌ 子代理执行失败：{e}", exc_info=True)
        return {
            "success": False,
            "subagent_id": subagent_id,
            "error": str(e)
        }
