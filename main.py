import sys
import asyncio
from PyQt6.QtWidgets import QApplication
from qasync import QEventLoop
from database.database import Database
from core.logger import LogManager
from core.adb_manager import ADBManager
from core.device_manager import DeviceManager
from core.task_scheduler import TaskScheduler
from ui.main_window import MainWindow
from loguru import logger

def handle_scheduled_task(task_row) -> bool:
    logger.info(f"Running task {task_row['name']} internally...")
    # Add automation engine trigger or shell executor script here
    return True

def main():
    # Setup Loguru logger files/stdout
    LogManager.setup()
    logger.info("Initializing PhoneFarm Android Automation Framework...")

    # Instantiating core managers
    db = Database("database/database.db")
    adb = ADBManager()
    dm = DeviceManager(adb)

    # Initialize Task Scheduler
    scheduler = TaskScheduler(db, handle_scheduled_task)
    scheduler.start()

    # PyQt6 Application startup utilizing QEventLoop for beautiful async/await integrations
    app = QApplication(sys.argv)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    with loop:
        win = MainWindow(db, adb, dm)
        win.show()
        
        # Keep async loops running
        try:
            loop.run_forever()
        except KeyboardInterrupt:
            pass
        finally:
            scheduler.stop()

if __name__ == "__main__":
    main()
