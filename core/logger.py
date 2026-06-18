import sys
import os
from loguru import logger

class LogManager:
    _listeners = []

    @classmethod
    def setup(cls, log_dir: str = "logs"):
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "app.log")
        
        # Reconfigure sys.stdout to handle UTF-8 printing safely on Windows
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except AttributeError:
            pass

        logger.remove()
        logger.add(sys.stdout, format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level:8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>", enqueue=True)
        logger.add(log_file, rotation="10 MB", retention="7 days", encoding="utf-8", format="{time:YYYY-MM-DD HH:mm:ss} | {level:8} | {name}:{line} - {message}")
        
        # Add custom sink to pipe logs to UI
        logger.add(cls._custom_sink, format="{time:YYYY-MM-DD HH:mm:ss} | {level:8} | {message}", enqueue=True)

    @classmethod
    def register_listener(cls, callback):
        if callback not in cls._listeners:
            cls._listeners.append(callback)

    @classmethod
    def unregister_listener(cls, callback):
        if callback in cls._listeners:
            cls._listeners.remove(callback)

    @classmethod
    def _custom_sink(cls, message):
        record = message.record
        formatted_message = f"{record['time'].strftime('%Y-%m-%d %H:%M:%S')} | {record['level'].name} | {record['message']}"
        for listener in cls._listeners:
            try:
                listener(formatted_message, record['level'].name)
            except Exception:
                pass
