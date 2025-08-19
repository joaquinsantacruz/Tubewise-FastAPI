import json
import os
from datetime import datetime, timezone
from typing import Any, Dict

import boto3

REQUEST_BODY_LIMIT = 1000

def send_sns_alert(
    message: str, 
    alert_type: str = "General Alert",
    api_endpoint: str = None,
    severity: str = "Medium",
    additional_context: Dict[str, Any] = None
):
    """
    Send a structured SNS alert with detailed information for better debugging
    
    Args:
        message: The main alert message
        alert_type: Type of alert (e.g., "API Error", "Database Error", "Authentication Error")
        api_endpoint: The API endpoint that triggered the alert
        severity: Alert severity (Low, Medium, High, Critical)
        additional_context: Additional context information for debugging
    """
    sns_client = boto3.client(
        "sns",
        region_name=os.getenv("AWS_REGION", "us-east-2"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
    )

    topic_arn = os.getenv("TOPIC_ARN")
    
    # Structure the alert data
    alert_data = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "alert_type": alert_type,
        "message": message,
        "api_endpoint": api_endpoint,
        "severity": severity,
        "environment": os.getenv("ENV"),
        "service": "tubewise-fastapi-backend"
    }
    
    # Add additional context if provided
    if additional_context:
        alert_data.update(additional_context)

    response = sns_client.publish(
        TopicArn=topic_arn,
        Message=json.dumps(alert_data),
        Subject=f"[{severity}] {alert_type} - Tubewise Backend"
    )

    return response

def send_api_error_alert(
    error_message: str,
    endpoint: str,
    method: str,
    status_code: int = None,
    client_ip: str = None,
    user_agent: str = None,
    request_body: str = None,
    error_details: str = None,
    current_user_id: str = None,
    workspace_id: str = None,
    request_parameters: Dict[str, Any] = None
):
    """
    Send a specific API error alert with comprehensive debugging information
    """
    additional_context = {
        "request_method": method,
        "request_path": endpoint,
        "status_code": status_code,
        "client_ip": client_ip,
        "user_agent": user_agent,
        "error_details": error_details,
        "current_user_id": current_user_id,
        "workspace_id": workspace_id,
        "request_parameters": request_parameters
    }
    
    # Add request body if it's not too large and doesn't contain sensitive data
    if request_body and len(str(request_body)) < REQUEST_BODY_LIMIT:
        # Remove potential sensitive information
        safe_body = str(request_body)
        sensitive_fields = ["password", "token", "key", "secret", "authorization"]
        for field in sensitive_fields:
            if field in safe_body.lower():
                safe_body = "[Request body contains sensitive information - redacted]"
                break
        additional_context["request_body"] = safe_body
    
    # Determine severity based on status code
    severity = "Medium"
    if status_code:
        if status_code >= 500:
            severity = "High"
        elif status_code >= 400:
            severity = "Medium"
        else:
            severity = "Low"
    
    return send_sns_alert(
        message=error_message,
        alert_type=f"API Error - {method} {endpoint}",
        api_endpoint=endpoint,
        severity=severity,
        additional_context=additional_context
    )