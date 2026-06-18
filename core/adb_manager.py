import subprocess
import shutil
from typing import List, Dict, Any, Optional
from loguru import logger

class ADBManager:
    def __init__(self, adb_path: str = "adb"):
        self.adb_path = adb_path if shutil.which(adb_path) else "adb"
        self.properties_cache = {}

    def run_cmd(self, args: List[str], timeout: float = 10.0) -> subprocess.CompletedProcess:
        cmd = [self.adb_path] + args
        try:
            return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            logger.error(f"ADB command timed out: {' '.join(cmd)}")
            raise e

    def is_adb_available(self) -> bool:
        return shutil.which(self.adb_path) is not None

    def get_devices(self) -> List[str]:
        try:
            res = self.run_cmd(["devices"])
            devices = []
            for line in res.stdout.splitlines()[1:]:
                if not line.strip():
                    continue
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "device":
                    devices.append(parts[0])
            return devices
        except Exception as e:
            logger.error(f"Error listing ADB devices: {e}")
            return []

    def get_device_properties(self, serial: str) -> Dict[str, str]:
        if serial in self.properties_cache:
            props = self.properties_cache[serial].copy()
            try:
                res_batt = self.run_cmd(["-s", serial, "shell", "dumpsys", "battery"])
                battery_level = 100
                for line in res_batt.stdout.splitlines():
                    if "level:" in line:
                        try:
                            battery_level = int(line.split("level:")[1].strip())
                        except ValueError:
                            pass
                props["battery"] = str(battery_level)
            except Exception as e:
                logger.error(f"Error fetching battery for {serial}: {e}")
            return props

        props = {}
        try:
            # Model & Version (First-time fetch)
            res_model = self.run_cmd(["-s", serial, "shell", "getprop", "ro.product.model"])
            res_ver = self.run_cmd(["-s", serial, "shell", "getprop", "ro.build.version.release"])
            res_brand = self.run_cmd(["-s", serial, "shell", "getprop", "ro.product.brand"])
            res_cpu = self.run_cmd(["-s", serial, "shell", "getprop", "ro.product.cpu.abi"])
            
            props["model"] = res_model.stdout.strip() or "Unknown"
            props["version"] = res_ver.stdout.strip() or "Unknown"
            props["brand"] = res_brand.stdout.strip() or "Unknown"
            props["cpu"] = res_cpu.stdout.strip() or "Unknown"
            
            # Resolution
            res_wm = self.run_cmd(["-s", serial, "shell", "wm", "size"])
            if "Physical size:" in res_wm.stdout:
                props["resolution"] = res_wm.stdout.split("Physical size:")[1].strip()
            else:
                props["resolution"] = "Unknown"
                
            # Battery
            res_batt = self.run_cmd(["-s", serial, "shell", "dumpsys", "battery"])
            battery_level = 100
            for line in res_batt.stdout.splitlines():
                if "level:" in line:
                    try:
                        battery_level = int(line.split("level:")[1].strip())
                    except ValueError:
                        pass
            props["battery"] = str(battery_level)
            
            # Cache the static properties
            self.properties_cache[serial] = props.copy()
            
        except Exception as e:
            logger.error(f"Error fetching device properties for {serial}: {e}")
        return props

    def kill_server(self):
        self.run_cmd(["kill-server"])
        logger.info("ADB server killed")

    def start_server(self):
        self.run_cmd(["start-server"])
        logger.info("ADB server started")
