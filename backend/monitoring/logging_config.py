"""
Structured logging configuration with correlation IDs for Mini SDL Platform.

This module provides:
- Structured JSON logging
- Correlation ID tracking across requests
- Context-aware logging
- Log level configuration
"""

import logging
import json
import sys
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from contextvars import ContextVar
from functools import wraps


# Context variable for correlation ID
correlation_id_var: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)


class CorrelationIdFilter(logging.Filter):
    """
    Logging filter that adds correlation ID to log records.
    """
    
    def filter(self, record: logging.LogRecord) -> bool:
        """
        Add correlation ID to the log record.
        
        Args:
            record: Log record to filter
            
        Returns:
            bool: Always True to allow the record through
        """
        record.correlation_id = correlation_id_var.get() or 'no-correlation-id'
        return True


class StructuredFormatter(logging.Formatter):
    """
    JSON formatter for structured logging.
    """
    
    def __init__(self, service_name: str = 'sdl-platform'):
        """
        Initialize the structured formatter.
        
        Args:
            service_name: Name of the service for logging context
        """
        super().__init__()
        self.service_name = service_name
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON.
        
        Args:
            record: Log record to format
            
        Returns:
            str: JSON-formatted log message
        """
        log_data = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'service': self.service_name,
            'correlation_id': getattr(record, 'correlation_id', 'no-correlation-id'),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__ if record.exc_info[0] else None,
                'message': str(record.exc_info[1]) if record.exc_info[1] else None,
                'traceback': self.formatException(record.exc_info) if record.exc_info else None
            }
        
        # Add extra fields if present
        if hasattr(record, 'extra_fields'):
            log_data['extra'] = record.extra_fields
        
        return json.dumps(log_data)


def setup_logging(
    service_name: str = 'sdl-platform',
    log_level: str = 'INFO',
    use_json: bool = True
) -> None:
    """
    Set up structured logging for the application.
    
    Args:
        service_name: Name of the service for logging context
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        use_json: Whether to use JSON formatting (True) or plain text (False)
    """
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    
    # Set formatter
    if use_json:
        formatter = StructuredFormatter(service_name=service_name)
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(correlation_id)s] - %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    
    # Add correlation ID filter
    correlation_filter = CorrelationIdFilter()
    console_handler.addFilter(correlation_filter)
    
    # Add handler to root logger
    root_logger.addHandler(console_handler)
    
    # Set specific log levels for noisy libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
    logging.getLogger('uvicorn.access').setLevel(logging.WARNING)


def get_correlation_id() -> str:
    """
    Get the current correlation ID or generate a new one.
    
    Returns:
        str: Correlation ID
    """
    correlation_id = correlation_id_var.get()
    if not correlation_id:
        correlation_id = str(uuid.uuid4())
        correlation_id_var.set(correlation_id)
    return correlation_id


def set_correlation_id(correlation_id: Optional[str] = None) -> str:
    """
    Set the correlation ID for the current context.
    
    Args:
        correlation_id: Correlation ID to set (generates new one if None)
        
    Returns:
        str: The correlation ID that was set
    """
    if not correlation_id:
        correlation_id = str(uuid.uuid4())
    correlation_id_var.set(correlation_id)
    return correlation_id


def clear_correlation_id() -> None:
    """
    Clear the correlation ID from the current context.
    """
    correlation_id_var.set(None)


def with_correlation_id(func):
    """
    Decorator to automatically manage correlation ID for a function.
    
    For async functions, generates a new correlation ID if one doesn't exist.
    """
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        # Check if correlation ID already exists
        existing_id = correlation_id_var.get()
        if not existing_id:
            # Generate new correlation ID
            set_correlation_id()
        
        try:
            return await func(*args, **kwargs)
        finally:
            # Only clear if we created it
            if not existing_id:
                clear_correlation_id()
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        # Check if correlation ID already exists
        existing_id = correlation_id_var.get()
        if not existing_id:
            # Generate new correlation ID
            set_correlation_id()
        
        try:
            return func(*args, **kwargs)
        finally:
            # Only clear if we created it
            if not existing_id:
                clear_correlation_id()
    
    # Return appropriate wrapper based on function type
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper


class StructuredLogger:
    """
    Wrapper for structured logging with extra context.
    """
    
    def __init__(self, name: str):
        """
        Initialize structured logger.
        
        Args:
            name: Logger name
        """
        self.logger = logging.getLogger(name)
    
    def _log(self, level: int, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """
        Log a message with extra fields.
        
        Args:
            level: Log level
            message: Log message
            extra_fields: Additional fields to include in the log
            **kwargs: Additional keyword arguments for logging
        """
        # Create a log record with extra fields
        if extra_fields:
            extra = {'extra_fields': extra_fields}
            self.logger.log(level, message, extra=extra, **kwargs)
        else:
            self.logger.log(level, message, **kwargs)
    
    def debug(self, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """Log debug message."""
        self._log(logging.DEBUG, message, extra_fields, **kwargs)
    
    def info(self, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """Log info message."""
        self._log(logging.INFO, message, extra_fields, **kwargs)
    
    def warning(self, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """Log warning message."""
        self._log(logging.WARNING, message, extra_fields, **kwargs)
    
    def error(self, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """Log error message."""
        self._log(logging.ERROR, message, extra_fields, **kwargs)
    
    def critical(self, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """Log critical message."""
        self._log(logging.CRITICAL, message, extra_fields, **kwargs)
    
    def exception(self, message: str, extra_fields: Optional[Dict[str, Any]] = None, **kwargs):
        """Log exception with traceback."""
        self._log(logging.ERROR, message, extra_fields, exc_info=True, **kwargs)


def get_logger(name: str) -> StructuredLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        StructuredLogger: Structured logger instance
    """
    return StructuredLogger(name)
