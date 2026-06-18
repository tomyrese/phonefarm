import asyncio
import time
from typing import List, Dict, Any
from core.action_executor import ActionExecutor
from loguru import logger

class AutomationEngine:
    def __init__(self, executor: ActionExecutor):
        self.executor = executor
        self.is_running = False

    async def run_workflow(self, steps: List[Dict[str, Any]], status_callback=None) -> bool:
        self.is_running = True
        logger.info("Starting automation workflow...")
        idx = 0
        try:
            for idx, step in enumerate(steps):
                if not self.is_running:
                    logger.info("Workflow execution stopped by user")
                    break
                
                step_type = step.get("type", "")
                name = step.get("name", f"Step {idx + 1}")
                logger.info(f"Executing step {idx + 1}/{len(steps)}: {name} ({step_type})")
                if status_callback:
                    status_callback(step.get("_orig_idx", idx), "running")
                
                success = True
                if step_type == "click":
                    selector = step.get("selector", {})
                    success = await asyncio.to_thread(self.executor.find_and_act, selector, "click", timeout=step.get("timeout", 15.0))
                elif step_type == "click_coordinate":
                    x = step.get("x", 0)
                    y = step.get("y", 0)
                    await asyncio.to_thread(self.executor.driver.click, x, y)
                    success = True
                elif step_type == "input":
                    selector = step.get("selector", {})
                    value = step.get("value", "")
                    
                    # File-based input text resolver
                    import os
                    if value.endswith(".txt") and os.path.exists(value):
                        try:
                            with open(value, "r", encoding="utf-8") as f:
                                resolved_val = f.read().strip()
                            logger.info(f"Loaded input text dynamically from file: {value}")
                        except Exception as file_err:
                            logger.error(f"Error reading input file: {file_err}")
                            resolved_val = value
                    else:
                        resolved_val = value
                        
                    success = await asyncio.to_thread(self.executor.find_and_act, selector, "input", action_val=resolved_val, timeout=step.get("timeout", 15.0))
                elif step_type == "swipe":
                    params = {
                        "fx": step.get("fx", 0), "fy": step.get("fy", 0),
                        "tx": step.get("tx", 0), "ty": step.get("ty", 0),
                        "duration": step.get("duration", 0.5)
                    }
                    await asyncio.to_thread(self.executor.execute_global, "swipe", params)
                elif step_type == "delay":
                    await asyncio.sleep(float(step.get("seconds", 1.0)))
                elif step_type == "press":
                    key = step.get("key", "back")
                    await asyncio.to_thread(self.executor.execute_global, f"press_{key}")
                elif step_type == "hide_keyboard":
                    await asyncio.to_thread(self.executor.hide_keyboard)
                    success = True
                elif step_type == "fast_scroll":
                    direction = step.get("direction", "up")
                    await asyncio.to_thread(self.executor.execute_global, f"swipe_{direction}")
                    success = True
                elif step_type == "open_link":
                    url = step.get("url", "")
                    await asyncio.to_thread(self.executor.execute_global, "open_link", {"url": url})
                    success = True
                elif step_type == "ai_comment":
                    post_desc = await asyncio.to_thread(self.executor.get_post_description)
                    if not post_desc:
                        logger.warning(f"[{self.executor.driver.serial}] Post description is empty. Using fallback text.")
                        post_desc = "Bài viết hay quá!"
                    
                    comment_text = await asyncio.to_thread(self.executor.generate_ai_comment, post_desc)
                    if not comment_text:
                        logger.error(f"[{self.executor.driver.serial}] AI comment generation failed. Skipping comment step.")
                        success = False
                    else:
                        success = await asyncio.to_thread(
                            self.executor.find_and_act, 
                            {"text": "Bình luận|Comment|Write a comment...|Viết bình luận..."}, 
                            "click", 
                            timeout=15.0
                        )
                        if success:
                            await asyncio.sleep(2.0)
                            success = await asyncio.to_thread(
                                self.executor.find_and_act, 
                                {"text": "Viết bình luận...|Write a comment...|Bình luận dưới tên...|Bình luận..."}, 
                                "input", 
                                action_val=comment_text, 
                                timeout=15.0
                            )
                            if success:
                                await asyncio.sleep(0.8)
                                # Use dedicated send_comment() which tries resourceId, positional heuristic,
                                # and text search — Android 12 compatible (no press_enter).
                                success = await asyncio.to_thread(self.executor.send_comment)
                                if success:
                                    await asyncio.sleep(1.5)
                                    await asyncio.to_thread(self.executor.execute_global, "press_back")
                                    await asyncio.sleep(1.0)
                
                if not success:
                    if step.get("required", True):
                        logger.error(f"Step {name} failed. Halting workflow.")
                        if status_callback:
                            status_callback(step.get("_orig_idx", idx), "failed")
                        return False
                    else:
                        logger.warning(f"Step {name} failed but is not required. Continuing...")
                        if status_callback:
                            status_callback(step.get("_orig_idx", idx), "failed")
                else:
                    if status_callback:
                        status_callback(step.get("_orig_idx", idx), "completed")
                # Visual pause between actions
                await asyncio.sleep(0.5)
            logger.info("Workflow completed successfully!")
            return True
        except Exception as e:
            logger.error(f"Workflow execution encountered an error: {e}")
            if status_callback:
                status_callback(step.get("_orig_idx", idx), "failed")
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e) or isinstance(e, PermissionError):
                raise e
            return False
        finally:
            self.is_running = False

    def stop(self):
        self.is_running = False

    async def run_step(self, step_idx: int, step: Dict[str, Any], status_callback=None) -> bool:
        if not self.is_running:
            return False
            
        step_type = step.get("type", "")
        name = step.get("name", f"Step {step_idx + 1}")
        logger.info(f"[{self.executor.driver.serial}] Executing step {step_idx + 1}: {name} ({step_type})")
        if status_callback:
            status_callback(step.get("_orig_idx", step_idx), "running")
            
        success = True
        try:
            if step_type == "click":
                selector = step.get("selector", {})
                success = await asyncio.to_thread(self.executor.find_and_act, selector, "click", timeout=step.get("timeout", 15.0))
            elif step_type == "click_coordinate":
                x = step.get("x", 0)
                y = step.get("y", 0)
                await asyncio.to_thread(self.executor.driver.click, x, y)
                success = True
            elif step_type == "input":
                selector = step.get("selector", {})
                value = step.get("value", "")
                
                # File-based input text resolver
                import os
                if value.endswith(".txt") and os.path.exists(value):
                    try:
                        with open(value, "r", encoding="utf-8") as f:
                            resolved_val = f.read().strip()
                        logger.info(f"Loaded input text dynamically from file: {value}")
                    except Exception as file_err:
                        logger.error(f"Error reading input file: {file_err}")
                        resolved_val = value
                else:
                    resolved_val = value
                    
                success = await asyncio.to_thread(self.executor.find_and_act, selector, "input", action_val=resolved_val, timeout=step.get("timeout", 15.0))
            elif step_type == "swipe":
                params = {
                    "fx": step.get("fx", 0), "fy": step.get("fy", 0),
                    "tx": step.get("tx", 0), "ty": step.get("ty", 0),
                    "duration": step.get("duration", 0.5)
                }
                await asyncio.to_thread(self.executor.execute_global, "swipe", params)
            elif step_type == "delay":
                await asyncio.sleep(float(step.get("seconds", 1.0)))
            elif step_type == "press":
                key = step.get("key", "back")
                await asyncio.to_thread(self.executor.execute_global, f"press_{key}")
            elif step_type == "hide_keyboard":
                await asyncio.to_thread(self.executor.hide_keyboard)
                success = True
            elif step_type == "fast_scroll":
                direction = step.get("direction", "up")
                await asyncio.to_thread(self.executor.execute_global, f"swipe_{direction}")
                success = True
            elif step_type == "open_link":
                url = step.get("url", "")
                await asyncio.to_thread(self.executor.execute_global, "open_link", {"url": url})
                success = True
            elif step_type == "ai_comment":
                post_desc = await asyncio.to_thread(self.executor.get_post_description)
                if not post_desc:
                    logger.warning(f"[{self.executor.driver.serial}] Post description is empty. Using fallback text.")
                    post_desc = "Bài viết hay quá!"
                
                comment_text = await asyncio.to_thread(self.executor.generate_ai_comment, post_desc)
                if not comment_text:
                    logger.error(f"[{self.executor.driver.serial}] AI comment generation failed. Skipping comment step.")
                    success = False
                else:
                    success = await asyncio.to_thread(
                        self.executor.find_and_act, 
                        {"text": "Bình luận|Comment|Write a comment...|Viết bình luận..."}, 
                        "click", 
                        timeout=15.0
                    )
                    if success:
                        await asyncio.sleep(2.0)
                        success = await asyncio.to_thread(
                            self.executor.find_and_act, 
                            {"text": "Viết bình luận...|Write a comment...|Bình luận dưới tên...|Bình luận..."}, 
                            "input", 
                            action_val=comment_text, 
                            timeout=15.0
                        )
                        if success:
                            await asyncio.sleep(0.8)
                            # Use dedicated send_comment() which tries resourceId, positional heuristic,
                            # and text search — Android 12 compatible (no press_enter).
                            success = await asyncio.to_thread(self.executor.send_comment)
                            if success:
                                await asyncio.sleep(1.5)
                                await asyncio.to_thread(self.executor.execute_global, "press_back")
                                await asyncio.sleep(1.0)
            elif step_type == "push_images":
                images = step.get("images", [])
                serial = self.executor.driver.serial
                await asyncio.to_thread(self._push_images_action, serial, images)
                success = True
            elif step_type == "select_photos":
                count = step.get("count", 1)
                success = await asyncio.to_thread(self._select_photos_action, count)
        except Exception as step_err:
            logger.error(f"[{self.executor.driver.serial}] Step execution error: {step_err}")
            if status_callback:
                status_callback(step.get("_orig_idx", step_idx), "failed")
            if "SecurityException" in str(step_err) or "INJECT_EVENTS" in str(step_err) or isinstance(step_err, PermissionError):
                raise step_err
            success = False
            
        if not success:
            if step.get("required", True):
                logger.error(f"[{self.executor.driver.serial}] Step {name} failed. Halting.")
                return False
            else:
                logger.warning(f"[{self.executor.driver.serial}] Step {name} failed but is not required. Continuing...")
                if status_callback:
                    status_callback(step.get("_orig_idx", step_idx), "failed")
        else:
            if status_callback:
                status_callback(step.get("_orig_idx", step_idx), "completed")
        return True

    def _push_images_action(self, serial: str, images: list):
        import subprocess
        import os
        logger.info(f"[{serial}] Cleaning and pushing {len(images)} images to device...")
        subprocess.run(['adb', '-s', serial, 'shell', 'rm', '-rf', '/sdcard/phoneFarm_temp'])
        subprocess.run(['adb', '-s', serial, 'shell', 'mkdir', '-p', '/sdcard/phoneFarm_temp'])
        for idx, img_path in enumerate(images):
            if os.path.exists(img_path):
                ext = os.path.splitext(img_path)[1] or ".jpg"
                dest = f"/sdcard/phoneFarm_temp/img_{idx}{ext}"
                logger.info(f"[{serial}] Pushing {img_path} to {dest}")
                subprocess.run(['adb', '-s', serial, 'push', img_path, dest])
                subprocess.run(['adb', '-s', serial, 'shell', 'am', 'broadcast', '-a', 'android.intent.action.MEDIA_SCANNER_SCAN_FILE', '-d', f'file://{dest}'])

    def _select_photos_action(self, count: int) -> bool:
        d = self.executor.driver.d
        photo_nodes = d(classNameMatches="(?i).*(ViewGroup|FrameLayout).*", clickable=True)
        clicked = 0
        for node in photo_nodes:
            try:
                b = node.bounds()
                if b[1] < 140: # skip top bar/header
                    continue
                if b[0] < 50 and b[1] < 200: # skip camera shortcut cell
                    continue
                node.click()
                time.sleep(1.0)
                clicked += 1
                if clicked >= count:
                    break
            except Exception:
                pass
        return clicked >= count
