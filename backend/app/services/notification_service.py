from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import httpx
import hashlib
import hmac
import base64
import time

from app.models.notification import Notification, NotificationStatus, NotificationType
from app.config import settings


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def send_notification(
        self,
        notification: Notification
    ) -> bool:
        try:
            if notification.notification_type == NotificationType.EMAIL.value:
                success = await self.send_email(
                    to_email=notification.recipient,
                    subject=notification.subject or "PyFlow 通知",
                    content=notification.content,
                    content_type=notification.content_type
                )
            elif notification.notification_type == NotificationType.DINGTALK.value:
                success = await self.send_dingtalk(
                    webhook=notification.recipient,
                    message=notification.content
                )
            elif notification.notification_type == NotificationType.WECHAT.value:
                success = await self.send_wechat(
                    webhook=notification.recipient,
                    message=notification.content
                )
            else:
                notification.error_message = f"不支持的通知类型: {notification.notification_type}"
                notification.status = NotificationStatus.FAILED.value
                await self.db.commit()
                return False
            
            if success:
                notification.status = NotificationStatus.SENT.value
                notification.sent_at = datetime.utcnow()
            else:
                notification.retry_count += 1
                if notification.retry_count >= notification.max_retries:
                    notification.status = NotificationStatus.FAILED.value
                    notification.error_message = "重试次数已达上限"
            
            await self.db.commit()
            return success
            
        except Exception as e:
            notification.error_message = str(e)
            notification.retry_count += 1
            if notification.retry_count >= notification.max_retries:
                notification.status = NotificationStatus.FAILED.value
            await self.db.commit()
            return False
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        content: str,
        content_type: str = "text"
    ) -> bool:
        if not settings.SMTP_HOST:
            raise ValueError("SMTP 配置未设置")
        
        msg = MIMEMultipart()
        msg['From'] = settings.SMTP_FROM or settings.SMTP_USER
        msg['To'] = to_email
        msg['Subject'] = subject
        
        mime_type = 'html' if content_type == 'html' else 'plain'
        msg.attach(MIMEText(content, mime_type, 'utf-8'))
        
        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                if settings.SMTP_PORT in (587, 465):
                    server.starttls()
                
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                
                server.send_message(msg)
            
            return True
        except Exception as e:
            raise Exception(f"发送邮件失败: {str(e)}")
    
    async def send_dingtalk(
        self,
        webhook: str,
        message: str,
        secret: Optional[str] = None
    ) -> bool:
        url = webhook or settings.DINGTALK_WEBHOOK
        
        if not url:
            raise ValueError("钉钉 Webhook 未配置")
        
        timestamp = str(round(time.time() * 1000))
        sign = ""
        
        use_secret = secret or settings.DINGTALK_SECRET
        if use_secret:
            string_to_sign = f"{timestamp}\n{use_secret}"
            hmac_code = hmac.new(
                use_secret.encode('utf-8'),
                string_to_sign.encode('utf-8'),
                digestmod=hashlib.sha256
            ).digest()
            sign = base64.b64encode(hmac_code).decode('utf-8')
        
        params = {}
        if use_secret:
            params = {"timestamp": timestamp, "sign": sign}
        
        data = {
            "msgtype": "text",
            "text": {
                "content": message
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, params=params, json=data)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("errcode") == 0:
                    return True
                else:
                    raise Exception(f"钉钉发送失败: {result.get('errmsg')}")
            else:
                raise Exception(f"钉钉请求失败: HTTP {response.status_code}")
    
    async def send_wechat(
        self,
        webhook: str,
        message: str
    ) -> bool:
        url = webhook or settings.WECHAT_WEBHOOK
        
        if not url:
            raise ValueError("企业微信 Webhook 未配置")
        
        data = {
            "msgtype": "text",
            "text": {
                "content": message
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=data)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("errcode") == 0:
                    return True
                else:
                    raise Exception(f"企业微信发送失败: {result.get('errmsg')}")
            else:
                raise Exception(f"企业微信请求失败: HTTP {response.status_code}")
    
    async def create_task_failed_notification(
        self,
        task_run_id: int,
        task_name: str,
        error_message: str,
        notification_types: Optional[List[str]] = None
    ) -> List[Notification]:
        notifications = []
        
        if not notification_types:
            notification_types = []
            if settings.SMTP_HOST:
                notification_types.append(NotificationType.EMAIL.value)
            if settings.DINGTALK_WEBHOOK:
                notification_types.append(NotificationType.DINGTALK.value)
            if settings.WECHAT_WEBHOOK:
                notification_types.append(NotificationType.WECHAT.value)
        
        message = f"任务执行失败通知\n\n"
        message += f"任务名称: {task_name}\n"
        message += f"执行时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}\n"
        message += f"错误信息: {error_message}\n"
        
        for notif_type in notification_types:
            recipient = ""
            if notif_type == NotificationType.EMAIL.value:
                recipient = settings.SMTP_FROM or settings.SMTP_USER
                subject = f"[PyFlow 告警] 任务 '{task_name}' 执行失败"
            elif notif_type == NotificationType.DINGTALK.value:
                recipient = settings.DINGTALK_WEBHOOK or ""
                subject = None
            elif notif_type == NotificationType.WECHAT.value:
                recipient = settings.WECHAT_WEBHOOK or ""
                subject = None
            else:
                continue
            
            if not recipient:
                continue
            
            notification = Notification(
                notification_type=notif_type,
                status=NotificationStatus.PENDING.value,
                recipient=recipient,
                subject=subject,
                content=message,
                task_run_id=task_run_id,
                task_name=task_name
            )
            self.db.add(notification)
            notifications.append(notification)
        
        await self.db.commit()
        
        return notifications
    
    async def send_pending_notifications(self) -> int:
        from datetime import datetime
        
        query = select(Notification).where(
            Notification.status == NotificationStatus.PENDING.value,
            (Notification.scheduled_at == None) | (Notification.scheduled_at <= datetime.utcnow())
        )
        
        result = await self.db.execute(query)
        notifications = result.scalars().all()
        
        success_count = 0
        for notification in notifications:
            success = await self.send_notification(notification)
            if success:
                success_count += 1
        
        return success_count
