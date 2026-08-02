"""
Structured logging module for the REST API

Provides JSON-formatted logging with request ID tracking
for better log aggregation and monitoring.
"""

import logging
import json
import sys
import uuid
from datetime import datetime
from contextvars import ContextVar

# Context variable for request ID tracking
request_id_var: ContextVar[str] = ContextVar('request_id', default='')


class JSONFormatter(logging.Formatter):
    """
    Custom JSON formatter that outputs log records as JSON objects.
    Makes logs machine-parseable and suitable for log aggregation tools.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }

        # Add request ID if available
        try:
            request_id = request_id_var.get()
            if request_id:
                log_entry['request_id'] = request_id
        except LookupError:
            pass

        # Add exception info if present
        if record.exc_info and record.exc_info[0]:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
            }

        # Add extra fields from record
        for key, value in record.__dict__.items():
            if key not in ('args', 'asctime', 'created', 'exc_info', 'exc_text',
                           'filename', 'funcName', 'id', 'levelname', 'levelno',
                           'lineno', 'module', 'msecs', 'message', 'msg',
                           'name', 'pathname', 'process', 'processName',
                           'relativeCreated', 'stack_info', 'thread', 'threadName'):
                log_entry[key] = value

        return json.dumps(log_entry, default=str)


def setup_logger(name: str = 'seismo_api', level: int = logging.INFO) -> logging.Logger:
    """
    Set up a structured logger with JSON formatting.

    Args:
        name: Logger name
        level: Logging level

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Console handler with JSON formatting
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)

    return logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Get a logger instance. If name is None, returns the root API logger.

    Args:
        name: Optional logger name (e.g., 'seismo_api.database')

    Returns:
        Logger instance
    """
    return logging.getLogger(name or 'seismo_api')