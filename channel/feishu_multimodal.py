"""
归朴 - 飞书多模态消息扩展

扩展功能：图片、音频、视频、文件发送
"""

from typing import Optional
from loguru import logger
import requests
import json


class FeishuMultimodalMixin:
    """飞书多模态消息混合类"""
    
    def _upload_file(self, file_path: str, type: str = "file") -> Optional[str]:
        """
        上传文件到飞书（内部方法）
        
        Args:
            file_path: 本地文件路径
            type: 文件类型（file/image/audio/video）
        
        Returns:
            file_key 或 None（失败）
        """
        url = f"{self.api_base}/im/v1/images" if type == "image" else f"{self.api_base}/im/v1/files"
        
        try:
            with open(file_path, "rb") as f:
                file_content = f.read()
        except Exception as e:
            logger.error(f"读取文件失败：{e}")
            return None
        
        files = {
            "image": (file_path.split("/")[-1], file_content)
        } if type == "image" else {
            "file": (file_path.split("/")[-1], file_content)
        }
        
        headers = {"Authorization": f"Bearer {self._get_tenant_access_token()}"}
        
        try:
            response = requests.post(url, headers=headers, files=files, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if result.get("code") == 0:
                file_key = result["data"]["image_key"] if type == "image" else result["data"]["file_key"]
                logger.info(f"文件上传成功：{file_path} -> {file_key}")
                return file_key
            else:
                logger.error(f"文件上传失败：{result.get('msg')}")
                return None
        except Exception as e:
            logger.error(f"文件上传异常：{e}")
            return None
    
    def send_image(self, chat_id: str, image_path: str, reply_to: Optional[str] = None) -> Optional[str]:
        """发送图片消息"""
        image_key = self._upload_file(image_path, type="image")
        if not image_key:
            return None
        content = json.dumps({"image_key": image_key})
        return self.send_message(chat_id, content, msg_type="image", reply_to=reply_to)
    
    def send_audio(self, chat_id: str, audio_path: str, reply_to: Optional[str] = None) -> Optional[str]:
        """发送音频消息"""
        file_key = self._upload_file(audio_path, type="audio")
        if not file_key:
            return None
        content = json.dumps({"file_key": file_key})
        return self.send_message(chat_id, content, msg_type="audio", reply_to=reply_to)
    
    def send_file(self, chat_id: str, file_path: str, reply_to: Optional[str] = None) -> Optional[str]:
        """发送文件消息（通用）"""
        file_key = self._upload_file(file_path, type="file")
        if not file_key:
            return None
        content = json.dumps({"file_key": file_key})
        return self.send_message(chat_id, content, msg_type="file", reply_to=reply_to)
    
    def send_video(self, chat_id: str, video_path: str, reply_to: Optional[str] = None) -> Optional[str]:
        """发送视频消息"""
        file_key = self._upload_file(video_path, type="video")
        if not file_key:
            return None
        content = json.dumps({"file_key": file_key})
        return self.send_message(chat_id, content, msg_type="file", reply_to=reply_to)
