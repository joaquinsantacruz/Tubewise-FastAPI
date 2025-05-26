from fastapi_mail import MessageSchema, MessageType
from src.mail.mail_config import fm
from fastapi import BackgroundTasks
from typing import Union

async def send_email(
    subject: str,
    recipients: list[str],
    template_name: str,
    template_body: dict,
    background_tasks: BackgroundTasks
):
    message = MessageSchema(
        subject=subject,
        recipients=recipients,
        template_body=template_body,
        subtype=MessageType.html
    )
    background_tasks.add_task(fm.send_message, message, template_name=template_name)

async def send_forgot_password_email(
    email: str,
    token: str,
    background_tasks: BackgroundTasks
):
    url = f"https://tubewise.app/reset-password?token={token}"
    await send_email(
        subject="Recuperar contraseña",
        recipients=[email],
        template_name="forgot_password.html",
        template_body={"reset_url": url},
        background_tasks=background_tasks
    )
