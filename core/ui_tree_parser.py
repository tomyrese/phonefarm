import xml.etree.ElementTree as ET
import re
from typing import List, Dict, Any, Optional

class UINode:
    def __init__(self, attrib: Dict[str, str], parent: Optional['UINode'] = None):
        self.attrib = attrib
        self.parent = parent
        self.children: List['UINode'] = []
        
        self.text = attrib.get("text", "")
        self.resource_id = attrib.get("resource-id", "")
        self.class_name = attrib.get("class", "")
        self.package = attrib.get("package", "")
        self.content_desc = attrib.get("content-desc", "")
        
        # Advanced clickability detection helper
        self_clickable = attrib.get("clickable", "false").lower() == "true"
        is_keyboard_or_search = (
            "search" in self.resource_id.lower() or 
            "search" in self.content_desc.lower() or
            "key" in self.resource_id.lower() or
            self.class_name.endswith("ImageView") and ("magnifier" in self.resource_id.lower() or "search" in self.resource_id.lower())
        )
        self.clickable = self_clickable or is_keyboard_or_search or self.class_name in [
            "android.widget.Button", 
            "android.widget.ImageButton",
            "android.widget.EditText", 
            "android.widget.CheckBox"
        ]
        self.enabled = attrib.get("enabled", "true").lower() == "true"
        self.focused = attrib.get("focused", "false").lower() == "true"
        self.scrollable = attrib.get("scrollable", "false").lower() == "true"
        self.bounds_str = attrib.get("bounds", "[0,0][0,0]")
        self.bounds = self._parse_bounds(self.bounds_str)

    def _parse_bounds(self, bounds_str: str) -> List[int]:
        # bounds_str: [300,800][700,900] -> [300, 800, 700, 900]
        matches = re.findall(r'\d+', bounds_str)
        if len(matches) == 4:
            return [int(x) for x in matches]
        return [0, 0, 0, 0]

    def get_center(self) -> tuple:
        b = self.bounds
        return (b[0] + b[2]) // 2, (b[1] + b[3]) // 2

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "resource_id": self.resource_id,
            "class_name": self.class_name,
            "package": self.package,
            "content_desc": self.content_desc,
            "clickable": self.clickable,
            "enabled": self.enabled,
            "focused": self.focused,
            "scrollable": self.scrollable,
            "bounds": self.bounds
        }

