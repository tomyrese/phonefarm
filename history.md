# History of Modifications - PhoneFarm Project

This document tracks the evolution, feature implementations, layout optimizations, and bug fixes for the **PhoneFarm** Android automation framework.

---

## Core Features & Architecture

### 1. Modern Dark UI & Layout System
* **Premium Cybernetic Theme:** Implemented a unified dark stylesheet (`#080c14` background, glassmorphism cards, customized scrollbars, tables, and dropdowns).
* **Responsive Layouts:** Supports maximized startup (`showMaximized`) and scales gracefully down to `1024x700`.
* **Visual Device Grid:** A dynamic scrollable grid displaying real-time screen captures and control badges for all connected phones.
* **Component Optimization:** Re-architected container widgets using QFormLayout and explicit column sizing to prevent layout clipping and flickering.

### 2. Multi-Device Control & Sync Engine
* **Concurrent Execution:** Run scripts and D-Pad controls on multiple selected devices in parallel via `asyncio.gather`.
* **Direct Mirroring (Direct Control):** Replicates real-time screen clicks and text input propagation from the GUI viewer to all selected devices.
* **Task Distributor (Chia đều URL):** Automatically distributes lists of target URLs to connected devices round-robin.
* **Refresh Worker Optimization:** Uses a `ThreadPoolExecutor` to retrieve screens concurrently, limiting heavy XML dumps only to the actively inspected device.

### 3. Smart Automation & State Detection
* **Resolution-Independent Heuristics:** Employs relative percentage-based coordinate fallbacks to locate UI buttons (Like, Comment, Join Group, Send Message) on custom app layouts like Facebook Lite.
* **Toggle Avoidance (Skip Click):** Scans the layout tree or uses HSV-based color check fallbacks (detecting blue active highlight state via OpenCV) to skip clicking already liked posts, followed pages, or joined groups.
* **Non-Blocking Threading:** Offloads ADB shells and uiautomator2 interactions to background threads (`asyncio.to_thread`) to maintain UI responsiveness.
* **Smart Keyboard Handling:** Automatically hides the virtual keyboard immediately after entering text to prevent keystroke enter propagation from inserting unwanted newlines.

### 4. Functional Automation Templates
* **Auto Poster (Non-AI):** Form layout for publishing posts with local image queues (user-ordered), emojis, and rich Unicode text styling (Bold, Italic, Underline).
* **Messenger Sender:** Sends multiple messages from a `.txt` file with configurable delays.
* **Group Joiner & Newsfeed Interaction:** Runs automated tasks over lists of URLs loaded from local text files.

---

## Changelog

### Date: 2026-06-05 (Project Cleanup & Junk Files Removal)
* **Cleaned up Workspace and Scratch Directories:**
  - Deleted all temporary files (including `.png`, `.xml`, and `.txt` files) in the `scratch/` directory while keeping all Python test scripts (`.py`).
  - Cleared/emptied the framework execution log file `logs/app.log`.
  - Recursively cleaned up all `__pycache__` directories in the workspace.
