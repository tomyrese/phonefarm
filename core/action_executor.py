import time
from typing import Dict, Any, Optional
from core.uiautomator_manager import UIAutomatorManager
from core.ui_tree_parser import UITreeParser, UINode
from loguru import logger

class ActionExecutor:
    def __init__(self, driver: UIAutomatorManager):
        self.driver = driver

    def check_already_acted(self, selector: Dict[str, Any], root: UINode) -> bool:
        q_text = str(selector.get("text", "") or selector.get("content_desc", "")).lower()
        if not q_text:
            return False
            
        def find_state_node(n: UINode) -> bool:
            text_desc = (n.text or n.content_desc or "").lower()
            selected_attr = n.attrib.get("selected", "false").lower() == "true"
            checked_attr = n.attrib.get("checked", "false").lower() == "true"
            
            # Check for Like/Thích state (excluding page/group actions)
            if any(kw in q_text for kw in ["like", "thích"]) and not any(kw in q_text for kw in ["page", "trang", "nhóm", "group", "join", "tham gia", "follow", "theo dõi"]):
                # Scan ALL nodes in the UI dump to look for any indicators of post liked state.
                def check_anywhere(node: UINode) -> bool:
                    t = (node.text or node.content_desc or "").lower()
                    sel = node.attrib.get("selected", "false").lower() == "true"
                    chk = node.attrib.get("checked", "false").lower() == "true"
                    
                    is_liked_text = any(term in t for term in ["đã thích", "liked", "unlike", "bỏ thích", "đã bày tỏ cảm xúc"])
                    is_liked_id = "like" in node.resource_id.lower() and (sel or chk)
                    
                    if (is_liked_text or is_liked_id) and not any(kw in t for kw in ["page", "trang", "nhóm", "group", "follow", "theo dõi"]):
                        return True
                    for c in node.children:
                        if check_anywhere(c):
                            return True
                    return False
                if check_anywhere(root):
                    logger.info(f"[{self.driver.serial}] Detected post is ALREADY liked (found via comprehensive scan)")
                    return True
            
            # Check for Follow/Theo dõi state
            if any(kw in q_text for kw in ["follow", "theo dõi"]):
                if "đang theo dõi" in text_desc or "đã theo dõi" in text_desc or "following" in text_desc or "followed" in text_desc or selected_attr:
                    logger.info(f"[{self.driver.serial}] Detected page/profile is ALREADY followed (found node: '{text_desc}')")
                    return True
                    
            # Check for Join/Tham gia state
            if any(kw in q_text for kw in ["join", "tham gia"]):
                if any(term in text_desc for term in ["đã tham gia", "joined", "truy cập", "rời nhóm", "leave group", "đã gửi yêu cầu", "requested", "member", "thành viên", "đã gửi", "pending"]):
                    logger.info(f"[{self.driver.serial}] Detected group is ALREADY joined or request pending (found node: '{text_desc}')")
                    return True
                    
            for child in n.children:
                if find_state_node(child):
                    return True
            return False
            
        if find_state_node(root):
            return True
            
        # Fallback: Color-based Like button state check using OpenCV/HSV (runs once per check)
        if any(kw in q_text for kw in ["like", "thích"]) and not any(kw in q_text for kw in ["page", "trang", "nhóm", "group", "join", "tham gia", "follow", "theo dõi"]):
            screen_width = root.bounds[2] if root.bounds[2] > 0 else 720
            screen_height = root.bounds[3] if root.bounds[3] > 0 else 1600
            
            # Collect Facebook Lite nodes to locate the leftmost action button
            def collect_nodes(n: UINode):
                nodes = []
                if n.clickable and n.package == "com.facebook.lite":
                    nodes.append(n)
                for child in n.children:
                    nodes.extend(collect_nodes(child))
                return nodes
                
            cb_nodes = collect_nodes(root)
            like_btn_node = None
            for n in cb_nodes:
                b = n.bounds
                w = b[2] - b[0]
                h = b[3] - b[1]
                y1 = b[1]
                # Post Like button bounds layout characteristics on FB Lite:
                if y1 >= 0.15 * screen_height and 0.02 * screen_height <= h <= 0.12 * screen_height and 0.10 * screen_width <= w <= 0.6 * screen_width and b[0] < 0.25 * screen_width:
                    like_btn_node = n
                    break
                    
            if like_btn_node:
                try:
                    import cv2
                    import numpy as np
                    img = self.driver.screenshot()
                    if img is not None:
                        b = like_btn_node.bounds
                        xml_width = root.bounds[2] if root.bounds[2] > 0 else 720
                        xml_height = root.bounds[3] if root.bounds[3] > 0 else 1600
                        scale_x = img.shape[1] / xml_width
                        scale_y = img.shape[0] / xml_height
                        # Ensure bounds do not overflow screenshot dimensions
                        y_start = max(0, int(b[1] * scale_y))
                        y_end = min(img.shape[0], int(b[3] * scale_y))
                        x_start = max(0, int(b[0] * scale_x))
                        x_end = min(img.shape[1], int(b[2] * scale_x))
                        
                        crop = img[y_start:y_end, x_start:x_end]
                        if crop.size > 0:
                            hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
                            # Color thresholding for Facebook Active Blue color: Hue 100-130
                            blue_mask = cv2.inRange(hsv, np.array([100, 100, 100]), np.array([130, 255, 255]))
                            blue_pixel_count = np.sum(blue_mask > 0)
                            if blue_pixel_count >= 15:
                                logger.info(f"[{self.driver.serial}] Detected post is ALREADY liked (found {blue_pixel_count} blue pixels inside Like button bounds)")
                                return True
                except Exception as color_err:
                    logger.warning(f"Color-based Like validation failed: {color_err}")
                    
        # Fallback: Color-based Page/Group action button state check (runs once per check)
        if any(kw in q_text for kw in ["join", "tham gia", "follow", "theo dõi"]) or (any(kw in q_text for kw in ["like", "thích"]) and any(kw in q_text for kw in ["page", "trang"])):
            target_nodes = UITreeParser.find_nodes(root, selector)
            if target_nodes:
                clickable_nodes = [n for n in target_nodes if n.clickable]
                target_btn = clickable_nodes[0] if clickable_nodes else target_nodes[0]
                try:
                    import cv2
                    import numpy as np
                    img = self.driver.screenshot()
                    if img is not None:
                        b = target_btn.bounds
                        xml_width = root.bounds[2] if root.bounds[2] > 0 else 720
                        xml_height = root.bounds[3] if root.bounds[3] > 0 else 1600
                        scale_x = img.shape[1] / xml_width
                        scale_y = img.shape[0] / xml_height
                        # Ensure bounds do not overflow screenshot dimensions
                        y_start = max(0, int(b[1] * scale_y))
                        y_end = min(img.shape[0], int(b[3] * scale_y))
                        x_start = max(0, int(b[0] * scale_x))
                        x_end = min(img.shape[1], int(b[2] * scale_x))
                        
                        crop = img[y_start:y_end, x_start:x_end]
                        if crop.size > 0:
                            hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
                            # Color thresholding for Facebook Active Blue color: Hue 100-130
                            blue_mask = cv2.inRange(hsv, np.array([100, 80, 80]), np.array([130, 255, 255]))
                            blue_pixel_count = np.sum(blue_mask > 0)
                            total_pixels = crop.size // 3
                            blue_percentage = (blue_pixel_count / total_pixels) * 100 if total_pixels > 0 else 0
                            
                            logger.info(f"[{self.driver.serial}] Button color analysis: {blue_pixel_count} blue pixels ({blue_percentage:.2f}%) out of {total_pixels} total pixels")
                            
                            # If the button has very few blue pixels, it is already acted (grey/white), so we skip click.
                            if blue_pixel_count < 100 or blue_percentage < 8.0:
                                logger.info(f"[{self.driver.serial}] Detected Page/Group is ALREADY acted (button is not blue, blue percentage: {blue_percentage:.2f}%)")
                                return True
                except Exception as color_err:
                    logger.warning(f"Color-based Page/Group validation failed: {color_err}")
                    
        return False

    def find_and_act(self, selector: Dict[str, Any], action: str, action_val: Optional[str] = None, timeout: float = 10.0) -> bool:
        start_time = time.time()
        scroll_count = 0
        max_scrolls = 4
        should_scroll = any(kw in str(selector).lower() for kw in [
            "like", "thích", "comment", "bình luận", "join", "tham gia", "follow", "theo dõi"
        ])
        
        already_acted_start = None
        already_acted_duration = 2.0  # State must be stable for 2.0 seconds before skipping
        
        while time.time() - start_time < timeout:
            try:
                xml_str = self.driver.dump_hierarchy()
                root = UITreeParser.parse(xml_str)
                if not root:
                    time.sleep(0.5)
                    continue
                
                if action == "click":
                    if self.check_already_acted(selector, root):
                        if already_acted_start is None:
                            already_acted_start = time.time()
                            logger.info(f"[{self.driver.serial}] Detected possible already completed action for {selector}. Verifying stability...")
                        elif time.time() - already_acted_start >= already_acted_duration:
                            logger.info(f"[{self.driver.serial}] Action for selector {selector} confirmed already completed. Skipping click.")
                            return True
                        time.sleep(0.5)
                        continue
                    else:
                        if already_acted_start is not None:
                            logger.info(f"[{self.driver.serial}] Action completed state reverted. Resetting verification timer.")
                        already_acted_start = None
                
                nodes = UITreeParser.find_nodes(root, selector)
                if nodes:
                    # Prioritize input fields (EditText, etc.) first, as we often click/input them
                    input_nodes = [n for n in nodes if any(k in n.class_name.lower() for k in ["edit", "input"])]
                    if input_nodes:
                        target = input_nodes[0]
                    else:
                        # Prioritize clickable buttons/views over static text labels
                        clickable_nodes = [n for n in nodes if n.clickable]
                        target = clickable_nodes[0] if clickable_nodes else nodes[0]
                    
                    cx, cy = target.get_center()
                    
                    if action == "click":
                        self.driver.click(cx, cy)
                        return True
                    elif action == "long_click":
                        self.driver.long_click(cx, cy)
                        return True
                    elif action == "input":
                        # Click to focus the text field first
                        self.driver.click(cx, cy)
                        time.sleep(0.3)
                        
                        # Use target-based input which is infinitely more stable than device.send_keys
                        selector_query = {}
                        if target.resource_id:
                            selector_query["resourceId"] = target.resource_id
                        elif target.text:
                            selector_query["text"] = target.text
                            
                        success_input = False
                        if selector_query:
                            try:
                                # Retrieve u2 selector element directly and set text
                                elem = self.driver.d(**selector_query)
                                elem.click()
                                time.sleep(0.3)
                                elem.set_text(action_val or "")
                                success_input = True
                                logger.info(f"Successfully input text via u2 set_text on: {selector_query}")
                            except Exception as u2_err:
                                logger.warning(f"u2 set_text failed: {u2_err}. Trying fallback...")
                                
                        if not success_input:
                            # Fallback 1: Input text into the currently active focused element directly
                            try:
                                logger.info("Attempting direct input on currently focused element...")
                                active_elem = self.driver.d(focused=True)
                                if active_elem.exists:
                                    active_elem.set_text(action_val or "")
                                    success_input = True
                                    logger.info("Successfully typed into active focused element")
                            except Exception:
                                pass
                                
                        if not success_input:
                            # Fallback 2: Clear and send text using driver keys
                            try:
                                self.driver.clear_text()
                                time.sleep(0.2)
                                self.driver.send_text(action_val or "")
                                success_input = True
                            except Exception:
                                pass
                                
                        if not success_input:
                            # Fallback 3: Direct ADB shell input text (Absolute fallback)
                            try:
                                text_escaped = (action_val or "").replace(" ", "%s")
                                import subprocess
                                subprocess.run(["adb", "-s", self.driver.serial, "shell", "input", "text", text_escaped], timeout=5.0)
                                logger.info(f"Fallback ADB shell input text executed: {action_val}")
                            except Exception as adb_err:
                                logger.error(f"ADB fallback input also failed: {adb_err}")
                                
                        return True
                    elif action == "clear":
                        self.driver.click(cx, cy)
                        time.sleep(0.2)
                        self.driver.clear_text()
                        return True
                else:
                    # Element not found. If this is a scrollable query, auto-scroll down to find it.
                    if should_scroll and scroll_count < max_scrolls:
                        # Wait at least 2.0 seconds before starting to scroll to allow slow pages to load
                        if time.time() - start_time >= 2.0:
                            logger.info(f"Element not found yet. Auto-scrolling down (swipe up) to search... ({scroll_count + 1}/{max_scrolls})")
                            self.driver.d.swipe_ext("up", scale=0.5)
                            scroll_count += 1
                            time.sleep(1.0)
                        else:
                            time.sleep(0.5)
                        continue
            except Exception as e:
                if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e) or isinstance(e, PermissionError):
                    raise PermissionError(f"SecurityException: Device {self.driver.serial} is missing INJECT_EVENTS permission.") from e
                logger.warning(f"Error during find_and_act iteration: {e}")
            time.sleep(0.5)
        
        logger.error(f"Element matching {selector} not found within {timeout} seconds")
        return False

    def execute_global(self, action: str, params: Optional[Dict[str, Any]] = None):
        params = params or {}
        try:
            if action == "press_back":
                self.driver.press("back")
            elif action == "press_home":
                self.driver.press("home")
            elif action == "press_recent":
                self.driver.press("menu")
            elif action.startswith("press_"):
                self.driver.press(action[6:])
            elif action == "swipe":
                self.driver.swipe(
                    params.get("fx", 0), params.get("fy", 0),
                    params.get("tx", 0), params.get("ty", 0),
                    params.get("duration", 0.5)
                )
            elif action == "swipe_up":
                self.driver.d.swipe_ext("up", scale=0.8)
            elif action == "swipe_down":
                self.driver.d.swipe_ext("down", scale=0.8)
            elif action == "open_link":
                url = params.get("url", "")
                import subprocess
                target_pkg = None
                if "facebook.com" in url or "fb.com" in url:
                    try:
                        res = subprocess.run([
                            "adb", "-s", self.driver.serial, "shell",
                            "pm", "list", "packages", "com.facebook.lite"
                        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5.0)
                        if "com.facebook.lite" in res.stdout:
                            target_pkg = "com.facebook.lite"
                    except Exception as pkg_err:
                        logger.warning(f"Failed to check installed fb lite package: {pkg_err}")
                
                cmd = [
                    "adb", "-s", self.driver.serial, "shell",
                    "am", "start",
                    "-a", "android.intent.action.VIEW",
                    "-d", url
                ]
                if target_pkg:
                    cmd.extend(["-p", target_pkg])
                subprocess.run(cmd)
            elif action == "delay":
                time.sleep(float(params.get("seconds", 1.0)))
        except Exception as e:
            if "SecurityException" in str(e) or "INJECT_EVENTS" in str(e) or isinstance(e, PermissionError):
                raise PermissionError(f"SecurityException: Device {self.driver.serial} is missing INJECT_EVENTS permission.") from e
            raise e

    def hide_keyboard(self):
        try:
            import subprocess
            res = subprocess.run(
                ["adb", "-s", self.driver.serial, "shell", "dumpsys", "input_method"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5.0
            )
            if "mInputShown=true" in res.stdout:
                logger.info(f"[{self.driver.serial}] Keyboard is visible, pressing back to hide...")
                self.driver.press("back")
                time.sleep(1.5)
            else:
                logger.info(f"[{self.driver.serial}] Keyboard is not visible, skipping press back.")
        except Exception as e:
            logger.warning(f"Failed to check/hide keyboard: {e}")

    def get_post_description(self) -> str:
        try:
            xml_str = self.driver.dump_hierarchy()
            root = UITreeParser.parse(xml_str)
            if not root:
                return ""
            
            screen_width = root.bounds[2] if root.bounds[2] > 0 else 720
            screen_height = root.bounds[3] if root.bounds[3] > 0 else 1600
            
            # Determine active package to prevent extracting text from background/system UI notifications
            try:
                current_app = self.driver.d.app_current()
                active_pkg = current_app.get("package", "")
            except Exception:
                active_pkg = ""
                
            allowed_packages = {active_pkg} if active_pkg else set()
            allowed_packages.add("com.facebook.lite")
            allowed_packages.add("com.facebook.katana")
            
            # Filter out launcher and system UI packages
            launcher_packages = {
                "com.sec.android.app.launcher", "com.google.android.apps.nexuslauncher", 
                "com.android.launcher", "com.android.launcher3", "com.android.systemui",
                "com.google.android.googlequicksearchbox"
            }
            allowed_packages = allowed_packages - launcher_packages
            
            texts = []
            ignore_keywords = [
                "like", "thích", "comment", "bình luận", "share", "chia sẻ",
                "write a comment", "viết bình luận", "gợi ý", "phản hồi",
                "trả lời", "gửi", "send", "nhắn tin", "message", "đăng bài", "post",
                "hôm qua", "yesterday", "giờ trước", "hours ago", "phút trước", "mins ago",
                "vừa xong", "just now", "chia sẻ bài viết", "shared a post", "phản hồi", "tin nhắn",
                "phút", "giờ", "ngày", "lite notification", "facebook lite", "đang hoạt động", "active now"
            ]
            
            def collect_texts(node: UINode):
                t = (node.text or node.content_desc or "").strip()
                if t and len(t) > 5:
                    if not allowed_packages or node.package in allowed_packages:
                        t_lower = t.lower()
                        if not any(kw in t_lower for kw in ignore_keywords):
                            texts.append(t)
                for child in node.children:
                    collect_texts(child)
                    
            collect_texts(root)
            if texts:
                longest = max(texts, key=len)
                logger.info(f"[{self.driver.serial}] Extracted post description: {longest[:100]}...")
                return longest
                
            # Fallback for Facebook Lite where text is not exposed in uiautomator
            logger.info(f"[{self.driver.serial}] No text nodes exposed in hierarchy. Attempting copy-to-clipboard fallback...")
            candidates = []
            
            def find_candidates(node: UINode):
                if not allowed_packages or node.package in allowed_packages:
                    b = node.bounds
                    w = b[2] - b[0]
                    h = b[3] - b[1]
                    if (node.class_name in ["android.view.View", "android.view.ViewGroup"] and
                        w >= 0.8 * screen_width and
                        0.02 * screen_height <= h <= 0.3 * screen_height and
                        0.12 * screen_height <= b[1] <= 0.5 * screen_height):
                        candidates.append(node)
                for child in node.children:
                    find_candidates(child)
                    
            find_candidates(root)
            if candidates:
                candidates.sort(key=lambda x: x.bounds[1])
                best = candidates[0]
                cx, cy = best.get_center()
                logger.info(f"[{self.driver.serial}] Long clicking description container at ({cx}, {cy})...")
                self.driver.long_click(cx, cy, 1.5)
                time.sleep(2.0)
                
                # Click "Copy text" popup menu (relative coordinates: 50% width, 90% height)
                px = int(0.5 * screen_width)
                py = int(0.9 * screen_height)
                logger.info(f"[{self.driver.serial}] Clicking 'Copy text' menu at ({px}, {py})...")
                self.driver.click(px, py)
                time.sleep(1.0)
                
                # Read from clipboard
                copied = self.driver._ensure_device().clipboard
                if copied and len(str(copied).strip()) > 5:
                    longest = str(copied).strip()
                    logger.info(f"[{self.driver.serial}] Successfully copied description via clipboard: {longest[:100]}...")
                    return longest
            else:
                logger.warning(f"[{self.driver.serial}] No candidate description container found on screen.")
        except Exception as e:
            logger.error(f"Error extracting post description: {e}")
        return ""


    def send_comment(self) -> bool:
        """Click the send/post button for a comment. Android 12 compatible (no press_enter)."""
        import subprocess
        d = self.driver.d
        d_info = d.info
        screen_w = d_info.get("displayWidth", 1080)
        screen_h = d_info.get("displayHeight", 1920)

        # Dump hierarchy once
        xml_str = self.driver.dump_hierarchy()
        root = UITreeParser.parse(xml_str)

        edit_node = None
        if root:
            # Pass 1: find the focused node in bottom half (most reliable — works for any class name)
            def _find_focused(n):
                nonlocal edit_node
                if edit_node:
                    return
                b = n.bounds
                if n.focused and b[1] >= 0.35 * screen_h:
                    edit_node = n
                    return
                for child in n.children:
                    _find_focused(child)
            _find_focused(root)

            # Pass 2: fall back to any node containing "EditText" in class or that is scrollable+editable
            if not edit_node:
                def _find_edit(n):
                    nonlocal edit_node
                    if edit_node:
                        return
                    b = n.bounds
                    if b[1] >= 0.35 * screen_h:
                        is_edit = ("EditText" in n.class_name or
                                   n.attrib.get("editable", "false") == "true" or
                                   (n.scrollable and b[2] - b[0] > 0.3 * screen_w))
                        if is_edit:
                            edit_node = n
                            return
                    for child in n.children:
                        _find_edit(child)
                _find_edit(root)

            if edit_node:
                edit_b = edit_node.bounds
                edit_right = edit_b[2]
                edit_cy = (edit_b[1] + edit_b[3]) // 2
                logger.info(f"[{self.driver.serial}] send_comment: input node cls={edit_node.class_name} right={edit_right} cy={edit_cy}")

                # Find send button: rightmost clickable in same Y band, to the right of input field
                send_candidates = []
                def _find_send(n):
                    if n is edit_node:
                        for child in n.children:
                            _find_send(child)
                        return
                    b = n.bounds
                    if (n.clickable and
                        b[0] >= edit_right - 10 and
                        b[2] <= screen_w + 10 and
                        b[3] <= screen_h * 0.95 and          # exclude nav bar / system area
                        abs((b[1] + b[3]) // 2 - edit_cy) <= 0.07 * screen_h):  # tight Y band
                        send_candidates.append(n)
                    for child in n.children:
                        _find_send(child)
                _find_send(root)

                if send_candidates:
                    send_candidates.sort(key=lambda n: n.bounds[0], reverse=True)
                    best = send_candidates[0]
                    cx, cy = best.get_center()
                    self.driver.click(cx, cy)
                    logger.info(f"[{self.driver.serial}] send_comment: sibling tap ({cx},{cy}) rid={best.resource_id}")
                    return True

                # No sibling found — tap at right edge of the comment bar at same Y
                tap_x = int(screen_w * 0.95)
                self.driver.click(tap_x, edit_cy)
                logger.info(f"[{self.driver.serial}] send_comment: right-edge tap ({tap_x},{edit_cy})")
                return True

        # No input node found in hierarchy — try u2 selectors
        for q in [
            {"description": "Send", "clickable": True},
            {"description": "Gửi", "clickable": True},
            {"resourceIdMatches": ".*send.*", "clickable": True},
            {"resourceIdMatches": ".*inline_button.*", "clickable": True},
        ]:
            try:
                el = d(**q)
                if el.exists(timeout=0.3):
                    el.click()
                    logger.info(f"[{self.driver.serial}] send_comment: u2 {q} clicked")
                    return True
            except Exception:
                pass

        # Absolute fallback — ADB tap at multiple Y positions near the right edge
        # (covers both keyboard-visible and keyboard-dismissed states)
        tap_x = int(screen_w * 0.95)
        for y_ratio in [0.91, 0.88, 0.85, 0.94]:
            tap_y = int(screen_h * y_ratio)
            try:
                subprocess.run(
                    ["adb", "-s", self.driver.serial, "shell", "input", "tap", str(tap_x), str(tap_y)],
                    timeout=2.0, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                logger.info(f"[{self.driver.serial}] send_comment: ADB tap at ({tap_x},{tap_y})")
                import time as _time
                _time.sleep(0.4)
                # Check if comment bar is still open (if gone, we likely succeeded)
                xml2 = self.driver.dump_hierarchy()
                root2 = UITreeParser.parse(xml2)
                still_open = False
                if root2:
                    def _check(n):
                        nonlocal still_open
                        if n.focused and n.bounds[1] >= 0.35 * screen_h:
                            still_open = True
                        for c in n.children:
                            _check(c)
                    _check(root2)
                if not still_open:
                    logger.info(f"[{self.driver.serial}] send_comment: ADB tap at y_ratio={y_ratio} appears successful")
                    return True
                logger.info(f"[{self.driver.serial}] send_comment: ADB tap y_ratio={y_ratio} — input still open, retrying...")
            except Exception as adb_err:
                logger.warning(f"[{self.driver.serial}] send_comment: ADB tap failed: {adb_err}")

        logger.error(f"[{self.driver.serial}] send_comment: all strategies exhausted")
        return False

    def generate_ai_comment(self, post_desc: str) -> Optional[str]:

        from PyQt6.QtCore import QSettings
        import requests
        import re
        import json
        
        settings = QSettings("PhoneFarm", "PhoneFarm")
        api_key = settings.value("9router_api_key", "")
        api_base = settings.value("9router_api_base", "http://localhost:20128/v1")
        model = settings.value("9router_model", "gpt-4o-mini")
        
        if not api_key:
            logger.error(f"[{self.driver.serial}] 9Router API Key is not set in Settings Page!")
            return None
            
        # Verify connection first via /models endpoint (as requested: "kiểm tra kết nối")
        try:
            conn_url = f"{api_base.rstrip('/')}/models"
            conn_res = requests.get(conn_url, headers={"Authorization": f"Bearer {api_key}"}, timeout=5.0)
            if conn_res.status_code != 200:
                logger.error(f"[{self.driver.serial}] 9Router connection check failed. HTTP Status: {conn_res.status_code}")
                return None
            logger.info(f"[{self.driver.serial}] 9Router API connection verified successfully!")
        except Exception as conn_err:
            logger.error(f"[{self.driver.serial}] 9Router connection test failed: {conn_err}")
            return None
            
        # Call completion
        try:
            url = f"{api_base.rstrip('/')}/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            # Enable stream by default to prevent Next.js / Serverless API route timeouts / hangs on local 9Router gateway
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "Bạn là một sinh viên đại học người Việt Nam đang bình luận trên Facebook. Hãy viết một bình luận tiếng Việt ngắn gọn (dưới 15 từ), tự nhiên như người thật, phù hợp với nội dung bài viết. Không được nói bạn là AI. Không dùng tiếng Anh. Không giải thích. Không dùng dấu ngoặc kép. Chỉ trả về đúng nội dung bình luận."
                    },
                    {
                        "role": "user",
                        "content": post_desc
                    }
                ],
                "temperature": 0.7,
                "stream": True
            }
            logger.info(f"[{self.driver.serial}] Sending description to AI (Model: {model})...")
            res = requests.post(url, json=payload, headers=headers, stream=True, timeout=30.0)
            if res.status_code == 200:
                comment = ""
                content_type = res.headers.get("content-type", "").lower()
                
                if "application/json" in content_type:
                    try:
                        data = res.json()
                        if "choices" in data and len(data["choices"]) > 0:
                            comment = data["choices"][0]["message"]["content"].strip()
                    except Exception as json_err:
                        logger.error(f"[{self.driver.serial}] Failed to parse JSON response from 9Router: {json_err}. Raw body: {res.text}")
                        return None
                else:
                    # Parse Server-Sent Events (SSE) stream
                    full_text = ""
                    for line in res.iter_lines():
                        if line:
                            decoded = line.decode('utf-8').strip()
                            if decoded.startswith("data:"):
                                data_str = decoded[5:].strip()
                                if data_str == "[DONE]":
                                    break
                                try:
                                    chunk = json.loads(data_str)
                                    if "choices" in chunk and len(chunk["choices"]) > 0:
                                        delta = chunk["choices"][0].get("delta", {})
                                        if "content" in delta:
                                            full_text += delta["content"]
                                except Exception:
                                    pass
                    comment = full_text.strip()
                
                if comment:
                    # Strip reasoning thoughts if model is DeepSeek R1
                    comment = re.sub(r'<think>.*?</think>', '', comment, flags=re.DOTALL).strip()
                    if "<think>" in comment:
                        comment = comment.split("<think>")[0].strip()
                        
                    if comment.startswith('"') and comment.endswith('"'):
                        comment = comment[1:-1].strip()
                    logger.info(f"[{self.driver.serial}] Generated AI Comment: {comment}")
                    return comment
            logger.error(f"[{self.driver.serial}] 9Router API call failed (HTTP {res.status_code}): {res.text}")
        except Exception as e:
            logger.error(f"[{self.driver.serial}] Error during 9Router AI comment generation: {e}")
        return None
