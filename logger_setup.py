# logger_setup.py - 日誌系統
import logging
import os
from datetime import datetime
from config import LOG_DIR, LOG_LEVEL


def setup_logger(name: str = "GameAgent") -> logging.Logger:
    """建立統一的日誌系統"""
    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    # 避免重複 handler
    if logger.handlers:
        return logger

    # Console handler（帶顏色）
    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG)
    console_fmt = logging.Formatter(
        "\033[90m%(asctime)s\033[0m │ %(levelname)-7s │ %(message)s",
        datefmt="%H:%M:%S",
    )
    console.setFormatter(console_fmt)
    logger.addHandler(console)

    # File handler
    log_file = os.path.join(
        LOG_DIR, f"agent_{datetime.now():%Y%m%d_%H%M%S}.log"
    )
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(module)s | %(message)s"
    )
    file_handler.setFormatter(file_fmt)
    logger.addHandler(file_handler)

    logger.info(f"日誌檔案: {log_file}")
    return logger