* **Tracking Data:**
  - Added files: None
  - Modified files: [history.md](file:///d:/Code/phoneFarm/history.md)
  - Deleted files: `scratch/all_nodes.txt`, `scratch/compose_dump.xml`, `scratch/screen.png`, `scratch/screen_after_click.png`, `scratch/screen_after_click.xml`
  - Commands executed: `Remove-Item -Path scratch\*.png, scratch\*.xml, scratch\*.txt -Force; Get-ChildItem -Path . -Filter "__pycache__" -Recurse -Directory | Remove-Item -Recurse -Force; Clear-Content -Path logs\app.log`
  - Bugs found: None
  - Fixes applied: None
  - Remaining issues: None

### Date: 2026-06-05 (Facebook Auto-Posting Fixes & Robust Keyboard/Gallery Elements)
* **Implemented Safe Keyboard Dismissal (`hide_keyboard`):**
  - Added a new `hide_keyboard` step type and ActionExecutor helper that queries the device soft keyboard state using `adb shell dumpsys input_method` and only presses `back` if the keyboard is actually showing. This prevents the script from accidentally dismissing the entire compose screen activity on devices where the keyboard does not automatically open or is handled transparently.
* **Upgraded Gallery Thumbnail Selection & Camera Skip:**
  - Expanded `select_photos` in both the framework engine and python script template to match `android.widget.FrameLayout` alongside `android.view.ViewGroup` gallery elements.
  - Implemented bounds checking (`b[0] < 50` and `b[1] < 200`) to detect and skip the system Camera shortcut button (top-left tile of the grid) so that actual photos are chosen instead of opening the device camera app.
* **Accented Done Button Selector Matching:**
  - Replaced the regex-based `textMatches` Done button check with exact string lookups (`Tiếp`, `Next`, `Xong`, `Done`, `Tiếp tục`) using both text and description checks to prevent unicode matching issues in uiautomator2's Java regex engine.
* **Tracking Data:**
  - Added files: None
  - Modified files: [core/automation_engine.py](file:///d:/Code/phoneFarm/core/automation_engine.py), [core/action_executor.py](file:///d:/Code/phoneFarm/core/action_executor.py), [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py)
  - Deleted files: None
  - Commands executed: `python scratch/test_posting_flow.py`, `python scratch/dump_compose_page.py`, `python scratch/view_click_nodes.py`, `python scratch/take_screenshot.py`
  - Bugs found:
    1. Unconditional `d.press("back")` to dismiss the keyboard closed the compose screen activity when the keyboard was already hidden, returning the device to the feed page.
    2. Gallery photo matching failed on com.facebook.lite because gallery thumbnail elements are of class `android.widget.FrameLayout` rather than `android.view.ViewGroup`.
    3. Matching FrameLayouts caused the script to click the Camera shortcut tile at the top-left of the grid instead of actual images, opening the camera app.
    4. uiautomator2 Java regex failed to match unicode characters (e.g. `Tiếp`) with `textMatches`.
  - Fixes applied:
    1. Added ADB-based `input_method` state check before pressing `back` to hide the keyboard.
    2. Updated `className` to support matching both `ViewGroup` and `FrameLayout` in select_photos.
    3. Added bounds-based check to skip the camera shortcut cell.
    4. Swapped regex `textMatches` Done button checks with exact text/desc lookups.
  - Remaining issues: None

### Date: 2026-06-05 (Project Cleanup & Consolidation)
* **Consolidated SQLite Schema:**
  - Merged the schema for the `saved_workflows` table from `database/workflow_schema.sql` into the main `database/schema.sql` file. This guarantees a complete and working database initialization on fresh setup.
* **Deleted Redundant & Unused Files:**
  - Deleted the unused, empty database file `database/phonefarm.db`.
  - Deleted the redundant partial schema file `database/workflow_schema.sql` (after merging it into the main schema).
  - Recursively cleaned up all `__pycache__` directories in the workspace (`core/`, `database/`, and `ui/`).
  - Cleared the execution log output in `logs/app.log`.
* **Tracking Data:**
  - Added files: None
  - Modified files: [database/schema.sql](file:///d:/Code/phoneFarm/database/schema.sql)
  - Deleted files: `database/workflow_schema.sql`, `database/phonefarm.db`
  - Commands executed: `Remove-Item -Path database/workflow_schema.sql, database/phonefarm.db, logs/app.log -Force`, `Clear-Content -Path logs/app.log`, `Get-ChildItem -Path . -Filter "__pycache__" -Recurse -Directory | Remove-Item -Recurse -Force`
  - Bugs found: None
  - Fixes applied: None
  - Remaining issues: None

### Date: 2026-06-05 (Location Misclick Correction & Group Page Write Box Heuristics)
* **Prioritized Vertical Options Menu (Type B) over Horizontal Menu/Color Selectors (Type A):**
  - Resolved a bug where on the compose post screen, the background color selection blocks (such as the purple color block at `[105, 789][189, 873]`, centered at `(147, 831)`) matched the Type A horizontal toolbar button checks when the keyboard is closed. Because Type A was prioritized, the engine clicked the background color selector, which applied a background color to the post and disabled/hid the "Ảnh/video" (Photo/video) option from the menu, subsequently leading to misclicks on "Thêm vị trí" (Location) or other adjacent options.
  - Re-prioritized the fallback checks: the engine now prefers Type B candidates (vertical options list rows, which is explicit and 100% correct if present) and only falls back to Type A candidates (horizontal toolbar buttons) if no vertical options list rows are found.
* **Expanded Group Page Write Box Heuristics:**
  - Expanded the `y1` upper limit parameter of `is_write_box` in both [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) and [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py) from `0.75 * height` to `0.85 * height`. This allows the write box to be successfully identified on Facebook group home pages where the box is pushed further down by group headers, cover photos, or "Join Group" buttons.
* **Tracking Data:**
  - Added files: None
  - Modified files: [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py), [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py)
  - Deleted files: None
  - Commands executed: `python -m py_compile core/ui_tree_parser.py ui/script_page.py`, `python -c "import shutil, pathlib; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"`
  - Bugs found:
    1. Background color selection blocks (which are ViewGroups with no text/desc) matched the bounds constraints for Type A horizontal buttons when keyboard was closed, leading the engine to click them, apply a background color, hide the Photo/Video button, and then click on Location instead.
    2. Write box height limit `y1 <= 0.75 * screen_height` was too restrictive, failing to match the compose post box on group pages when pushed down to `y1 = 1034` (0.65x - 0.78x screen height).
  - Fixes applied:
    1. Swapped fallback candidate priority to check and return Type B (vertical list rows) before checking Type A (horizontal buttons).
    2. Increased `is_write_box` vertical check range limit from `0.75 * height` to `0.85 * height` in `ui_tree_parser.py` and `ui/script_page.py`.
  - Remaining issues: None

### Date: 2026-06-05 (Photo Selection, Keyboard Overlap & Location Misclick Fixes)
* **Fixed Option Toolbar Container Click Overlap (Location Button Misclick):**
  - Resolved a layout matching conflict where the wide container parent of the horizontal options toolbar (bounds `[0, 789][720, 831]`, `w = 720`, `h = 42`) matched the Type B vertical option item criteria and had the same vertical `y1` start coordinate as the horizontal icons. Because it was the parent, it came first in the XML tree, sorted first, and was clicked at its center `(360, 810)` which falls directly on the "Location" icon.
  - Implemented Type-prioritized candidate matching: categorized Type A (toolbar icons) and Type B (list rows) separately in both [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) and [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py). The fallback now prioritizes and returns Type A candidates first, and only falls back to Type B candidates if no horizontal toolbar icons are found on the screen, successfully preventing misclicks on Location.
* **Fixed Photo/Video Button Selector Matching:**
  - Narrowed the fallback `is_type_a` horizontal bounds `x1` range check in both [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) and [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py) from `0.08 * screen_width <= x1 <= 0.25 * screen_width` to `0.10 * screen_width <= x1 <= 0.22 * screen_width`. This correctly isolates the Photo/Video button (index 1 in the options toolbar) and prevents misclicks on the adjacent Camera icon (index 0, starting at `x1 <= 0.09`) and subsequent buttons (starting at `x1 >= 0.23`) on Samsung and other Android layouts.
* **Integrated Keyboard Dismissal in Posting Flow:**
  - Added a keyboard-dismiss step (pressing `"back"` with a 1.5s delay) before clicking the Photo/Video button in both the UI canvas step generator and the Python standalone code generator in [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py). This dismisses the virtual keyboard to fully expose the compose options bar and prevent coordinate clicks from being intercepted by the keyboard overlay.
* **Fixed Photo Thumbnail Selection and Bounds Call Bug:**
  - Fixed a critical bug in `_select_photos_action` in [core/automation_engine.py](file:///d:/Code/phoneFarm/core/automation_engine.py) (and the corresponding template function in [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py)) where `node.bounds` was called as a property instead of a method (`node.bounds()`). This was throwing a method non-subscriptable exception, which was caught silently, resulting in zero image clicks.
  - Lowered the gallery header skip threshold in `_select_photos_action` from `b[1] < 200` to `b[1] < 140`. This prevents skipping the entire first row of photo thumbnails in the gallery grid (which starts exactly at `y1 = 140` on 720p layouts).
* **Tracking Data:**
  - Added files: None
  - Modified files: [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py), [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py), [core/automation_engine.py](file:///d:/Code/phoneFarm/core/automation_engine.py)
  - Deleted files: None
  - Commands executed: `python -m py_compile core/ui_tree_parser.py ui/script_page.py core/automation_engine.py`, `py scratch_verify_photo_flow.py`, `py scratch_verify_long_text_match.py`
  - Bugs found:
    1. The Photo/Video button fallback matched the leftmost Camera button when margins/padding shifted the Camera icon to `x1 >= 0.08 * screen_width`.
    2. Keyboard overlap covered the bottom composer options, preventing the Photo/Video button from being clicked directly when keyboard is open.
    3. `node.bounds` was accessed as a property instead of a method call `node.bounds()`, throwing an exception that was silently ignored.
    4. Gallery header skip threshold `b[1] < 200` was too high, skipping the entire top row of photo thumbnails starting at `y1 = 140`.
    5. The parent options bar container view matched Type B vertical item checks and had the same vertical `y1` position as the toolbar icons. Because it was the parent, it sorted first and was clicked at its center `(360, 810)`, triggering a Location misclick.
  - Fixes applied:
    1. Adjusted horizontal search range of `is_type_a` to `0.10 * width <= x1 <= 0.22 * width`.
    2. Injected a `press_back` action right before clicking the Photo/Video button to hide the keyboard.
    3. Corrected `node.bounds` to `node.bounds()` in all select actions and search fallbacks.
    4. Lowered header skip threshold to `b[1] < 140`.
    5. Prioritized Type A candidates over Type B candidates so that container clicks are ignored when toolbar icons are visible.
  - Remaining issues: None

### Date: 2026-06-05 (Write-Post Dimension Heuristics & Overlay Bug Fix)
* **Fixed uiautomator screen height detection bug:**
  - Resolved an overlay issue in [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) where screen dimensions defaulted to the bounds of the first child of the `<hierarchy>` node, which was often the status bar overlay (`[0,0][720,45]`), resulting in a parsed screen height of `45` and breaking all relative coordinate constraints.
  - Implemented a robust dimension-checking algorithm that iterates through all child window nodes of the root hierarchy to select the child node with the largest bounding area, successfully matching the main application window layer (e.g. `[0,0][720,1600]`).
* **Optimized Auto Poster Matching Heuristics:**
  - Relaxed the write post box width constraint from `w >= 0.80 * screen_width` to `w >= 0.65 * screen_width` and expanded the y-coordinate range from `y1 <= 0.65 * screen_height` to `y1 <= 0.75 * screen_height`. This correctly identifies the write-post container when it is positioned next to an avatar/icon row on Facebook Lite.
  - Refined the `is_write_box` heuristics to avoid matching wide sticky/floating "Tham gia nhóm" (Join Group) buttons at the bottom of the screen. By requiring the start position `x1 >= 0.06 * screen_width` (since the write box is always pushed right by the profile avatar) and capping width `w <= 0.90 * screen_width`, full-width join buttons are cleanly filtered out.
  - Added support for `android.view.View` in the compose input field class name check (which previously only matched `ViewGroup` and `EditText`), covering all Facebook Lite variations.
  - Implemented Fallback 8 (`Photo/Video button fallback`) in [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) and added a corresponding `find_photo_video_button(d)` helper in [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py) templates. This matches either the leftmost icon in the composer's horizontal options bar or the topmost wide list item in the vertical options menu when elements lack text or descriptions on Facebook Lite, successfully resolving gallery-opening failures.
  - Loosened top-right header publish button constraints in both [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) and [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py) code generator template to prevent false negative timeouts on 720p layouts.
  - Expanded the `is_action_keyword` exact-match list in [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) to include `"post"`, `"đăng"`, `"publish"`, `"send"`, and `"gửi"`. This prevents substring matches (e.g., matching `"post"` in `"posting"` inside the typed content text) from falsely selecting the input field as the publish button.
* **Tracking Data:**
  - Added files: None
  - Modified files: [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py), [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py)
  - Deleted files: None
  - Commands executed: `python -m py_compile core/ui_tree_parser.py ui/script_page.py`, `python scratch/test_find_nodes.py`, `python scratch/test_end_to_end.py`
  - Bugs found:
    1. Root children bounds traversal matched index 0 (the status bar overlay `[0,0][720,45]`), leading to a wrong screen height of 45 and breaking all relative checks.
    2. Write box width `502` is only ~70% of screen width `720` due to surrounding avatar/icon widgets, failing the `w >= 0.80` check.
    3. The compose input field class name on Facebook Lite is `android.view.View`, failing the `ViewGroup`/`EditText` checks.
    4. The top-right publish button started at `57.6%` width and was `40%` wide on 720p, failing the `x1 >= 0.75` and `w <= 0.3` checks.
    5. Action word matching for `"post"` allowed substring matches, matching `"posting"` inside the typed compose text and picking it as the publish button.
  - Fixes applied:
    1. Parsed largest area child bounds for screen resolution.
    2. Loosened write box and publish button width/coordinate checks.
    3. Added `android.view.View` to compose input constraints.
    4. Excluded post/đăng/publish/send/gửi action words from substring checks.
  - Remaining issues: None

### Date: 2026-06-05 (Auto Poster Multi-Group & Misclick Fix)
* **Upgraded Auto Poster for Multi-Group Posting:**
  - Replaced the single-line `QLineEdit` for URLs (`self.f5_url`) with a spacious multi-line `QTextEdit` component limited to `80px` height. This allows users to paste multiple group URLs directly or type them line-by-line, in addition to loading from a `.txt` file.
  - Updated both `get_steps_for_template()` and the Python code generator (`generate_python_code()`) to read from `self.f5_url.toPlainText().strip()`, parsing each newline-separated URL and processing them sequentially in the automation sequence.
* **Fixed Facebook Group Write-Post Misclick:**
  - Added `"Bạn viết gì đi..."` and `"Bạn viết gì đi"` options to the Auto-Poster click and input selectors, covering standard Facebook Lite group posting buttons.
  - Refined the heuristic `Send / Publish Comment Button` fallback in [ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) to ignore queries related to post creation (containing `"nghĩ gì"`, `"write something"`, `"tạo bài"`, `"public post"`, `"viết gì đó"`, `"viết gì đi"`). This stops the fallback logic from falsely triggering on posts below the header when the write-post button text doesn't exactly match the options.
  - Added a dedicated `Create Post / Write Post Box` fallback (Fallback 7) in [ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) that detects the clickable inner composer text box `ViewGroup` by checking relative dimensions (`50% - 85% width`, `2% - 12% height`, `10% - 75% vertical y offset`, `8% - 35% left x offset`) when search results are empty. This isolates the actual write post box and filters out wide full-screen containers like group cover/title cards and posts below. This makes the script backward-compatible even if users run older saved canvas workflows without re-generating the steps.
  - Excluded post-creation queries from the `Comment Input Field fallback` (Fallback 1) as well, preventing it from falsely triggering on the text `"Tạo bài viết..."` (which contains `"viết..."`).
  - Corrected screen size extraction in [ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) to fall back to the first child's bounds when the root `<hierarchy>` node has empty dimensions. This resolves a logical-to-physical bounds mismatch (e.g. 720 vs 1080) that caused layout dimensions threshold checks to fail.
* **Fixed Compose Screen Text Input & Post Button Matching:**
  - Refined Fallback 7 (`Create Post / Write Post Box / Compose Input Field fallback`) in [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) to also detect the Compose Input Field on the editing screen. If the node matches larger editing screen dimensions (`width >= 85%`, `height 15% - 45%`, `y1 8% - 25%`), it is prioritized and returned immediately.
  - Added a dedicated `Post Publish Button` fallback (Fallback 2, shifting subsequent indices) in [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py) that targets either the top-right header action button or the wide blue bottom compose publish button. Added exclusions to prevent false positive matches on post-creation queries.
* **State-Aware Page Resolution for Composer Search:**
  - In [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py), updated Fallback 7 to be state-aware. It checks for the presence of a Group Write Post Box on the screen to determine the page state (Group Home vs Compose Screen). This prevents the Compose Input Field heuristic from falsely matching the group header info card (`[0,135][720,512]`) on the Group Home page.
  - Updated the standalone script code generator in [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py) to use these same robust constraints.
* **Upgraded Standalone Generated Code for Dynamic Element Identification:**
  - In [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py), updated the standalone Python code generator for the Auto-Poster to define and use `find_write_post_box()`, `find_compose_input_field()`, and `find_publish_button()` helper functions in the output script.
  - This ensures that if the text matching fails (e.g. on Facebook Lite), the script dynamically scans the current device screen layout and retrieves the correct node element to click or input text on, instead of relying on hardcoded coordinates or crashing.
* **Tracking Data:**
  - Added files: None
  - Modified files: [ui/script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py), [core/ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py)
  - Deleted files: None
  - Commands executed: `python -m py_compile core/ui_tree_parser.py ui/script_page.py`, `python scratch/test_new_constraints.py`, cache clearing `python -c "import shutil, pathlib; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"`
  - Bugs found:
    1. The auto-poster misclicked on the post below because the group write-post button's text ("Bạn viết gì đi...") was missing from the selector list, and the empty search result triggered the comment-send fallback (since the query contained "post" from "Create a public post").
    2. The root `<hierarchy>` node bounds are empty, causing fallback bounds checks to compare physical display bounds (1080) against logical XML bounds (720).
    3. The word `"viết..."` inside the Comment Input fallback condition matched the query text `"Tạo bài viết..."`, triggering a comment box search at the bottom of the screen.
    4. In Facebook Lite, the compose screen text area has empty text and description, causing Step 7 (Input post content) to time out or falsely match bottom option panels via Fallback 7.
    5. The post publish button ("Đăng") on the compose screen has empty text/description, which was falsely matched by Fallback 3 (Comment Send Button) because comment queries contain "post" and didn't exclude compose-specific contexts.
    6. The group header container (`[0,135][720,512]`) on the Group Home Page matched the large Compose Input Field dimension constraints, causing the script to click it and open the Group Info page.
  - Fixes applied:
    1. Added "Bạn viết gì đi..." and "Bạn viết gì đi" to selectors.
    2. Modified the fallback condition in `ui_tree_parser.py` to check for and bypass post creation keywords.
    3. Integrated compose text field heuristic (dimensions checking) into Fallback 7 to prioritize it when on the compose screen.
    4. Added a dedicated Post Publish Button fallback with top-right/bottom-wide constraints, ordered before comment send buttons, and excluded post-creation queries from it.
    5. Implemented state-aware resolution in Fallback 7: if a node matching the Group Write Post Box is found, we confirm we are on the Group Home page and click it; otherwise, we are on the Compose Screen and find the text field.
  - Remaining issues: None

### Date: 2026-06-04 (9Router AI Comment Integration for Post Interaction)
* **Integrated 9Router AI Commenting Flow:**
  - Added new configuration options in [settings_page.py](file:///d:/Code/phoneFarm/ui/settings_page.py) (API Key, Base URL defaulted to `http://localhost:20128/v1` for local routing, Model/Combo selection) and a "Check Connection & Load Combos" button which dynamically validates connectivity and populates available models from the 9Router proxy endpoint.
  - Added `Bình luận bằng AI (9Router)` checkboxes to both Facebook Auto (Full) and Facebook Tương tác bài viết (Newsfeed) forms in [script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py). Checking this disables static comment inputs.
  - Programmed the script generator to output `ai_comment` step types when the AI option is enabled.
* **Core Automation AI Support:**
  - Added `get_post_description()` in [action_executor.py](file:///d:/Code/phoneFarm/core/action_executor.py) which scans the screen UI tree, ignores common interface text, and extracts the main post text content.
  - Added `generate_ai_comment(post_desc)` in [action_executor.py](file:///d:/Code/phoneFarm/core/action_executor.py) which makes a secure request to the configured 9Router base URL, checks connection via `/models` first, and asks the AI model to generate a natural Vietnamese comment.
  - Implemented the `"ai_comment"` step execution handler in [automation_engine.py](file:///d:/Code/phoneFarm/core/automation_engine.py) to orchestrate extracting the description, requesting the comment, focusing the text input field, typing the comment, submitting it, and closing the comments panel.
* **Tracking Data:**
  - Added files: None
  - Modified files: [settings_page.py](file:///d:/Code/phoneFarm/ui/settings_page.py), [script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py), [action_executor.py](file:///d:/Code/phoneFarm/core/action_executor.py), [automation_engine.py](file:///d:/Code/phoneFarm/core/automation_engine.py)
  - Deleted files: None
  - Commands executed: `python -m py_compile ui/settings_page.py core/action_executor.py`, `python scratch/test_fallback_copy.py`
  - Bugs found:
    1. The 9Router AI connection test thread was stuck/frozen on "Testing connection...". This occurred because `QTimer.singleShot` was scheduled from a standard `threading.Thread` without a Qt event loop, preventing the response/error handler callbacks from ever firing.
    2. When `"stream": False` was requested, the local 9Router proxy gateway hung and timed out because it was designed for streaming.
    3. When `"stream": True` was requested, calling `res.json()` failed with a decoding error because the response type was an SSE stream (`text/event-stream`).
    4. Reasoning AI models (like DeepSeek R1) returned output containing `<think>...</think>` internal reasoning thoughts, which would be directly typed as comments.
    5. Facebook Lite system/overlay headers like `"Lite notification: ..."` were extracted as the post description since they were longer than other layout text nodes.
    6. Intent launching (`am start`) for Facebook share URLs without the `-p` package constraint flag caused intent resolvers to display application choosing dialogs, which timed out and redirected users to the system home launcher screen instead of Facebook Lite.
    7. Facebook Lite does not expose text or description strings for posts inside the standard uiautomator accessibility hierarchy dump (all layout views contain empty strings), rendering the standard text search method ineffective on Facebook Lite.
  - Fixes applied:
    1. Replaced `threading.Thread` and `QTimer.singleShot` in `test_ai_connection()` with a custom `ConnectionTestWorker` class inheriting from `QThread`, using a `pyqtSignal` to safely notify the main GUI thread when the models are loaded or when a connection check fails.
    2. Enabled `"stream": True` in `generate_ai_comment()` payload and implemented a line-by-line SSE stream parser utilizing `res.iter_lines()` and `json.loads()` to reconstruct the text, falling back to JSON parsing if the response content type is standard `application/json`.
    3. Added string operations and regex to strip `<think>...</think>` reasoning tags and unclosed `<think>` prefixes from the AI output.
    4. Added `"lite notification"`, `"facebook lite"`, `"đang hoạt động"`, and `"active now"` to the `ignore_keywords` list in `get_post_description()` to bypass system notification overlays.
    5. Appended `-p <package_name>` package constraint arguments to the intent launch command (`am start`) in `open_link` to guarantee direct foreground launching of the correct target app package.
    6. Refactored `get_post_description()` to identify the coordinates of the first wide description container below the post header, perform a 1.5s long-click, click the relative coordinates of the "Copy text" popup menu, and retrieve the full post text securely via the device clipboard.
  - Remaining issues:
    1. After `set_text` succeeded for the comment text, the automation could not click the send button — the button was icon-only (no text in Facebook Lite) and a `press("back")` call after typing was dismissing the comment input bar entirely, hiding both the send button and the typed text.
  - Follow-up fixes (2026-06-05):
    8. `press("back")` after `set_text` in the `input` action path was collapsing the FB Lite comment bar, making the send button disappear from the UI tree.
    9. The fallback heuristic in `UITreeParser.find_nodes` (section 2 — Send button fallback) was never reached because the bar was already collapsed before the 10-second search timeout began.
  - Follow-up fixes applied (2026-06-05):
    7. Removed the `self.driver.d.press("back")` keyboard-hide call from the `input` action in [action_executor.py](file:///d:/Code/phoneFarm/core/action_executor.py) so the keyboard and comment bar remain open after text is set.
    8. Replaced the 10-second `find_and_act` send button search in [automation_engine.py](file:///d:/Code/phoneFarm/core/automation_engine.py) with a direct `press_enter` call (submits the comment via the keyboard Enter key), with the position-based send button search as a fallback only if Enter fails.

### Date: 2026-06-04 (Dashboard Spacing & Device Table Redesign)
* **Separated Dashboard Explorer and Log Viewer Cards:**
  - Added programmatic call to `splitter.setHandleWidth(16)` inside the `DashboardPage` constructor in [main_window.py](file:///d:/Code/phoneFarm/ui/main_window.py). This allocates a physical 16px horizontal spacing gap for the splitter handle, preventing the database and log panel borders from sticking together.
  - Retained the transparent background styling on the horizontal splitter handle to ensure that the main window's background color is visible through the gap, resulting in a floating-card layout.
* **Redesigned Device Manager Table (Premium Dashboard Look):**
  - Programmatically generated a minimalist phone outline icon (`phone_icon.png`) in `MainWindow.init_ui()` in [main_window.py](file:///d:/Code/phoneFarm/ui/main_window.py).
  - Integrated the phone icon next to capitalized model names in `DeviceNameWidget` in [device_page.py](file:///d:/Code/phoneFarm/ui/device_page.py).
  - Replaced raw cell text items for Serial, Android version, Resolution, and Battery with custom widgets: `MonospaceTagWidget` for serials, and custom-styled translucent `BadgeWidget` and `BatteryBadgeWidget` pills that match modern SaaS palettes.
  - Redesigned `StatusBadgeWidget` as a colored status pill with a border and interior dot container.
  - Explicitly aligned the table header items to match their cell content alignments (left-aligned for Device and Serial; centered for Android, Resolution, Battery, Status, Actions) to eliminate empty gaps and visual mismatch.
  - Configured specific default column widths and set the Device column to stretch, giving a balanced screen layout.
* **Tracking Data:**
  - Added files: None
  - Modified files: [main_window.py](file:///d:/Code/phoneFarm/ui/main_window.py), [device_page.py](file:///d:/Code/phoneFarm/ui/device_page.py)
  - Deleted files: None
  - Commands executed: None
  - Bugs found:
    1. The SQLite Database Explorer and System Log Viewer panels inside the Dashboard splitter were sticking together due to the default small horizontal splitter handle width.
    2. The Device Manager table headers were centered while cell contents were left-aligned or squished on wide screens, creating visual misalignment.
    3. Device details cells used basic unstyled white text, detracting from the premium design.
  - Fixes applied:
    1. Set the splitter handle width to 16px programmatically in `main_window.py`.
    2. Explicitly aligned table headers to match cell layouts and set column widths.
    3. Replaced raw strings with custom styled PyQt widgets (pills, badges, monospace tag blocks, and brand icon).
  - Remaining issues: None

### Date: 2026-06-04 (UI Spacing Standardization & Chevron Dropdown Fixes)
* **Programmatic Down-Chevron Drawing & Styling:**
  - Added code to `MainWindow.init_ui()` to draw an antialiased down-chevron arrow (`down_arrow.png`) in color `#9CA3AF` using a custom `QPainter` pathway on startup.
  - Linked the generated PNG asset to `QComboBox::down-arrow` stylesheets in `main_window.py`, `settings_page.py`, and `script_page.py` using explicit file paths. This replaces custom borders that failed to render correctly on Windows with a crisp, cross-platform downward chevron icon.
* **Standardized Layout Spacing and SaaS Margins:**
  - Increased top-level widget margins from 10px/15px to a spacious SaaS standard of 20px/24px across the entire application interface.
  - Device Page: Increased margins to 24px and spacing to 16px, toolbar spacing to 12px, grid card spacing to 20px, and maximum device table height to 240px to fit more devices cleanly.
  - UI Inspector Page: Increased main margins to 20px and spacing to 12px. Set inner card margins (properties, presets, workflows, saved list) to a spacious 16px.
  - Scripts Page: Increased main layout margins/spacing to 20px, configuration left layout margins to 20px and spacing to 16px, and step configuration QFormLayout vertical spacings from 8px to 12px.
  - Dashboard Page: Increased stats panel margins to `24, 20, 24, 20` and layout spacing to 32px, and database explorer/logs cards padding to 20px.
* **Restricted Settings Inputs Width:**
  - Placed a `setMaximumWidth(480)` limit on text input elements and combobox widgets on the Settings page to prevent them from stretching to the full width of widescreen displays, keeping them balanced and readable.
* **Tracking Data:**
  - Added files: None
  - Modified files: [main_window.py](file:///d:/Code/phoneFarm/ui/main_window.py), [device_page.py](file:///d:/Code/phoneFarm/ui/device_page.py), [inspector_page.py](file:///d:/Code/phoneFarm/ui/inspector_page.py), [settings_page.py](file:///d:/Code/phoneFarm/ui/settings_page.py), [script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py)
  - Deleted files: None
  - Commands executed: `py .\main.py`
  - Bugs found:
    1. Border-based downward triangles on QComboBox::down-arrow rendered as clipped minus signs or grey blocks on Windows.
    2. Input widgets on settings page stretched to the full horizontal width of maximized screens.
    3. Layout elements and forms had cramped spacing and margins.
    4. Double stylesheet setting call on `tpl_combo` inside `ui/script_page.py` caused a Qt stylesheet parsing warning due to unformatted `%s` value during the first call.
  - Fixes applied:
    1. Generated a custom chevron PNG asset programmatically and loaded it inside combobox down-arrow stylesheets.
    2. Added a 480px width constraint on settings inputs.
    3. Increased layout margins to 20px/24px, spacing to 12px/16px, and form spacing to 12px.
    4. Formatted the stylesheet string with the chevron path directly in a single `setStyleSheet` call on `tpl_combo`.
  - Remaining issues: None

### Date: 2026-06-04 (UI Inspector Layout Realignment & Spacing Fixes)
* **Reorganized UI Inspector Header Layout:**
  - Placed the checkboxes (`Tự động làm mới`, `Đồng bộ bước`, `Chia đều URL`, `Điều khiển trực tiếp`) into a dedicated styled horizontal `QFrame` toolbar underneath the title. This prevents them from overlapping with the main title block and manually-refresh button, eliminating text truncation on smaller screens.
* **Separated D-Pad Remote Controls and Action Helpers:**
  - Kept the remote navigator D-Pad as a clean 3-column button grid.
  - Moved the text-labeled helper action blocks (`Cuộn Lên ⇡`, `Cuộn Xuống ⇣`, `+ Phím Block`, `+ Cuộn Block`) to a separate 2-column grid layout below the D-Pad, preventing their labels from being clipped or truncated.
* **Expanded Action Presets to 2-Column Grid Layout:**
  - Re-arranged modular preset button boxes (`Mở Link`, `Like / Thích`, `Theo dõi`, `Cuộn xuống`, `Bình luận`, `Gửi / Đăng`, `Delay`, `FB Auto`) from a 4-column layout into a 2-column layout. This increases horizontal space from ~70px to ~140px per button, resolving Vietnamese label clipping.
* **Optimized Execution Action Button Layout:**
  - Grouped buttons (`Chạy kịch bản`, `Dừng`, `Lưu`, `Xóa tất cả`, `Xóa khối đã chọn`) in double-button rows, and placed the critical `🗑 Xóa khối đã chọn` button on its own full-width row, giving them sufficient space and avoiding text clipping.
* **Tracking Data:**
  - Added files: None
  - Modified files: [inspector_page.py](file:///d:/Code/phoneFarm/ui/inspector_page.py)
  - Deleted files: None
  - Commands executed: `py .\main.py`
  - Bugs found:
    1. UI Inspector header checkboxes, D-Pad block builders, Action Presets, and main execution buttons were placed in extremely tight horizontal layouts, causing Vietnamese texts to be heavily truncated (like `Tự động lấ`, `Cuộn xu`, `Xóa khối c`).
  - Fixes applied:
    1. Reorganized header layout to place checkboxes in their own dedicated horizontal row/frame.
    2. Restructured action grids, moving buttons from 4-column configurations to wider 2-column layouts.
    3. Placed execution controls in 2-button rows and full-width rows.
  - Remaining issues: None

### Date: 2026-06-04 (UI Consolidation & Dropdown Styling Fixes)
* **Merged Dashboard, Logs, and Database Pages:**
  - Redefined `DashboardPage` layout to incorporate a top-level stats overview card, and a bottom horizontal `QSplitter`.
  - Left panel of the splitter features an SQLite Database Explorer table displaying dynamic rows from the SQLite `saved_workflows` table with a manual refresh button.
  - Right panel of the splitter features a live System Log Viewer console (`QTextEdit`) registered directly to the framework's `LogManager` via a thread-safe `pyqtSignal` trigger, alongside a "Clear Console" button.
  - Deleted redundant standalone navigation options `"Logs"` and `"Database"` from the sidebar menu list and updated pages stacking mapping accordingly.
* **Fixed QComboBox Dropdown Styles:**
  - Standardized styling on the global stylesheet inside `ui/main_window.py` with proper padding (`padding: 6px 36px 6px 12px;`) to prevent text clipping.
  - Set `subcontrol-origin` and `subcontrol-position` on `QComboBox::drop-down` and styled the `QComboBox::down-arrow` subcontrol as a crisp css-drawn downward triangle to resolve clipped grey boxes on Windows.
  - Standardized custom combobox stylesheets in `ui/settings_page.py` (`theme_combo`, `log_level_combo`) and `ui/script_page.py` (`tpl_combo`, `f5_combo_fonts`, `f5_btn_emoji`) to ensure they use correct drop-down sub-control parameters and do not fallback to native Windows render clipping.
* **Tracking Data:**
  - Added files: None
  - Modified files: [main_window.py](file:///d:/Code/phoneFarm/ui/main_window.py), [settings_page.py](file:///d:/Code/phoneFarm/ui/settings_page.py), [script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py)
  - Deleted files: None
  - Commands executed: `py .\main.py`
  - Bugs found:
    1. QComboBox elements overridden with partial inline styles (e.g. settings page / script font/emoji dropdowns) had Windows native drop-down arrows rendered inside custom-sized boxes, causing clipped grey squares and misalignments.
    2. Logs and Database pages were separate from Dashboard, requiring navigation switching and showing static mock data.
  - Fixes applied:
    1. Added `QComboBox::drop-down` and `QComboBox::down-arrow` subcontrol styling to all custom dropdown stylesheets and the global stylesheet.
    2. Consolidated the views into a single unified Dashboard page using a horizontal QSplitter.
    3. Programmed Database Explorer to query real SQLite data from `saved_workflows` table, and Log Viewer to receive live logs from the framework's `LogManager` in a thread-safe signal handler.
  - Remaining issues: None

### Date: 2026-06-04 (Script Page Optimization & UI Freeze Prevention)
* **Adjusted Group Joiner Delays:** Reduced wait time for loading URLs from 4.0 seconds to 2.0 seconds in "FB Tham gia nhóm" template.
* **Increased Join Button Timeout:** Added an explicit 30.0-second timeout parameter for clicking the "Join Group" button to prevent premature timeouts.
* **Code Preview Timeout Support:** Updated the Python code generator in `ui/script_page.py` to use `elem.wait(timeout=...)` based on the step configuration.
* **Fixed UI Freeze During Script Execution:**
  - Kept `self.refresh_timer` running during script runs so screen updates are rendered live.
  - Modified `RefreshWorker` to skip heavy UI XML hierarchy dumps if a script is running, resolving uiautomator2/ADB congestion and preventing clicks from being missed.
* **Stabilized "Already Acted" Checking:**
  - Added a 2.0-second verification timer in `find_and_act` to require the `check_already_acted` state to remain stable. This prevents the tool from mistakenly skipping join/like clicks based on stale layout trees from a previous page before the new page has fully loaded.
  - Added a 2.0-second initial search delay in `find_and_act` before starting auto-scrolling, allowing slow group pages to render instead of prematurely swiping and missing the button.
* **Scaled Color Validation Bounds:**
  - Added resolution-aware coordinate scaling in OpenCV color checks (for both Like buttons and Page/Group Join buttons). By mapping logical XML layout coordinates to the raw dimensions of captured screenshots, we ensure correct cropping regions are analyzed, preventing false positive "already acted" states (0.00% blue pixel matches) on high-density displays.
* **Tightened Button Fallback Constraints:**
  - Restricts the height range for heuristic wide button matching in `core/ui_tree_parser.py` (reducing the maximum height from 13% of screen height to 7.5%, and starting from 2%). This filters out large container views (such as posts containers or description cards) that also lack text in Facebook Lite, ensuring only the actual blue Join/Like action button is matched.
* **Tracking Data:**
  - Added files: None
  - Modified files: [script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py), [inspector_page.py](file:///d:/Code/phoneFarm/ui/inspector_page.py), [action_executor.py](file:///d:/Code/phoneFarm/core/action_executor.py), [ui_tree_parser.py](file:///d:/Code/phoneFarm/core/ui_tree_parser.py)
  - Deleted files: None
  - Commands executed: None
  - Bugs found: 
    1. UI screen froze during delay steps due to disabled timer; heavy hierarchy dump ran concurrently with click step actions, causing uiautomator2 agent to miss buttons.
    2. Clicks on subsequent group URLs were immediately skipped because `check_already_acted` returned `True` based on stale layouts from the previous page before the transition completed.
    3. Color checking cropped wrong screen coordinates on high-density devices where screenshot resolution didn't match logical XML coordinate dimensions (resulting in 0.00% blue pixels on blue buttons).
    4. Heuristic wide button fallback incorrectly matched the description container of the group page (bounds `[0, 514][720, 710]`, height 196) because its height met the old 13% screen height limit, causing color checks to analyze a white panel instead of the actual Join button.
  - Fixes applied: 
    1. Kept timer active but bypassed XML hierarchy dumping in RefreshWorker when `is_script_running` is True.
    2. Added a 2.0-second stability check for completed state detection, and a 2.0-second delay before swiping, during element searches.
    3. Multiplied logical bounds by the ratio of screenshot size to XML screen bounds to scale coordinates before cropping.
    4. Restricted maximum height of button fallback in `ui_tree_parser.py` to 7.5% of screen height.
  - Remaining issues: None

### Date: 2026-06-04 (Branding, Templates & Cleanup)
* **Branding Refactoring:** Removed all AI-based templates, OpenRouter/9Router APIs, and "Antigravity" branding. Unified naming to **PhoneFarm**.
* **Auto Poster Toolbar:** Integrated rich Unicode text styling (Bold, Italic, Underline), emoji helper, and ordered image upload queues.
* **Messenger Multi-Messaging:** Added support for bulk message `.txt` file imports with a customizable delay spinbox.
* **Project Cleanup:** Deleted unused temporary XML view hierarchy dumps, debug screen-captures, and error log files.

### Date: 2026-06-04 (Automation Engine & State Checks)
* **Skip Click Logic:** Implemented `check_already_acted` to identify active Like, Follow, and Join Group states and prevent toggle-offs.
* **HSV-based Color Checking:** Integrated OpenCV-based blue pixel thresholding to verify button activation states when XML node elements lack text.
* **Facebook Lite Fallbacks:** Lowered vertical boundaries and added `ViewGroup` parsing to successfully locate comment inputs and send buttons on different screen dimensions (e.g. Samsung A12).

### Date: 2026-06-04 (Multi-Device Support & Layout Refactoring)
* **Multi-Control Grid:** Implemented checkable devices, visual grid cards, and live click replication (Direct Control).
* **Workload Distribution:** Added task partitioner checkboxes to split lists of target URLs across active devices.
* **Performance Enhancements:** Implemented static properties caching (brand, model, resolution) for ADB, active-device-only XML dumping, and container card widget caching.
* **Security Permissions:** Caught `SecurityException` during simulated input injections and added popup guides prompting users to enable required Developer Options on restricted devices (Xiaomi, Oppo, Realme).

### Date: 2026-06-03 (Initial Framework & Template Setup)
* **Modular UI Components:** Created the UI structure including [device_page.py](file:///d:/Code/phoneFarm/ui/device_page.py), [inspector_page.py](file:///d:/Code/phoneFarm/ui/inspector_page.py), [script_page.py](file:///d:/Code/phoneFarm/ui/script_page.py), and [settings_page.py](file:///d:/Code/phoneFarm/ui/settings_page.py).
* **UI Tree Parser:** Built case-insensitive, whitespace-trimmed, and description-fallback element matching.
* **Auto-Scroll-To-Find:** Added swipe-up actions when target elements are below the fold.
* **Checkmark Generator:** Programmatically created fallback checkmark assets during startup for consistent icon displays.
