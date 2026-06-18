import uiautomator2 as u2
from typing import Optional, Any
from loguru import logger

class UIAutomatorManager:
    def __init__(self, serial: str):
        self.serial = serial
        self.d: Optional[u2.Device] = None

    def connect(self) -> bool:
        try:
            logger.info(f"Connecting to uiautomator2 on device {self.serial}...")
            self.d = u2.connect(self.serial)
            # Try a basic request to verify connectivity
            info = self.d.info
            logger.info(f"Successfully connected. Device info: {info.get('brand')} {info.get('model')}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect uiautomator2 on {self.serial}: {e}")
            self.d = None
            return bool(self.connect_fallback())

    def connect_fallback(self) -> Optional[u2.Device]:
        try:
            logger.info(f"Attempting fallback uiautomator2 connection on {self.serial}...")
            self.d = u2.connect_usb(self.serial)
            return self.d
        except Exception as e:
            logger.error(f"Fallback connection also failed: {e}")
            return None

    def is_connected(self) -> bool:
        if not self.d:
            return False
        try:
            self.d.info
            return True
        except Exception:
            return False

    def _ensure_device(self) -> u2.Device:
        if not self.d:
            if not self.connect():
                raise Exception("UIAutomator2 not connected")
        return self.d

    def dump_hierarchy(self) -> str:
        d = self._ensure_device()
        try:
            return d.dump_hierarchy()
        except Exception:
            logger.warning("ADB connection lost during dump. Retrying after reconnect...")
            self.connect()
            return self._ensure_device().dump_hierarchy()

    def click(self, x: int, y: int):
        d = self._ensure_device()
        try:
            d.click(x, y)
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e):
                raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e
            logger.warning("ADB connection lost during click. Retrying after reconnect...")
            self.connect()
            try:
                self._ensure_device().click(x, y)
            except Exception as e2:
                if "SecurityException" in str(e2) or "INJECT_EVENTS" in str(e2):
                    raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e2
                raise e2
        logger.info(f"Clicked coordinate ({x}, {y})")

    def swipe(self, fx: int, fy: int, tx: int, ty: int, duration: float = 0.5):
        d = self._ensure_device()
        try:
            d.swipe(fx, fy, tx, ty, duration)
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e):
                raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e
            logger.warning("ADB connection lost during swipe. Retrying after reconnect...")
            self.connect()
            try:
                self._ensure_device().swipe(fx, fy, tx, ty, duration)
            except Exception as e2:
                if "SecurityException" in str(e2) or "INJECT_EVENTS" in str(e2):
                    raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e2
                raise e2
        logger.info(f"Swiped from ({fx}, {fy}) to ({tx}, {ty})")

    def long_click(self, x: int, y: int, duration: float = 1.0):
        d = self._ensure_device()
        try:
            d.long_click(x, y, duration)
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e):
                raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e
            logger.warning("ADB connection lost during long_click. Retrying after reconnect...")
            self.connect()
            try:
                self._ensure_device().long_click(x, y, duration)
            except Exception as e2:
                if "SecurityException" in str(e2) or "INJECT_EVENTS" in str(e2):
                    raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e2
                raise e2
        logger.info(f"Long clicked coordinate ({x}, {y}) for {duration}s")

    def send_text(self, text: str):
        d = self._ensure_device()
        try:
            d.send_keys(text)
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e):
                raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e
            logger.warning("ADB connection lost during send_keys. Retrying after reconnect...")
            self.connect()
            try:
                self._ensure_device().send_keys(text)
            except Exception as e2:
                if "SecurityException" in str(e2) or "INJECT_EVENTS" in str(e2):
                    raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e2
                raise e2
        logger.info(f"Sent text keys: {text}")

    def clear_text(self):
        d = self._ensure_device()
        try:
            d.clear_text()
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e):
                raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e
            logger.warning("ADB connection lost during clear_text. Retrying after reconnect...")
            self.connect()
            try:
                self._ensure_device().clear_text()
            except Exception as e2:
                if "SecurityException" in str(e2) or "INJECT_EVENTS" in str(e2):
                    raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e2
                raise e2
        logger.info("Cleared text")

    def press(self, key: str):
        d = self._ensure_device()
        try:
            d.press(key)
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e):
                raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e
            logger.warning("ADB connection lost during press. Retrying after reconnect...")
            self.connect()
            try:
                self._ensure_device().press(key)
            except Exception as e2:
                if "SecurityException" in str(e2) or "INJECT_EVENTS" in str(e2):
                    raise PermissionError(f"SecurityException: Device {self.serial} requires INJECT_EVENTS permission.") from e2
                raise e2
        logger.info(f"Pressed physical/virtual key: {key}")

    def screenshot(self) -> Any:
        d = self._ensure_device()
        try:
            return d.screenshot(format="opencv")
        except Exception:
            logger.warning("ADB connection lost during screenshot. Retrying after reconnect...")
            self.connect()
            return self._ensure_device().screenshot(format="opencv")
