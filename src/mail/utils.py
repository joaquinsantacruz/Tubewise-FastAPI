from fastapi_mail import MessageSchema, MessageType
from src.mail.mail_config import fm
from fastapi import BackgroundTasks


async def send_email(
    subject: str,
    recipients: list[str],
    template_name: str,
    template_body: dict,
    background_tasks: BackgroundTasks
):
    """
    Send an email using a specified HTML template.

    Args:
        subject (str): The subject line of the email.
        recipients (list[str]): A list of recipient email addresses.
        template_name (str): The name of the HTML template file (e.g. 'forgot_password.html').
        template_body (dict): A dictionary of variables to render into the template.
        background_tasks (BackgroundTasks): FastAPI background task handler to send the email asynchronously.

    Returns:
        None
    """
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
    """
    Sends a password reset email to the specified user.

    Args:
        email (str): The recipient's email address.
        token (str): A secure token used to verify the password reset request.
        background_tasks (BackgroundTasks): FastAPI background task handler to send the email asynchronously.

    Returns:
        None
    """
    url = f"https://tubewise.app/reset-password?token={token}"
    await send_email(
        subject="Forgot password",
        recipients=[email],
        template_name="forgot_password.html",
        template_body={"reset_url": url},
        background_tasks=background_tasks
    )
