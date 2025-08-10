import logging
import logging.handlers
import os
from pathlib import Path
from ..config.settings import get_settings


def setup_logging():
    """Set up logging configuration for the trading signals system."""
    settings = get_settings()
    log_config = settings.logging_config
    
    # Create logs directory
    log_dir = Path(settings.data_path) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # File handler with rotation
    log_file_path = log_dir / log_config.log_file
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_file_path,
        maxBytes=log_config.max_file_size_mb * 1024 * 1024,
        backupCount=log_config.backup_count
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, settings.log_level.upper()))
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # Create logger for trading signals
    trading_logger = logging.getLogger('trading_signals')
    trading_logger.info(f"Logging initialized. Log file: {log_file_path}")
    
    return trading_logger


def get_logger(name: str = None) -> logging.Logger:
    """Get a logger instance for the specified module."""
    if name is None:
        name = 'trading_signals'
    return logging.getLogger(name)