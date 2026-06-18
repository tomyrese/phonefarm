import uiautomator2 as u2
import time
import subprocess
import os
import sys
import io

# Set encoding to UTF-8 for windows command prompt output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add parent directory to path so we can import our modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from core.uiautomator_manager import UIAutomatorManager
from core.ui_tree_parser import UITreeParser

SERIAL = "R58R63QRD5J"
GROUP_URL = "https://www.facebook.com/groups/1417709238289684/"
TEST_IMAGE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../ui/checkmark.png"))

def push_test_image(serial, img_path):
    if not os.path.exists(img_path):
        print(f"Error: test image not found at {img_path}")
        return False
    print(f"[{serial}] Push test image to device...")
    subprocess.run(['adb', '-s', serial, 'shell', 'rm', '-rf', '/sdcard/phoneFarm_temp'])
    subprocess.run(['adb', '-s', serial, 'shell', 'mkdir', '-p', '/sdcard/phoneFarm_temp'])
    ext = os.path.splitext(img_path)[1] or ".png"
    dest = f"/sdcard/phoneFarm_temp/img_0{ext}"
    subprocess.run(['adb', '-s', serial, 'push', img_path, dest])
    subprocess.run(['adb', '-s', serial, 'shell', 'am', 'broadcast', '-a', 'android.intent.action.MEDIA_SCANNER_SCAN_FILE', '-d', f'file://{dest}'])
    print(f"[{serial}] Pushed to {dest} and ran media scanner")
    return True

def select_photos(d, count):
    photo_nodes = d(classNameMatches="(?i).*(ViewGroup|FrameLayout).*", clickable=True)
    clicked = 0
    print(f"Searching for photo thumbnails (y1 >= 140)...")
    for idx, node in enumerate(photo_nodes):
        try:
            b = node.bounds()
            if b[1] < 140:
                print(f"  Node {idx} skipped (header area y={b[1]}): {b}")
                continue
            if b[0] < 50 and b[1] < 200: # skip camera cell
                print(f"  Node {idx} skipped (camera button): {b}")
                continue
            print(f"  Clicking thumbnail node {idx} at {b}")
            node.click()
            time.sleep(1.0)
            clicked += 1
            if clicked >= count:
                break
        except Exception as e:
            print(f"  Error clicking node {idx}: {e}")
    return clicked >= count

def find_write_post_box(d):
    print("Searching for write post box (Bạn đang nghĩ gì / Bạn viết gì đi...)...")
    elem = d(textMatches='(?i).*(Bạn đang nghĩ gì|Viết gì đó...|Write something|Tạo bài viết công khai|Tạo bài viết|Create a public post|Bạn viết gì đi).*')
    if elem.exists:
        print(f"  Found write post box by text match: {elem.info.get('text') or elem.info.get('contentDescription')}")
        return elem
        
    width, height = d.info['displayWidth'], d.info['displayHeight']
    print(f"  Text match not found, checking fallback dimensions on screen ({width}x{height})...")
    for node in d(className='android.view.ViewGroup', clickable=True):
        try:
            b = node.bounds()
            w, h = b[2] - b[0], b[3] - b[1]
            y1, x1 = b[1], b[0]
            if (0.25 * height <= y1 <= 0.85 * height and 0.60 * width <= w <= 0.90 * width and 0.02 * height <= h <= 0.08 * height and 0.06 * width <= x1 <= 0.25 * width):
                print(f"  Found write post box by layout dimensions: bounds={b}, w={w}, h={h}")
                return node
        except Exception as e:
            pass
    return None

def find_compose_input_field(d):
    print("Searching for compose input field...")
    width, height = d.info['displayWidth'], d.info['displayHeight']
    for node in d(clickable=True):
        try:
            b = node.bounds()
            w, h = b[2] - b[0], b[3] - b[1]
            y1 = b[1]
            if (node.info.get('className') in ['android.view.ViewGroup', 'android.widget.EditText', 'android.view.View'] and w >= 0.85 * width and 0.15 * height <= h <= 0.45 * height and 0.08 * height <= y1 <= 0.25 * height):
                print(f"  Found compose input field by layout dimensions: bounds={b}, w={w}, h={h}")
                return node
        except Exception:
            pass
    return None

def find_photo_video_button(d):
    print("Searching for Photo/Video button...")
    for node in d(textMatches='(?i).*(Ảnh/Video|Photo/Video|Ảnh|Photo).*'):
        print(f"  Found button by text: {node.info.get('text')}")
        return node
    for node in d(descriptionMatches='(?i).*(Ảnh/Video|Photo/Video|Ảnh|Photo).*'):
        print(f"  Found button by description: {node.info.get('contentDescription')}")
        return node
        
    width, height = d.info['displayWidth'], d.info['displayHeight']
    type_a_candidates = []
    type_b_candidates = []
    for node in d(className='android.view.ViewGroup', clickable=True):
        try:
            b = node.bounds()
            w, h = b[2] - b[0], b[3] - b[1]
            y1, x1 = b[1], b[0]
            is_type_a = (0.35 * height <= y1 <= 0.65 * height and w <= 0.25 * width and h <= 0.10 * height and 0.10 * width <= x1 <= 0.22 * width)
            is_type_b = (0.45 * height <= y1 <= 0.75 * height and w >= 0.80 * width and 0.02 * height <= h <= 0.08 * height)
            if is_type_a:
                type_a_candidates.append((node, y1))
            elif is_type_b:
                type_b_candidates.append((node, y1))
        except Exception:
            pass
            
    if type_b_candidates:
        type_b_candidates.sort(key=lambda x: x[1])
        print(f"  Found Type B Photo/Video option: bounds={type_b_candidates[0][0].bounds()}")
        return type_b_candidates[0][0]
    elif type_a_candidates:
        type_a_candidates.sort(key=lambda x: x[1])
        print(f"  Found Type A Photo/Video icon: bounds={type_a_candidates[0][0].bounds()}")
        return type_a_candidates[0][0]
        
    return None

