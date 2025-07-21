import time
import json
import logging
from typing import Dict, Any
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from src.logging_config import get_logger, log_request_info, log_response_info
from src.middleware.sns_alert import send_api_error_alert

logger = get_logger(__name__)

REQUEST_BODY_LIMIT = 1000
UUID_LENGTH = 36  # Standard UUID length
BODY_CONTENT_TRUNCATION_LENGTH = 200  # Length to truncate body content in logs

class LoggingMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for logging HTTP requests and responses
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.logger = logger
    
    async def dispatch(self, request: Request, call_next):
        # Record start time
        start_time = time.time()
        
        # Extract request information
        request_info = await self._extract_request_info(request)
        
        # Log the incoming request
        log_request_info(self.logger, request_info)
        
        # Process the request
        try:
            response = await call_next(request)
            
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Extract response information
            response_info = self._extract_response_info(response, process_time, request_info)
            
            # Log the response
            log_response_info(self.logger, response_info)
            
            return response
            
        except Exception as e:
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Log the error
            error_info = {
                'error_type': type(e).__name__,
                'error_message': str(e),
                'process_time': process_time,
                'request_path': str(request.url.path),
                'request_method': request.method,
                'client_ip': self._get_client_ip(request),
                'user_agent': request.headers.get('user-agent', ''),
            }
            
            self.logger.error("Request processing error", extra={'extra_fields': error_info}, exc_info=True)
            
            # Send structured alert for critical errors
            try:
                # Get request body for debugging (if available)
                request_body = None
                if hasattr(request, '_body'):
                    try:
                        request_body = request._body.decode('utf-8')[:REQUEST_BODY_LIMIT]  # Increased limit for POST data
                    except:
                        request_body = "[Unable to decode request body]"
                
                # Extract user and workspace context
                current_user_id = self._extract_user_id(request)
                workspace_id = self._extract_workspace_id(request)
                
                # Get all request parameters (URL params + POST body)
                request_parameters = self._extract_all_parameters(request, request_body)
                
                # Extract status code from HTTPException if available
                status_code = None
                if hasattr(e, 'status_code'):
                    status_code = e.status_code
                
                # Send detailed API error alert
                send_api_error_alert(
                    error_message=f"Unhandled exception: {str(e)}",
                    endpoint=str(request.url.path),
                    method=request.method,
                    status_code=status_code,
                    client_ip=self._get_client_ip(request),
                    user_agent=request.headers.get('user-agent', ''),
                    request_body=request_body,
                    error_details=f"Error Type: {type(e).__name__}, Processing Time: {process_time:.3f}s",
                    current_user_id=current_user_id,
                    workspace_id=workspace_id,
                    request_parameters=request_parameters
                )
            except Exception as alert_error:
                self.logger.error(f"Failed to send error alert: {alert_error}")
            
            raise
    
    async def _extract_request_info(self, request: Request) -> Dict[str, Any]:
        """
        Extract relevant information from the request
        """
        # Get request body if it's JSON
        body = None
        if request.headers.get('content-type') == 'application/json':
            try:
                body_bytes = await request.body()
                if body_bytes:
                    body = json.loads(body_bytes.decode('utf-8'))
            except Exception:
                body = "Unable to parse JSON body"
        
        # Get query parameters
        query_params = dict(request.query_params)
        
        # Get headers (excluding sensitive ones)
        headers = dict(request.headers)
        sensitive_headers = ['authorization', 'cookie', 'x-api-key']
        for header in sensitive_headers:
            if header in headers:
                headers[header] = '[REDACTED]'
        
        return {
            'request_id': self._generate_request_id(),
            'timestamp': time.time(),
            'method': request.method,
            'url': str(request.url),
            'path': request.url.path,
            'query_params': query_params,
            'headers': headers,
            'body': body,
            'client_ip': self._get_client_ip(request),
            'user_agent': request.headers.get('user-agent', ''),
            'content_type': request.headers.get('content-type', ''),
            'content_length': request.headers.get('content-length', ''),
        }
    
    def _extract_response_info(self, response: Response, process_time: float, request_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract relevant information from the response
        """
        return {
            'request_id': request_info.get('request_id'),
            'timestamp': time.time(),
            'status_code': response.status_code,
            'process_time': process_time,
            'response_headers': dict(response.headers),
            'content_type': response.headers.get('content-type', ''),
            'content_length': response.headers.get('content-length', ''),
            'request_path': request_info.get('path'),
            'request_method': request_info.get('method'),
            'client_ip': request_info.get('client_ip'),
        }
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Get the real client IP address, considering proxy headers
        """
        # Check for forwarded headers first
        forwarded_for = request.headers.get('x-forwarded-for')
        if forwarded_for:
            return forwarded_for.split(',')[0].strip()
        
        real_ip = request.headers.get('x-real-ip')
        if real_ip:
            return real_ip
        
        # Fall back to the direct client IP
        return request.client.host if request.client else 'unknown'
    
    def _generate_request_id(self) -> str:
        """
        Generate a unique request ID
        """
        import uuid
        return str(uuid.uuid4())
    
    def _extract_user_id(self, request: Request) -> str:
        """
        Extract user ID from JWT token or request context
        """
        try:
            # Try to get from Authorization header
            auth_header = request.headers.get('authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]  # Remove 'Bearer ' prefix
                
                # Basic JWT decode without verification (just for user ID)
                import base64
                import json
                
                # JWT has 3 parts separated by dots
                parts = token.split('.')
                if len(parts) == 3:
                    # Decode the payload (second part)
                    payload = parts[1]
                    # Add padding if needed
                    payload += '=' * (4 - len(payload) % 4)
                    decoded = base64.urlsafe_b64decode(payload)
                    user_data = json.loads(decoded)
                    return str(user_data.get('user_id', user_data.get('sub', 'N/A')))
            
            # Try to get from path parameters (e.g., /api/users/{user_id}/...)
            path = request.url.path
            path_parts = path.split('/')
            if 'users' in path_parts:
                user_index = path_parts.index('users')
                if user_index + 1 < len(path_parts):
                    potential_user_id = path_parts[user_index + 1]
                    # Check if it looks like a user ID (number or UUID)
                    if potential_user_id.isdigit() or len(potential_user_id) == UUID_LENGTH:
                        return potential_user_id
            
            return "N/A"
        except Exception:
            return "N/A"
    
    def _extract_workspace_id(self, request: Request) -> str:
        """
        Extract workspace ID from request path or parameters
        """
        try:
            # Try to get from query parameters
            workspace_id = request.query_params.get('workspace_id')
            if workspace_id:
                return str(workspace_id)
            
            # Try to get from path parameters (e.g., /api/workspaces/{workspace_id}/...)
            path = request.url.path
            path_parts = path.split('/')
            if 'workspaces' in path_parts:
                workspace_index = path_parts.index('workspaces')
                if workspace_index + 1 < len(path_parts):
                    potential_workspace_id = path_parts[workspace_index + 1]
                    # Check if it looks like a workspace ID (number or UUID)
                    if potential_workspace_id.isdigit() or len(potential_workspace_id) == UUID_LENGTH:
                        return potential_workspace_id
            
            # Try to get from request body if it's JSON
            if hasattr(request, '_body') and request.headers.get('content-type') == 'application/json':
                try:
                    body_bytes = request._body
                    if body_bytes:
                        body_data = json.loads(body_bytes.decode('utf-8'))
                        if isinstance(body_data, dict) and 'workspace_id' in body_data:
                            return str(body_data['workspace_id'])
                except:
                    pass
            
            return "N/A"
        except Exception:
            return "N/A"
    
    def _extract_all_parameters(self, request: Request, request_body: str = None) -> Dict[str, Any]:
        """
        Extract all request parameters (URL params, path params, and POST body)
        """
        try:
            parameters = {}
            
            # URL Query parameters
            query_params = dict(request.query_params)
            if query_params:
                parameters['url_params'] = query_params
            
            # Path parameters (extract meaningful ones)
            path_parts = request.url.path.split('/')
            path_params = {}
            for i, part in enumerate(path_parts):
                if part.isdigit() or (len(part) == UUID_LENGTH and '-' in part):  # Likely an ID (number or UUID)
                    if i > 0 and path_parts[i-1]:
                        param_name = f"{path_parts[i-1]}_id"
                        path_params[param_name] = part
            if path_params:
                parameters['path_params'] = path_params
            
            # POST/PUT body parameters
            if request_body and request_body != "[Unable to decode request body]":
                try:
                    if request.headers.get('content-type', '').startswith('application/json'):
                        body_data = json.loads(request_body)
                        if isinstance(body_data, dict):
                            # Filter sensitive data
                            safe_body = {}
                            sensitive_fields = ["password", "token", "key", "secret", "authorization", "auth"]
                            for key, value in body_data.items():
                                if any(sensitive in key.lower() for sensitive in sensitive_fields):
                                    safe_body[key] = "[REDACTED]"
                                else:
                                    safe_body[key] = value
                            parameters['body_params'] = safe_body
                        else:
                            parameters['body_params'] = body_data
                    else:
                        # For form data or other content types
                        parameters['body_content'] = request_body[:BODY_CONTENT_TRUNCATION_LENGTH ] + "..." if len(request_body) > BODY_CONTENT_TRUNCATION_LENGTH  else request_body
                except json.JSONDecodeError:
                    parameters['body_content'] = request_body[:BODY_CONTENT_TRUNCATION_LENGTH ] + "..." if len(request_body) > BODY_CONTENT_TRUNCATION_LENGTH  else request_body
            
            return parameters if parameters else {"message": "No parameters found"}
        except Exception as e:
            return {"error": f"Failed to extract parameters: {str(e)}"}


class ErrorLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware specifically for logging errors with detailed context
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.logger = logger
    
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as e:
            # Log detailed error information
            error_context = {
                'request_path': str(request.url.path),
                'request_method': request.method,
                'request_url': str(request.url),
                'client_ip': self._get_client_ip(request),
                'user_agent': request.headers.get('user-agent', ''),
                'headers': dict(request.headers),
                'query_params': dict(request.query_params),
            }
            
            # Remove sensitive information from headers
            sensitive_headers = ['authorization', 'cookie', 'x-api-key']
            for header in sensitive_headers:
                if header in error_context['headers']:
                    error_context['headers'][header] = '[REDACTED]'
            
            self.logger.error(
                f"Unhandled exception in {request.method} {request.url.path}",
                extra={'extra_fields': error_context},
                exc_info=True
            )
            
            # Send structured alert for unhandled exceptions
            try:
                # Extract user and workspace context
                current_user_id = self._extract_user_id(request)
                workspace_id = self._extract_workspace_id(request)
                
                # Get all request parameters
                request_parameters = self._extract_all_parameters(request, None)
                
                # Extract status code from HTTPException if available
                status_code = None
                if hasattr(e, 'status_code'):
                    status_code = e.status_code
                
                send_api_error_alert(
                    error_message=f"Unhandled exception: {str(e)}",
                    endpoint=str(request.url.path),
                    method=request.method,
                    status_code=status_code,
                    client_ip=error_context.get('client_ip'),
                    user_agent=error_context.get('user_agent'),
                    error_details=f"Exception Type: {type(e).__name__}",
                    current_user_id=current_user_id,
                    workspace_id=workspace_id,
                    request_parameters=request_parameters
                )
            except Exception as alert_error:
                self.logger.error(f"Failed to send unhandled exception alert: {alert_error}")
            
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Get the real client IP address, considering proxy headers
        """
        forwarded_for = request.headers.get('x-forwarded-for')
        if forwarded_for:
            return forwarded_for.split(',')[0].strip()
        
        real_ip = request.headers.get('x-real-ip')
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else 'unknown' 