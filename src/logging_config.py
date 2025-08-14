import json
import logging
import os
from datetime import datetime
from typing import Any, Dict

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

class CloudWatchHandler(logging.Handler):
    """
    Custom logging handler for AWS CloudWatch Logs
    """
    
    def __init__(self, log_group_name: str, log_stream_name: str = None, region_name: str = None):
        super().__init__()
        self.log_group_name = log_group_name
        self.log_stream_name = log_stream_name or f"app-{datetime.now().strftime('%Y-%m-%d')}"
        self.region_name = region_name or os.getenv('AWS_REGION', 'us-east-2')
        
        # Initialize CloudWatch Logs client
        try:
            self.client = boto3.client(
                'logs',
                region_name=self.region_name,
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
            )
        except Exception as e:
            self.client = None
        
        # Ensure log group exists
        self._ensure_log_group_exists()
        
        # Initialize sequence token for log stream
        self.sequence_token = None
        self._ensure_log_stream_exists()
    
    def _ensure_log_group_exists(self):
        """Ensure the CloudWatch log group exists"""
        if not self.client:
            return
            
        try:
            self.client.describe_log_groups(logGroupNamePrefix=self.log_group_name)
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceNotFoundException':
                try:
                    self.client.create_log_group(logGroupName=self.log_group_name)
                except ClientError as create_error:
                    print(f"Failed to create log group: {create_error}")
    
    def _ensure_log_stream_exists(self):
        """Ensure the CloudWatch log stream exists"""
        if not self.client:
            return
            
        try:
            # Check if log stream exists
            response = self.client.describe_log_streams(
                logGroupName=self.log_group_name,
                logStreamNamePrefix=self.log_stream_name
            )
            
            # Check if our specific log stream exists
            stream_exists = False
            for stream in response.get('logStreams', []):
                if stream['logStreamName'] == self.log_stream_name:
                    stream_exists = True
                    # Get the sequence token if it exists
                    if 'uploadSequenceToken' in stream:
                        self.sequence_token = stream['uploadSequenceToken']
                    break
            
            if not stream_exists:
                # Create the log stream
                try:
                    self.client.create_log_stream(
                        logGroupName=self.log_group_name,
                        logStreamName=self.log_stream_name
                    )
                    self.sequence_token = None  # New stream has no sequence token
                except ClientError as create_error:
                    if create_error.response['Error']['Code'] == 'ResourceAlreadyExistsException':
                        pass
                    else:
                        print(f"Failed to create log stream: {create_error}")
                
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceNotFoundException':
                pass
            else:
                print(f"Error checking log stream: {e}")
        except Exception as e:
            print(f"Unexpected error in log stream setup: {e}")
    
    def _force_create_log_stream(self):
        """Force create the log stream, ignoring if it already exists"""
        if not self.client:
            return False
            
        try:
            self.client.create_log_stream(
                logGroupName=self.log_group_name,
                logStreamName=self.log_stream_name
            )
            self.sequence_token = None
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceAlreadyExistsException':
                return True
            else:
                print(f"Failed to force create log stream: {e}")
                return False
        except Exception as e:
            print(f"Unexpected error force creating log stream: {e}")
            return False
    
    def emit(self, record):
        """Emit a log record to CloudWatch"""
        if not self.client:
            return
            
        try:
            # Format the log message
            log_entry = self.format(record)
            
            # Create the log event
            log_event = {
                'timestamp': int(record.created * 1000),  # CloudWatch expects milliseconds
                'message': log_entry
            }
            
            # Prepare parameters for put_log_events
            params = {
                'logGroupName': self.log_group_name,
                'logStreamName': self.log_stream_name,
                'logEvents': [log_event]
            }
            
            # Add sequence token if we have one
            if self.sequence_token:
                params['sequenceToken'] = self.sequence_token
            
            # Send to CloudWatch
            response = self.client.put_log_events(**params)
            
            # Update sequence token for next call
            if 'nextSequenceToken' in response:
                self.sequence_token = response['nextSequenceToken']
                
        except ClientError as e:
            if e.response['Error']['Code'] == 'InvalidSequenceTokenException':
                # Get the expected sequence token and retry
                try:
                    streams = self.client.describe_log_streams(
                        logGroupName=self.log_group_name,
                        logStreamNamePrefix=self.log_stream_name
                    )
                    if streams['logStreams']:
                        for stream in streams['logStreams']:
                            if stream['logStreamName'] == self.log_stream_name:
                                self.sequence_token = stream.get('uploadSequenceToken')
                                break
                        # Retry the emit
                        self.emit(record)
                    else:
                        print(f"No log streams found for {self.log_stream_name}")
                except Exception as retry_error:
                    print(f"Failed to retry log emission: {retry_error}")
            elif e.response['Error']['Code'] == 'ResourceNotFoundException':
                try:
                    if self._force_create_log_stream():
                        # Retry the emit after creating the stream
                        self.emit(record)
                except Exception as create_error:
                    print(f"Failed to create log stream: {create_error}")
            else:
                print(f"CloudWatch logging error: {e}")
        except Exception as e:
            print(f"Unexpected error in CloudWatch logging: {e}")