def find_publish_button(d):
    print("Searching for publish/post button...")
    for node in d(descriptionMatches='(?i).*(\u0110\u0103ng|Post|Publish).*'):
        print(f"  Found button by description: {node.info.get('contentDescription')}")
        return node
    for node in d(textMatches='(?i).*(\u0110\u0103ng|Post|Publish).*'):
        print(f"  Found button by text: {node.info.get('text')}")
        return node
        
    width, height = d.info['displayWidth'], d.info['displayHeight']
    candidates = []
    for node in d(clickable=True):
        try:
            b = node.bounds()
            w, h = b[2] - b[0], b[3] - b[1]
            y1, x1 = b[1], b[0]
            is_top_right = (y1 <= 0.15 * height and x1 >= 0.55 * width and w <= 0.45 * width and h <= 0.12 * height)
            is_bottom_wide = (y1 >= 0.80 * height and w >= 0.75 * width and 0.02 * height <= h <= 0.12 * height)
            if is_top_right or is_bottom_wide:
                candidates.append((node, y1))
        except Exception:
            pass
            
    if candidates:
        candidates.sort(key=lambda x: x[1], reverse=True)
        print(f"  Found publish button candidate by layout: bounds={candidates[0][0].bounds()}")
        return candidates[0][0]
    return None

def test_flow():
    print(f"Connecting to device: {SERIAL}...")
    d = u2.connect(SERIAL)
    if not d.info:
        print("Failed to retrieve device info. Connection error.")
        return
        
    print(f"Device brand: {d.info.get('brand')}, model: {d.info.get('model')}")
    
    # 1. Push test image
    if not push_test_image(SERIAL, TEST_IMAGE_PATH):
        print("Failed to push test image.")
        return

    # 2. Force close Facebook Lite to start fresh
    print("Force closing Facebook Lite for clean start...")
    subprocess.run(["adb", "-s", SERIAL, "shell", "am", "force-stop", "com.facebook.lite"])

    # 3. Open group URL
    print(f"Opening link: {GROUP_URL}")
    target_pkg = None
    # Check if com.facebook.lite is installed
    res = subprocess.run([
        "adb", "-s", SERIAL, "shell", "pm", "list", "packages", "com.facebook.lite"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if "com.facebook.lite" in res.stdout:
        target_pkg = "com.facebook.lite"
        print("Facebook Lite detected, will launch directly.")
    else:
        print("Facebook Lite not detected, opening default browser view.")
        
    cmd = ["adb", "-s", SERIAL, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GROUP_URL]
    if target_pkg:
        cmd.extend(["-p", target_pkg])
    subprocess.run(cmd)
    
    print("Waiting 5 seconds for page to load...")
    time.sleep(5.0)
    
    # 3. Find and click Bạn đang nghĩ gì / Bạn viết gì đi
    elem = find_write_post_box(d)
    if elem is None:
        print("ERROR: Could not find write post box on screen!")
        return
        
    print("Clicking write post box...")
    elem.click()
    print("Waiting 3 seconds for compose screen...")
    time.sleep(3.0)
    
    # 4. Fill text
    print("Entering content...")
    input_field = find_compose_input_field(d)
    if input_field is not None:
        input_field.set_text("Hello PhoneFarm Automation! Test posting flow...")
    else:
        print("  Composer input field not matched, fallback typing into active focused element...")
        d(focused=True).set_text("Hello PhoneFarm Automation! Test posting flow...")
    time.sleep(2.0)
    
    # 5. Hide keyboard
    print("Checking keyboard visibility...")
    res_kb = subprocess.run(['adb', '-s', SERIAL, 'shell', 'dumpsys', 'input_method'], stdout=subprocess.PIPE, text=True)
    if 'mInputShown=true' in res_kb.stdout:
        print("Dismissing keyboard...")
        d.press("back")
        time.sleep(1.5)
    else:
        print("Keyboard is not showing. Skipping back press.")
    
    # 6. Click photo video button
    elem_media = find_photo_video_button(d)
    if elem_media is None:
        print("ERROR: Could not find Photo/Video button!")
        return
        
    print("Clicking Photo/Video button...")
    elem_media.click()
    print("Waiting 3 seconds for gallery to load...")
    time.sleep(3.0)
    
    # 7. Select image
    print("Selecting 1 photo...")
    if not select_photos(d, 1):
        print("ERROR: Failed to select photos!")
        return
    time.sleep(2.0)
    
    # 8. Click Next/Done to add photo to composer
    print("Clicking Next/Done...")
    elem_done = None
    for val in ["Tiếp", "Next", "Xong", "Done", "Tiếp tục"]:
        if d(text=val).exists:
            elem_done = d(text=val)
            break
        elif d(description=val).exists:
            elem_done = d(description=val)
            break
            
    if elem_done is not None:
        elem_done.click()
        print("Waiting 2.0s for photo to load in composer...")
        time.sleep(2.0)
    else:
        print("  Warning: Next/Done button not found, hoping photo is added automatically or manually done.")
            
    # 9. Click Publish / Post button
    elem_post = find_publish_button(d)
    if elem_post is None:
        print("ERROR: Could not find Post/Đăng button!")
        return
        
    print("Clicking Post/Đăng button...")
    # Since this is a test, let's click it to verify it goes through!
    elem_post.click()
    print("Waiting 5 seconds for posting to complete...")
    time.sleep(5.0)
    print("SUCCESS: Post flow test completed!")

if __name__ == "__main__":
    test_flow()
