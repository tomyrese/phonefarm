import threading
import time
import asyncio
from typing import Dict, Any, List
from database.database import Database
from loguru import logger

class TaskScheduler:
    def __init__(self, db: Database, run_task_callback):
        self.db = db
        self.run_task_callback = run_task_callback
        self.is_running = False
        self.thread: Optional[threading.Thread] = None

    def start(self):
        self.is_running = True
        self.thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.thread.start()
        logger.info("Task scheduler thread started")

    def stop(self):
        self.is_running = False
        logger.info("Task scheduler thread stopped")

    def _scheduler_loop(self):
        while self.is_running:
            try:
                # Query database for tasks that are pending or need to be run
                tasks = self.db.query("SELECT * FROM tasks WHERE status = 'pending'")
                for t in tasks:
                    logger.info(f"Scheduler picked up task: {t['name']}")
                    # Update status to running
                    self.db.execute("UPDATE tasks SET status = 'running' WHERE id = ?", (t['id'],))
                    
                    # Execute task
                    success = self.run_task_callback(t)
                    
                    # Update task based on result
                    final_status = "completed" if success else "failed"
                    self.db.execute("UPDATE tasks SET status = ? WHERE id = ?", (final_status, t['id']))
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
            time.sleep(5.0)
