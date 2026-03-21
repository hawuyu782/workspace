"""
归朴 - 频率限制中间件

使用 slowapi 实现请求频率限制
"""
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request
from starlette.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


def create_limiter(enabled: bool = True, 
                   requests_per_minute: int = 100,
                   requests_per_hour: int = 1000):
    """
    创建频率限制器
    
    Args:
        enabled: 是否启用限流
        requests_per_minute: 每分钟请求数限制
        requests_per_hour: 每小时请求数限制
    
    Returns:
        Limiter 实例
    """
    if not enabled:
        logger.info("⚠️ 频率限制已禁用")
        return None
    
    logger.info(f"🔒 启用频率限制：{requests_per_minute}/分钟，{requests_per_hour}/小时")
    
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[
            f"{requests_per_minute}/minute",
            f"{requests_per_hour}/hour"
        ],
        storage_uri="memory://",  # 使用内存存储（生产环境可用 redis://）
        strategy="fixed-window"  # 固定窗口策略
    )
    
    return limiter


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """
    频率限制超出处理函数
    
    Args:
        request: 请求对象
        exc: 频率限制超出异常
    
    Returns:
        JSON 响应
    """
    logger.warning(f"⚠️ 频率限制超出：{request.client.host} - {exc.detail}")
    
    return JSONResponse(
        status_code=429,
        content={
            "error": "Too Many Requests",
            "detail": str(exc.detail),
            "retry_after": exc.headers.get("Retry-After", "60")
        }
    )


# 快捷函数
def get_limiter_from_config(config) -> Limiter:
    """从配置创建限流器"""
    return create_limiter(
        enabled=config.rate_limit_enabled,
        requests_per_minute=config.rate_limit_per_minute,
        requests_per_hour=config.rate_limit_per_hour
    )