class UITreeParser:
    @staticmethod
    def parse(xml_str: str) -> Optional[UINode]:
        if not xml_str:
            return None
        try:
            # Handle standard encoding headers
            if xml_str.startswith("<?xml"):
                xml_str = re.sub(r'^<\?xml.*?\?>', '', xml_str).strip()
            
            root_elem = ET.fromstring(xml_str)
            return UITreeParser._build_tree(root_elem)
        except Exception as e:
            from loguru import logger
            logger.error(f"Error parsing hierarchy XML: {e}")
            return None

    @staticmethod
    def _build_tree(elem: ET.Element, parent: Optional[UINode] = None) -> UINode:
        node = UINode(elem.attrib, parent)
        for child_elem in elem:
            child_node = UITreeParser._build_tree(child_elem, node)
            node.children.append(child_node)
        return node

    @staticmethod
    def find_nodes(node: UINode, query: Dict[str, Any]) -> List[UINode]:
        # Helper inner function for recursive search
        def search(n: UINode) -> List[UINode]:
            res = []
            match = True
            for k, v in query.items():
                if k == "text":
                    # Check both text and content_desc for maximum reliability (especially on Facebook)
                    attr_val = n.text if n.text else n.content_desc
                else:
                    attr_val = getattr(n, k, None)
                    if attr_val is None:
                        # Fallback to attrib dictionary check
                        attr_val = n.attrib.get(k)
                
                if isinstance(v, str) and isinstance(attr_val, str):
                    # OR condition support using '|' separator, matching case-insensitively and trimming whitespace
                    alternatives = v.split('|')
                    any_match = False
                    attr_clean = attr_val.strip().lower()
                    for alt in alternatives:
                        alt_clean = alt.strip().lower()
                        if alt_clean.startswith("*") and alt_clean.endswith("*"):
                            if alt_clean[1:-1] in attr_clean:
                                any_match = True
                                break
                        elif alt_clean == attr_clean:
                            any_match = True
                            break
                        else:
                            base_alt = alt_clean.rstrip('.').strip()
                            is_count_suffix = attr_clean.startswith(base_alt) and (
                                attr_clean[len(base_alt):].strip().startswith("(") or 
                                attr_clean[len(base_alt):].strip().isdigit()
                            )
                            is_action_keyword = base_alt in [
                                "like", "thích", "comment", "bình luận", "share", "chia sẻ",
                                "join", "tham gia", "follow", "theo dõi", "post", "đăng",
                                "publish", "send", "gửi"
                            ]
                            is_substring = (alt_clean in attr_clean) if not is_action_keyword else False
                            
                            if is_count_suffix or is_substring:
                                any_match = True
                                break
                    if not any_match:
                        match = False
                elif attr_val != v:
                    match = False
            
            if match:
                res.append(n)
            for child in n.children:
                res.extend(search(child))
            return res

        results = search(node)
        
        # Heuristic fallback for Facebook Lite (com.facebook.lite) where text/content-desc are empty
        if not results and (query.get("text") or query.get("content_desc")):
            q_text = (query.get("text") or query.get("content_desc") or "").lower()
            
            # Helper to collect Facebook / Facebook Lite nodes
            def collect_fb_nodes(n: UINode) -> List[UINode]:
                nodes = []
                if n.package in ["com.facebook.lite", "com.facebook.katana", ""]:
                    nodes.append(n)
                for child in n.children:
                    nodes.extend(collect_fb_nodes(child))
                return nodes
            
            fb_nodes = collect_fb_nodes(node)
            screen_width = 1080
            screen_height = 1920
            if node.bounds[2] > 0 and node.bounds[3] > 0:
                screen_width = node.bounds[2]
                screen_height = node.bounds[3]
            elif node.children:
                max_area = -1
                for child in node.children:
                    cb = child.bounds
                    w, h = cb[2] - cb[0], cb[3] - cb[1]
                    area = w * h
                    if area > max_area and cb[2] > 0 and cb[3] > 0:
                        max_area = area
                        screen_width = cb[2]
                        screen_height = cb[3]
            
            # 1. Comment Input Field fallback
            if any(kw in q_text for kw in ["viết bình luận", "viết...", "bình luận dưới", "trả lời", "write a comment", "floating", "textbox", "edit_text"]) and not any(kw in q_text for kw in ["nghĩ gì", "write something", "tạo bài", "public post", "viết gì đó", "viết gì đi"]):
                input_nodes = []
                for n in fb_nodes:
                    is_input_class = n.class_name in ["android.widget.EditText", "android.widget.MultiAutoCompleteTextView", "android.widget.AutoCompleteTextView"]
                    is_input_id = any(term in n.resource_id.lower() for term in ["edit_text", "textbox", "input", "comment_text"])
                    
                    # Also match clickable ViewGroups near the bottom that are wide and act as the input container
                    b = n.bounds
                    w = b[2] - b[0]
                    h = b[3] - b[1]
                    is_input_layout = (
                        n.clickable and 
                        n.class_name == "android.view.ViewGroup" and
                        w >= 0.3 * screen_width and 
                        0.02 * screen_height <= h <= 0.12 * screen_height and
                        b[1] >= 0.4 * screen_height and
                        b[0] < 0.4 * screen_width
                    )
                    if is_input_class or is_input_id or is_input_layout:
                        input_nodes.append(n)
                if input_nodes:
                    input_nodes.sort(key=lambda x: x.bounds[1], reverse=True)
                    results.append(input_nodes[0])
            
            # 2. Post Publish Button fallback (top-right or bottom wide button on compose screen)
            if not results and any(kw in q_text for kw in ["đăng", "post", "publish"]) and not any(kw in q_text for kw in ["like", "thích", "bình luận", "comment"]) and not any(kw in q_text for kw in ["nghĩ gì", "write something", "tạo bài", "public post", "viết gì đó", "viết gì đi"]):
                publish_nodes = []
                for n in fb_nodes:
                    if n.clickable:
                        b = n.bounds
                        w = b[2] - b[0]
                        h = b[3] - b[1]
                        y1 = b[1]
                        x1 = b[0]
                        
                        # Top-right header button
                        is_top_right = (y1 <= 0.15 * screen_height and 
                                        x1 >= 0.55 * screen_width and 
                                        w <= 0.45 * screen_width and 
                                        h <= 0.12 * screen_height)
                        
                        # Bottom wide button
                        is_bottom_wide = (y1 >= 0.80 * screen_height and 
                                          w >= 0.75 * screen_width and 
                                          0.02 * screen_height <= h <= 0.12 * screen_height)
                                          
                        if is_top_right or is_bottom_wide:
                            publish_nodes.append(n)
                if publish_nodes:
                    # Prefer bottom wide button (higher y-coordinate)
                    publish_nodes.sort(key=lambda x: x.bounds[1], reverse=True)
                    results.append(publish_nodes[0])

            # 3. Send / Publish Comment Button fallback
            if not results and any(kw in q_text for kw in ["gửi", "đăng", "send", "publish", "post"]) and not any(kw in q_text for kw in ["like", "thích"]) and not any(kw in q_text for kw in ["nghĩ gì", "write something", "tạo bài", "public post", "viết gì đó", "viết gì đi"]):
                send_nodes = []
                for n in fb_nodes:
                    rid = n.resource_id.lower()
                    b = n.bounds
                    w = b[2] - b[0]
                    h = b[3] - b[1]
                    is_send_id = any(term in rid for term in ["inline_button", "send", "post", "publish", "submit"])
                    is_right_button = b[0] >= 0.7 * screen_width and 0.03 * screen_width <= w <= 0.25 * screen_width and 0.015 * screen_height <= h <= 0.15 * screen_height and b[1] >= 0.3 * screen_height
                    is_clickable_icon = n.clickable and b[0] >= 0.7 * screen_width and b[1] >= 0.3 * screen_height and w <= 0.3 * screen_width and h <= 0.15 * screen_height
                    if is_send_id or is_right_button or is_clickable_icon:
                        send_nodes.append(n)
                if send_nodes:
                    send_nodes.sort(key=lambda x: (any(term in x.resource_id.lower() for term in ["inline_button", "send"]), x.bounds[1], x.bounds[0]), reverse=True)
                    results.append(send_nodes[0])
            
            # 4. Post Comment Button fallback (middle column of post actions)
            if not results and any(kw in q_text for kw in ["bình luận", "comment"]):
                comment_btns = []
                for n in fb_nodes:
                    if n.clickable:
                        b = n.bounds
                        w = b[2] - b[0]
                        h = b[3] - b[1]
                        y1 = b[1]
                        if y1 >= 0.15 * screen_height and 0.02 * screen_height <= h <= 0.12 * screen_height and 0.10 * screen_width <= w <= 0.6 * screen_width and 0.15 * screen_width <= b[0] < 0.7 * screen_width:
                            comment_btns.append(n)
                if comment_btns:
                    comment_btns.sort(key=lambda x: x.bounds[1])
                    results.append(comment_btns[0])
            
            # 5. Post Like Button fallback (left column of post actions)
            if not results and any(kw in q_text for kw in ["like", "thích"]) and not any(kw in q_text for kw in ["theo dõi", "follow", "trang", "nhóm", "group", "tham gia", "join"]):
                like_btns = []
                for n in fb_nodes:
                    if n.clickable:
                        b = n.bounds
                        w = b[2] - b[0]
                        h = b[3] - b[1]
                        y1 = b[1]
                        if y1 >= 0.15 * screen_height and 0.02 * screen_height <= h <= 0.12 * screen_height and 0.10 * screen_width <= w <= 0.6 * screen_width and b[0] < 0.25 * screen_width:
                            like_btns.append(n)
                if like_btns:
                    like_btns.sort(key=lambda x: x.bounds[1])
                    results.append(like_btns[0])
            
            # 6. Page/Group Action Button (Like Page, Follow, Join Group) fallback (wide button)
            if not results and any(kw in q_text for kw in ["like", "thích", "theo dõi", "follow", "tham gia", "join"]):
                action_btns = []
                for n in fb_nodes:
                    if n.clickable:
                        b = n.bounds
                        w = b[2] - b[0]
                        h = b[3] - b[1]
                        y1 = b[1]
                        # Relative height, width, and vertical position constraints to support all device form factors
                        if (0.12 * screen_height <= y1 <= 0.8 * screen_height and 
                            w >= 0.35 * screen_width and 
                            0.02 * screen_height <= h <= 0.075 * screen_height):
                            action_btns.append(n)
                if action_btns:
                    action_btns.sort(key=lambda x: x.bounds[1])
                    results.append(action_btns[0])
            
            # 7. Create Post / Write Post Box / Compose Input Field fallback (State-aware resolution)
            if not results and any(kw in q_text for kw in ["nghĩ gì", "viết gì", "write something", "tạo bài", "create a post", "public post", "viết gì đi"]):
                # Step A: Search if a Group Write Post Box is present on the screen (Group Home Page state)
                write_box_node = None
                for n in fb_nodes:
                    if n.clickable:
                        b = n.bounds
                        w = b[2] - b[0]
                        h = b[3] - b[1]
                        y1 = b[1]
                        x1 = b[0]
                        is_write_box = (n.class_name == "android.view.ViewGroup" and
                                        0.25 * screen_height <= y1 <= 0.85 * screen_height and
                                        0.60 * screen_width <= w <= 0.90 * screen_width and
                                        0.02 * screen_height <= h <= 0.08 * screen_height and
                                        0.06 * screen_width <= x1 <= 0.25 * screen_width)
                        if is_write_box:
                            write_box_node = n
                            break
                
                # Step B: If present, we are on the Group Home Screen. Return the Write Post Box.
                if write_box_node:
                    results.append(write_box_node)
                else:
                    # Step C: If not present, we are on the Compose Screen. Find the Compose Input Field.
                    compose_input_node = None
                    for n in fb_nodes:
                        if n.clickable:
                            b = n.bounds
                            w = b[2] - b[0]
                            h = b[3] - b[1]
                            y1 = b[1]
                            x1 = b[0]
                            is_input = (n.class_name in ["android.view.ViewGroup", "android.widget.EditText", "android.view.View"] and
                                        w >= 0.85 * screen_width and
                                        0.15 * screen_height <= h <= 0.45 * screen_height and
                                        0.08 * screen_height <= y1 <= 0.25 * screen_height)
                            if is_input:
                                compose_input_node = n
                                break
                    if compose_input_node:
                        results.append(compose_input_node)

            # 8. Photo/Video Button fallback (horizontal bar or vertical list option on compose screen)
            if not results and any(kw in q_text for kw in ["ảnh", "photo", "video"]) and not any(kw in q_text for kw in ["like", "thích", "bình luận", "comment"]):
                type_a_nodes = []
                type_b_nodes = []
                for n in fb_nodes:
                    if n.clickable:
                        b = n.bounds
                        w = b[2] - b[0]
                        h = b[3] - b[1]
                        y1 = b[1]
                        x1 = b[0]
                        
                        # Type A: Horizontal bar photo icon (second icon)
                        is_type_a = (0.35 * screen_height <= y1 <= 0.65 * screen_height and
                                     w <= 0.25 * screen_width and
                                     h <= 0.10 * screen_height and
                                     0.10 * screen_width <= x1 <= 0.22 * screen_width)
                                     
                        # Type B: Vertical list topmost item
                        is_type_b = (0.45 * screen_height <= y1 <= 0.75 * screen_height and
                                     w >= 0.80 * screen_width and
                                     0.02 * screen_height <= h <= 0.08 * screen_height)
                                     
                        if is_type_a:
                            type_a_nodes.append(n)
                        elif is_type_b:
                            type_b_nodes.append(n)
                if type_b_nodes:
                    type_b_nodes.sort(key=lambda x: x.bounds[1])
                    results.append(type_b_nodes[0])
                elif type_a_nodes:
                    type_a_nodes.sort(key=lambda x: x.bounds[1])
                    results.append(type_a_nodes[0])
                
        return results
