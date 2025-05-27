import os
from fastapi_mail import MessageSchema, MessageType
from fastapi import BackgroundTasks
from common.mail.mail_config import fm
from common.mail.s3_utils import get_template_from_s3
from jinja2 import Template

async def send_email(
    subject: str,
    recipients: list[str],
    template_key: str,
    template_body: dict,
    background_tasks: BackgroundTasks
):
    """
    Send an email using an HTML template stored in S3.
    """
    
    html = get_template_from_s3(
        bucket="tubewise-shared-assets",
        key=template_key
    )

    template = Template(html)
    html_rendered = template.render(**template_body)

    message = MessageSchema(
        subject=subject,
        recipients=recipients,
        body=html_rendered,
        subtype=MessageType.html
    )

    background_tasks.add_task(fm.send_message, message)


async def send_forgot_password_email(
    email: str,
    token: str,
    background_tasks: BackgroundTasks
):
    """
    Sends a forgot password email with reset URL.
    """
    reset_url = f"{os.getenv('FRONTEND_URL')}/reset-password?token={token}"
    
    await send_email(
        subject="Forgot password",
        recipients=[email],
        template_key="email-templates/forgot_password.html",
        template_body={"reset_url": reset_url},
        background_tasks=background_tasks
    )