class JSONFormatter(logging.Formatter):
    """
    Custom JSON formatter for structured logging
    """
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)
        
        return json.dumps(log_entry)


def setup_logging(
    log_level: str = "INFO",
    log_group_name: str = None,
    enable_cloudwatch: bool = True,
    enable_console: bool = True,
    enable_logging: bool = None
) -> logging.Logger:
    """
    Setup logging configuration with CloudWatch and console handlers
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_group_name: CloudWatch log group name
        enable_cloudwatch: Whether to enable CloudWatch logging
        enable_console: Whether to enable console logging
        enable_logging: Whether to enable logging at all (overrides other settings)
    
    Returns:
        Configured logger instance
    """
    
    # Check if logging is enabled via environment variable
    if enable_logging is None:
        enable_logging = os.getenv('ENABLE_LOGGING', 'true').lower() == 'true'
    
    # If logging is disabled, set up minimal logging
    if not enable_logging:
        logger = logging.getLogger()
        logger.setLevel(logging.WARNING)
        logger.handlers.clear()
        # Add a null handler to suppress all logs
        logger.addHandler(logging.NullHandler())
        return logger
    
    # Get log group name from environment or use default
    if not log_group_name:
        log_group_name = os.getenv('CLOUDWATCH_LOG_GROUP', '/tubewise/fastapi-backend')
    
    # Create root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    json_formatter = JSONFormatter()
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Add CloudWatch handler if enabled
    if enable_cloudwatch:
        try:
            cloudwatch_handler = CloudWatchHandler(log_group_name)
            cloudwatch_handler.setFormatter(json_formatter)
            cloudwatch_handler.setLevel(getattr(logging, log_level.upper()))
            logger.addHandler(cloudwatch_handler)
        except Exception as e:
            print(f"Failed to setup CloudWatch logging: {e}")
    
    # Add console handler if enabled
    if enable_console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name
    
    Args:
        name: Logger name (usually __name__)
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


def log_request_info(logger: logging.Logger, request_info: Dict[str, Any]):
    """
    Log request information in a structured format
    
    Args:
        logger: Logger instance
        request_info: Dictionary containing request information
    """
    logger.info("API Request", extra={'extra_fields': request_info})


def log_response_info(logger: logging.Logger, response_info: Dict[str, Any]):
    """
    Log response information in a structured format
    
    Args:
        logger: Logger instance
        response_info: Dictionary containing response information
    """
    logger.info("API Response", extra={'extra_fields': response_info})


def log_error(logger: logging.Logger, error: Exception, context: Dict[str, Any] = None):
    """
    Log error information in a structured format
    
    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Additional context information
    """
    error_info = {
        'error_type': type(error).__name__,
        'error_message': str(error),
        'error_traceback': getattr(error, '__traceback__', None)
    }
    
    if context:
        error_info.update(context)
    
    logger.error("Application Error", extra={'extra_fields': error_info}, exc_info=True) 