from typing import List, Dict, Any, Optional
from core.adb_manager import ADBManager
from loguru import logger

class DeviceManager:
    def __init__(self, adb_manager: ADBManager):
        self.adb_manager = adb_manager
        self.active_devices: Dict[str, Dict[str, Any]] = {}

    def scan_devices(self) -> List[Dict[str, Any]]:
        serials = self.adb_manager.get_devices()
        scanned = []
        for s in serials:
            props = self.adb_manager.get_device_properties(s)
            device_info = {
                "serial": s,
                "name": f"{props.get('brand', 'Android')} {props.get('model', 'Device')}",
                "model": props.get("model", "Unknown"),
                "android_version": props.get("version", "Unknown"),
                "resolution": props.get("resolution", "Unknown"),
                "battery_level": int(props.get("battery", "100")),
                "cpu": props.get("cpu", "Unknown"),
                "status": "connected"
            }
            self.active_devices[s] = device_info
            scanned.append(device_info)
        
        # Clean up stale devices
        stale = [s for s in self.active_devices if s not in serials]
        for s in stale:
            del self.active_devices[s]
            
        return scanned

    def get_device(self, serial: str) -> Optional[Dict[str, Any]]:
        return self.active_devices.get(serial)
