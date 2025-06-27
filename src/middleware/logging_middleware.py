import time
import json
import logging
from typing import Dict, Any
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from src.logging_config import get_logger, log_request_info, log_response_info

logger = get_logger(__name__)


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