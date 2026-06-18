import os
import json
import cv2
import asyncio
import re
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QListWidget, QListWidgetItem, QFrame, QSplitter, 
                             QLineEdit, QSlider, QInputDialog, QFormLayout, QCheckBox,
                             QDialog, QMessageBox, QScrollArea, QGridLayout)
from PyQt6.QtCore import Qt, QRect, QPoint, QTimer
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QImage, QPixmap, QPainter, QPen, QColor, QMouseEvent, QWheelEvent
from core.ui_tree_parser import UITreeParser, UINode
from core.action_executor import ActionExecutor
from core.automation_engine import AutomationEngine
from loguru import logger

class VisualScreenViewer(QLabel):
    def __init__(self, parent_page, serial: str):
        super().__init__()
        self.parent_page = parent_page
        self.serial = serial
        self.setMouseTracking(True)
        self.raw_pixmap = None
        self.cached_scaled_pixmap = None
        self.dx = 0
        self.dy = 0
        self.scaled_w = 0
        self.scaled_h = 0
        self.screenshot_w = 1080
        self.screenshot_h = 1920
        self.selected_node = None
        
        self.setStyleSheet("background-color: #020617; border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText("Màn hình ảo (Nhấn Kết nối thiết bị)")

    def set_screenshot(self, pixmap: QPixmap):
        self.raw_pixmap = pixmap
        self.screenshot_w = pixmap.width()
        self.screenshot_h = pixmap.height()
        self.update_scaled_pixmap()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_scaled_pixmap()

    def update_scaled_pixmap(self):
        if not self.raw_pixmap or self.raw_pixmap.isNull():
            self.cached_scaled_pixmap = None
            self.scaled_w = 0
            self.scaled_h = 0
            return
            
        lbl_w = self.width()
        lbl_h = self.height()
        pm_w = self.screenshot_w
        pm_h = self.screenshot_h
        
        factor = min(lbl_w / pm_w, lbl_h / pm_h)
        self.scaled_w = int(pm_w * factor)
        self.scaled_h = int(pm_h * factor)
        
        self.dx = (lbl_w - self.scaled_w) // 2
        self.dy = (lbl_h - self.scaled_h) // 2
        
        self.cached_scaled_pixmap = self.raw_pixmap.scaled(
            self.scaled_w, self.scaled_h, 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )

    def get_real_coords(self, pt: QPoint) -> tuple:
        if not self.raw_pixmap or self.scaled_w == 0 or self.scaled_h == 0:
            return 0, 0
            
        scale_x = self.screenshot_w / self.scaled_w
        scale_y = self.screenshot_h / self.scaled_h
        
        rx = int((pt.x() - self.dx) * scale_x)
        ry = int((pt.y() - self.dy) * scale_y)
        return rx, ry

    def mousePressEvent(self, event: QMouseEvent):
        if self.parent_page.main_window.selected_device_serial != self.serial:
            logger.info(f"Switching active inspected device to: {self.serial}")
            drv = self.parent_page.main_window.connected_devices.get(self.serial)
            if drv:
                self.parent_page.main_window.set_active_device(self.serial, drv)
                self.parent_page.sync_screen_viewers_layout()
                self.parent_page.trigger_refresh()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            rx, ry = self.get_real_coords(event.position().toPoint())
            node = self.find_node_at(self.parent_page.root_node, rx, ry)
            if node:
                self.selected_node = node
                self.parent_page.display_node_details(node)
                self.update()
                
            if self.parent_page.direct_control_cb.isChecked():
                drivers = self.parent_page.get_control_drivers()
                if drivers:
                    loop = asyncio.get_event_loop()
                    async def async_click():
                        try:
                            tasks = []
                            for drv in drivers:
                                tasks.append(loop.run_in_executor(None, drv.click, rx, ry))
                            results = await asyncio.gather(*tasks, return_exceptions=True)
                            for res in results:
                                if isinstance(res, Exception):
                                    raise res
                            await asyncio.sleep(0.5)
                            self.parent_page.trigger_refresh()
                        except Exception as e:
                            self.parent_page.handle_ui_exception(e, "bấm màn hình")
                    loop.create_task(async_click())

    def wheelEvent(self, event: QWheelEvent):
        event.accept()
        delta = event.angleDelta().y()
        if delta == 0:
            return
        # delta > 0 is scroll up (swipe content down), delta < 0 is scroll down (swipe content up)
        direction = "down" if delta > 0 else "up"
        self.parent_page.handle_wheel_scroll(direction)

    def find_node_at(self, current_node: UINode, x: int, y: int) -> UINode:
        matching_nodes = []
        
        def collect_matches(node: UINode):
            if not node:
                return
            b = node.bounds
            # Filter out giant screen background layout nodes (like 0,0 to full width/height)
            is_full_screen = (b[0] == 0 and b[1] == 0 and (b[2] - b[0]) >= 1000)
            if b[0] <= x <= b[2] and b[1] <= y <= b[3] and not is_full_screen:
                matching_nodes.append(node)
            for child in node.children:
                collect_matches(child)
                
        collect_matches(current_node)
        
        if not matching_nodes:
            return None
            
        def node_area(node: UINode) -> int:
            b = node.bounds
            return (b[2] - b[0]) * (b[3] - b[1])
            
        selected = min(matching_nodes, key=node_area)
        
        # Advanced Parent Clickability Resolution: 
        # If selected element is clickable=False, but its immediate parent layout is clickable,
        # propagate clickable=True so the user can easily select and click it.
        curr = selected
        while curr:
            if curr.clickable:
                selected.clickable = True
                break
            curr = curr.parent
            
        return selected

    def paintEvent(self, event):
        if not self.cached_scaled_pixmap or self.cached_scaled_pixmap.isNull():
            super().paintEvent(event)
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.drawPixmap(self.dx, self.dy, self.cached_scaled_pixmap)

        if self.selected_node and self.scaled_w > 0 and self.scaled_h > 0:
            scale_x = self.screenshot_w / self.scaled_w
            scale_y = self.screenshot_h / self.scaled_h
            
            b = self.selected_node.bounds
            x1 = int(b[0] / scale_x) + self.dx
            y1 = int(b[1] / scale_y) + self.dy
            x2 = int(b[2] / scale_x) + self.dx
            y2 = int(b[3] / scale_y) + self.dy
            
            painter.setPen(QPen(QColor(59, 130, 246, 220), 3))
            painter.setBrush(QColor(59, 130, 246, 30))
            painter.drawRect(QRect(x1, y1, x2 - x1, y2 - y1))

class DropWorkflowCanvas(QListWidget):
    def __init__(self, parent_page):
        super().__init__()
        self.parent_page = parent_page
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.setStyleSheet("""
            QListWidget {
                background-color: #020617;
                border: 2px dashed rgba(59, 130, 246, 0.3);
                border-radius: 8px;
                padding: 10px;
                color: #f1f5f9;
            }
            QListWidget::item {
                background-color: rgba(16, 185, 129, 0.1);
                border: 1px solid rgba(16, 185, 129, 0.3);
                border-radius: 6px;
                padding: 10px;
                margin-bottom: 6px;
            }
            QListWidget::item:hover {
                background-color: rgba(16, 185, 129, 0.2);
            }
        """)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete:
            self.parent_page.delete_selected_block()
        else:
            super().keyPressEvent(event)
from PyQt6.QtCore import QThread, pyqtSignal

class RefreshWorker(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, connected_devices, active_serial, is_script_running=False):
        super().__init__()
        self.devices = dict(connected_devices)
        self.active_serial = active_serial
        self.is_script_running = is_script_running

    def run(self):
        if not self.devices:
            return
        try:
            import concurrent.futures
            results = {}
            with concurrent.futures.ThreadPoolExecutor(max_workers=max(2, len(self.devices) * 2)) as executor:
                futures = {}
                for serial, driver in self.devices.items():
                    if serial == self.active_serial and not self.is_script_running:
                        futures[serial] = (
                            executor.submit(driver.screenshot),
                            executor.submit(driver.dump_hierarchy)
                        )
                    else:
                        futures[serial] = (
                            executor.submit(driver.screenshot),
                            None
                        )
                
                for serial, (f_img, f_xml) in futures.items():
                    try:
                        cv_img = f_img.result(timeout=4.0)
                        xml_str = f_xml.result(timeout=4.0) if f_xml else None
                        results[serial] = (cv_img, xml_str)
                    except Exception as e:
                        logger.warning(f"Error fetching refresh data for device {serial}: {e}")
                        
            self.finished.emit(results)
        except Exception as e:
            logger.error(f"Error in RefreshWorker run: {e}")

class FBAutoDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cấu hình Mẫu Facebook Auto")
        self.resize(450, 320)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b0f19;
                color: #f1f5f9;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
                font-weight: 600;
            }
            QLineEdit {
                background-color: #1e293b;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 6px;
                padding: 8px 12px;
                color: #f8fafc;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #3b82f6;
                background-color: #0f172a;
            }
            QCheckBox {
                color: #cbd5e1;
                font-size: 12px;
                spacing: 8px;
            }
            QCheckBox:hover {
                color: #ffffff;
            }
            QPushButton {
                font-weight: bold;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
                border: none;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title / Description
        header = QLabel("Tùy Chọn Kịch Bản Facebook Auto")
        header.setStyleSheet("font-size: 15px; font-weight: bold; color: #3b82f6; margin-bottom: 5px;")
        layout.addWidget(header)

        # Link Input
        self.link_label = QLabel("Đường dẫn (URL) Trang hoặc Nhóm:")
        self.link_input = QLineEdit()
        self.link_input.setPlaceholderText("Ví dụ: https://www.facebook.com/kyniem...")
        layout.addWidget(self.link_label)
        layout.addWidget(self.link_input)

        # Options Container Frame
        options_frame = QFrame()
        options_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(30, 41, 59, 0.5);
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.05);
            }
        """)
        options_layout = QVBoxLayout(options_frame)
        options_layout.setSpacing(10)
        options_layout.setContentsMargins(15, 15, 15, 15)

        self.cb_open_link = QCheckBox("Đi tới trang/nhóm (Mở link)")
        self.cb_open_link.setChecked(True)
        self.cb_open_link.stateChanged.connect(self.toggle_link_input)
        options_layout.addWidget(self.cb_open_link)

        self.cb_like_follow = QCheckBox("Like / Theo dõi trang")
        self.cb_like_follow.setChecked(True)
        options_layout.addWidget(self.cb_like_follow)

        self.cb_like_post = QCheckBox("Like bài viết đầu tiên")
        self.cb_like_post.setChecked(True)
        options_layout.addWidget(self.cb_like_post)

        self.cb_comment = QCheckBox("Bình luận bài viết đầu tiên")
        self.cb_comment.setChecked(True)
        self.cb_comment.stateChanged.connect(self.toggle_comment_input)
        options_layout.addWidget(self.cb_comment)

        # Comment text field
        self.comment_label = QLabel("Nội dung bình luận:")
        self.comment_input = QLineEdit()
        self.comment_input.setPlaceholderText("Nhập nội dung bình luận tại đây...")
        options_layout.addWidget(self.comment_label)
        options_layout.addWidget(self.comment_input)

        layout.addWidget(options_frame)

        # Action Buttons Layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.btn_cancel = QPushButton("Hủy bỏ")
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #e2e8f0;
            }
            QPushButton:hover {
                background-color: #475569;
            }
        """)
        self.btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton("Khởi tạo")
        self.btn_ok.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #3b82f6);
                color: white;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
        """)
        self.btn_ok.clicked.connect(self.accept)
        button_layout.addWidget(self.btn_ok)

        layout.addLayout(button_layout)

    def toggle_comment_input(self, state):
        enabled = self.cb_comment.isChecked()
        self.comment_label.setEnabled(enabled)
        self.comment_input.setEnabled(enabled)
        if not enabled:
            self.comment_input.clear()

    def toggle_link_input(self, state):
        enabled = self.cb_open_link.isChecked()
        self.link_label.setEnabled(enabled)
        self.link_input.setEnabled(enabled)
        if not enabled:
            self.link_input.clear()

    def accept(self):
        if self.cb_open_link.isChecked() and not self.link_input.text().strip():
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đường dẫn (URL) hoặc bỏ chọn 'Đi tới trang/nhóm'.")
            return
        if self.cb_comment.isChecked() and not self.comment_input.text().strip():
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập nội dung bình luận hoặc bỏ chọn 'Bình luận bài viết đầu tiên'.")
            return
        super().accept()

    def get_data(self):
        return {
            "open_link": self.cb_open_link.isChecked(),
            "url": self.link_input.text().strip(),
            "like_follow": self.cb_like_follow.isChecked(),
            "like_post": self.cb_like_post.isChecked(),
            "comment": self.cb_comment.isChecked(),
            "comment_text": self.comment_input.text().strip()
        }

class InspectorPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.driver = None
        self.root_node = None
        self.db = main_window.db
        self.worker = None
        self.scroll_in_progress = False
        self.current_engine = None
        self.current_engines = []
        self.screen_viewers = {}
        self.is_script_running = False
        self.init_ui()
        
        # Real-time UI refresh loop (runs every 1.5 seconds)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.trigger_refresh)
        self.refresh_timer.start(1500)

    def set_driver(self, driver):
        self.driver = driver
        self.trigger_refresh()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Main Splitter Layout (Left: Live Screen Canvas, Right: Visual Automation builder Panel)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 1. Left Panel (Real-time Screen Canvas - expanded vertically to fill empty space)
        screen_frame = QFrame()
        screen_layout = QVBoxLayout(screen_frame)
        screen_layout.setContentsMargins(0, 0, 0, 0)
        screen_layout.setSpacing(5)
        
        header_layout = QHBoxLayout()
        self.title_label = QLabel("Visual Real-Time Screen Inspector")
        self.title_label.setStyleSheet("font-size: 15px; font-weight: 700; color: #f8fafc;")
        header_layout.addWidget(self.title_label)
        
        header_layout.addStretch()
        
        # Manual refresh Button
        self.manual_refresh_btn = QPushButton("Làm mới ↻")
        self.manual_refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
                padding: 4px 10px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.manual_refresh_btn.clicked.connect(self.trigger_refresh)
        header_layout.addWidget(self.manual_refresh_btn)
        screen_layout.addLayout(header_layout)
        
        # Checkbox Toolbar (row below the title)
        toolbar_frame = QFrame()
        toolbar_frame.setStyleSheet("background-color: rgba(30, 41, 59, 0.2); border-radius: 6px; border: 1px solid rgba(255,255,255,0.03);")
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setContentsMargins(8, 6, 8, 6)
        toolbar_layout.setSpacing(12)
        
        # Auto-refresh Checkbox
        self.auto_refresh_cb = QCheckBox("Tự động làm mới")
        self.auto_refresh_cb.setChecked(True)
        self.auto_refresh_cb.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.auto_refresh_cb.stateChanged.connect(self.on_auto_refresh_changed)
        toolbar_layout.addWidget(self.auto_refresh_cb)
        
        # Step Synchronization Checkbox
        self.sync_steps_cb = QCheckBox("Đồng bộ bước")
        self.sync_steps_cb.setChecked(True)
        self.sync_steps_cb.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.sync_steps_cb.stateChanged.connect(self.on_sync_steps_changed)
        toolbar_layout.addWidget(self.sync_steps_cb)
        
        # Distribute Tasks Checkbox
        self.distribute_tasks_cb = QCheckBox("Chia đều URL")
        self.distribute_tasks_cb.setChecked(False)
        self.distribute_tasks_cb.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.distribute_tasks_cb.stateChanged.connect(self.on_distribute_tasks_changed)
        toolbar_layout.addWidget(self.distribute_tasks_cb)
        
        # Direct Control Checkbox
        self.direct_control_cb = QCheckBox("Điều khiển trực tiếp")
        self.direct_control_cb.setChecked(True)
        self.direct_control_cb.setStyleSheet("color: #94a3b8; font-size: 11px;")
        toolbar_layout.addWidget(self.direct_control_cb)
        
        toolbar_layout.addStretch()
        screen_layout.addWidget(toolbar_frame)
        
        self.screens_scroll_area = QScrollArea()
        self.screens_scroll_area.setWidgetResizable(True)
        self.screens_scroll_area.setStyleSheet("background: transparent; border: none;")
        
        self.screens_widget = QWidget()
        self.screens_widget.setStyleSheet("background: transparent;")
        self.screens_grid_layout = QGridLayout(self.screens_widget)
        self.screens_grid_layout.setSpacing(10)
        self.screens_grid_layout.setContentsMargins(0, 0, 0, 0)
        
        self.screens_scroll_area.setWidget(self.screens_widget)
        screen_layout.addWidget(self.screens_scroll_area)
        splitter.addWidget(screen_frame)

        # 2. Right Combined Panel (Horizontal splitter hosting left sub-panel and right sub-panel)
        right_h_splitter = QSplitter(Qt.Orientation.Horizontal)
        left_sub_splitter = QSplitter(Qt.Orientation.Vertical)
        right_sub_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Properties Panel (Upper Right)
        prop_frame = QFrame()
        prop_frame.setStyleSheet("background-color: rgba(30, 41, 59, 0.4); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);")
        prop_layout = QVBoxLayout(prop_frame)
        prop_layout.setContentsMargins(16, 16, 16, 16)
        
        prop_title = QLabel("Properties Panel (Click màn hình ảo để chọn)")
        prop_title.setStyleSheet("font-weight: bold; font-size: 12px; color: #3b82f6;")
        prop_layout.addWidget(prop_title)

        self.form = QFormLayout()
        self.form.setVerticalSpacing(4)
        self.fields = {}
        attributes = ["text", "resource_id", "bounds", "clickable"]
        for attr in attributes:
            lbl = QLabel(attr.replace("_", " ").capitalize() + ":")
            lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
            val_input = QLineEdit()
            if attr in ["text", "resource_id"]:
                val_input.setReadOnly(False)
                lbl.setText(lbl.text() + " (Sửa/Hoặc '|')")
            else:
                val_input.setReadOnly(True)
            val_input.setStyleSheet("background-color: #0f172a; border: 1px solid rgba(255,255,255,0.05); border-radius: 4px; padding: 4px; color: #f1f5f9; font-size: 11px;")
            self.form.addRow(lbl, val_input)
            self.fields[attr] = val_input
        prop_layout.addLayout(self.form)
        
        # Action Creators inside Properties Panel (Added specific + Delay Block creator)
        script_btn_layout = QHBoxLayout()
        self.add_click_btn = QPushButton("+ Click Block")
        self.add_click_btn.setStyleSheet("background-color: #2563eb; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.add_click_btn.clicked.connect(self.add_direct_click_step)
        script_btn_layout.addWidget(self.add_click_btn)

        self.add_input_btn = QPushButton("+ Input Block")
        self.add_input_btn.setStyleSheet("background-color: #10b981; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.add_input_btn.clicked.connect(self.add_direct_input_step)
        script_btn_layout.addWidget(self.add_input_btn)

        self.add_delay_btn = QPushButton("+ Delay Block")
        self.add_delay_btn.setStyleSheet("background-color: #f59e0b; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.add_delay_btn.clicked.connect(self.add_direct_delay_step)
        script_btn_layout.addWidget(self.add_delay_btn)
        prop_layout.addLayout(script_btn_layout)

        # Immediate Action Buttons for multi-device live control
        immediate_btn_layout = QHBoxLayout()
        self.exec_click_btn = QPushButton("⚡ Bấm Ngay")
        self.exec_click_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(59, 130, 246, 0.2);
                color: #60a5fa;
                border: 1px solid rgba(59, 130, 246, 0.4);
                padding: 6px;
                font-weight: bold;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #2563eb;
                color: white;
            }
        """)
        self.exec_click_btn.clicked.connect(self.exec_immediate_click)
        immediate_btn_layout.addWidget(self.exec_click_btn)

        self.exec_input_btn = QPushButton("⚡ Nhập Ngay")
        self.exec_input_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(16, 185, 129, 0.2);
                color: #34d399;
                border: 1px solid rgba(16, 185, 129, 0.4);
                padding: 6px;
                font-weight: bold;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #10b981;
                color: white;
            }
        """)
        self.exec_input_btn.clicked.connect(self.exec_immediate_input)
        immediate_btn_layout.addWidget(self.exec_input_btn)
        prop_layout.addLayout(immediate_btn_layout)
        
        # Remote & D-pad Controller
        dpad_title = QLabel("D-Pad & Điều hướng (Nhấn gửi ngay / Giữ Ctrl thêm kịch bản)")
        dpad_title.setStyleSheet("font-weight: bold; font-size: 11px; color: #a855f7; margin-top: 5px;")
        prop_layout.addWidget(dpad_title)
        
        dpad_grid = QGridLayout()
        dpad_grid.setSpacing(4)
        
        btn_style = "background-color: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1); border-radius: 4px; padding: 4px; font-weight: bold; font-size: 11px;"
        
        self.btn_up = QPushButton("▲")
        self.btn_down = QPushButton("▼")
        self.btn_left = QPushButton("◀")
        self.btn_right = QPushButton("▶")
        self.btn_enter = QPushButton("Enter")
        self.btn_back = QPushButton("Back")
        self.btn_home = QPushButton("Home")
        self.btn_recent = QPushButton("Recent")
        
        for btn in [self.btn_up, self.btn_down, self.btn_left, self.btn_right, self.btn_enter, self.btn_back, self.btn_home, self.btn_recent]:
            btn.setStyleSheet(btn_style)
            
        self.btn_up.clicked.connect(lambda: self.handle_nav_key("up"))
        self.btn_down.clicked.connect(lambda: self.handle_nav_key("down"))
        self.btn_left.clicked.connect(lambda: self.handle_nav_key("left"))
        self.btn_right.clicked.connect(lambda: self.handle_nav_key("right"))
        self.btn_enter.clicked.connect(lambda: self.handle_nav_key("enter"))
        self.btn_back.clicked.connect(lambda: self.handle_nav_key("back"))
        self.btn_home.clicked.connect(lambda: self.handle_nav_key("home"))
        self.btn_recent.clicked.connect(lambda: self.handle_nav_key("menu"))
        
        dpad_grid.addWidget(self.btn_back, 0, 0)
        dpad_grid.addWidget(self.btn_up, 0, 1)
        dpad_grid.addWidget(self.btn_home, 0, 2)
        dpad_grid.addWidget(self.btn_left, 1, 0)
        dpad_grid.addWidget(self.btn_enter, 1, 1)
        dpad_grid.addWidget(self.btn_right, 1, 2)
        dpad_grid.addWidget(self.btn_recent, 2, 0)
        dpad_grid.addWidget(self.btn_down, 2, 1)
        
        prop_layout.addLayout(dpad_grid)
        
        # Helper action buttons in 2 columns
        helper_grid = QGridLayout()
        helper_grid.setSpacing(4)
        
        self.btn_scroll_up = QPushButton("Cuộn Lên ⇡")
        self.btn_scroll_down = QPushButton("Cuộn Xuống ⇣")
        self.add_key_step_btn = QPushButton("+ Phím Block")
        self.add_scroll_step_btn = QPushButton("+ Cuộn Block")
        
        self.btn_scroll_up.setStyleSheet("background-color: #0369a1; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.btn_scroll_down.setStyleSheet("background-color: #0369a1; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.add_key_step_btn.setStyleSheet("background-color: #7c3aed; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.add_scroll_step_btn.setStyleSheet("background-color: #0284c7; color: white; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        
        self.btn_scroll_up.clicked.connect(lambda: self.handle_fast_scroll("up"))
        self.btn_scroll_down.clicked.connect(lambda: self.handle_fast_scroll("down"))
        self.add_key_step_btn.clicked.connect(self.add_direct_key_step)
        self.add_scroll_step_btn.clicked.connect(self.add_direct_scroll_step)
        
        helper_grid.addWidget(self.btn_scroll_up, 0, 0)
        helper_grid.addWidget(self.btn_scroll_down, 0, 1)
        helper_grid.addWidget(self.add_key_step_btn, 1, 0)
        helper_grid.addWidget(self.add_scroll_step_btn, 1, 1)
        
        prop_layout.addLayout(helper_grid)
        
        right_sub_splitter.addWidget(prop_frame)

        # Template Toolbox Panel (Modular Action Blocks)
        tpl_frame = QFrame()
        tpl_frame.setStyleSheet("background-color: rgba(30, 41, 59, 0.4); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);")
        tpl_layout = QVBoxLayout(tpl_frame)
        tpl_layout.setContentsMargins(16, 16, 16, 16)
        tpl_layout.setSpacing(4)
        
        tpl_title = QLabel("🧩 Mẫu hành động (Nhấn để thêm vào kịch bản)")
        tpl_title.setStyleSheet("font-weight: bold; font-size: 12px; color: #a855f7;")
        tpl_layout.addWidget(tpl_title)
        
        tpl_grid = QGridLayout()
        tpl_grid.setSpacing(4)
        
        tpl_btn_style = """
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 %s, stop:1 %s);
                color: white; padding: 7px 4px; font-weight: bold; border-radius: 6px;
                font-size: 11px; border: 1px solid rgba(255,255,255,0.08);
            }
            QPushButton:hover { opacity: 0.9; border: 1px solid rgba(255,255,255,0.25); }
        """
        
        self.tpl_open_link = QPushButton("🔗 Mở Link")
        self.tpl_open_link.setStyleSheet(tpl_btn_style % ("#2563eb", "#0ea5e9"))
        self.tpl_open_link.clicked.connect(self.tpl_add_open_link)
        
        self.tpl_like = QPushButton("👍 Like / Thích")
        self.tpl_like.setStyleSheet(tpl_btn_style % ("#2563eb", "#3b82f6"))
        self.tpl_like.clicked.connect(self.tpl_add_like)
        
        self.tpl_follow = QPushButton("➕ Theo dõi")
        self.tpl_follow.setStyleSheet(tpl_btn_style % ("#7c3aed", "#a855f7"))
        self.tpl_follow.clicked.connect(self.tpl_add_follow)
        
        self.tpl_scroll = QPushButton("⬇ Cuộn xuống")
        self.tpl_scroll.setStyleSheet(tpl_btn_style % ("#0369a1", "#0ea5e9"))
        self.tpl_scroll.clicked.connect(self.tpl_add_scroll)
        
        self.tpl_comment = QPushButton("💬 Bình luận")
        self.tpl_comment.setStyleSheet(tpl_btn_style % ("#059669", "#10b981"))
        self.tpl_comment.clicked.connect(self.tpl_add_comment)
        
        self.tpl_send = QPushButton("📤 Gửi / Đăng")
        self.tpl_send.setStyleSheet(tpl_btn_style % ("#ea580c", "#f59e0b"))
        self.tpl_send.clicked.connect(self.tpl_add_send)
        
        self.tpl_delay = QPushButton("⏱ Delay")
        self.tpl_delay.setStyleSheet(tpl_btn_style % ("#475569", "#64748b"))
        self.tpl_delay.clicked.connect(self.add_direct_delay_step)
        
        self.tpl_full_fb = QPushButton("🚀 FB Auto (Full)")
        self.tpl_full_fb.setStyleSheet(tpl_btn_style % ("#dc2626", "#ef4444"))
        self.tpl_full_fb.clicked.connect(self.create_fb_template)
        
        tpl_grid.addWidget(self.tpl_open_link, 0, 0)
        tpl_grid.addWidget(self.tpl_like, 0, 1)
        tpl_grid.addWidget(self.tpl_follow, 1, 0)
        tpl_grid.addWidget(self.tpl_scroll, 1, 1)
        tpl_grid.addWidget(self.tpl_comment, 2, 0)
        tpl_grid.addWidget(self.tpl_send, 2, 1)
        tpl_grid.addWidget(self.tpl_delay, 3, 0)
        tpl_grid.addWidget(self.tpl_full_fb, 3, 1)
        
        tpl_layout.addLayout(tpl_grid)
        right_sub_splitter.addWidget(tpl_frame)

        # Automation Canvas & Presets (Lower Right)
        auto_frame = QFrame()
        auto_frame.setStyleSheet("background-color: rgba(30, 41, 59, 0.4); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);")
        auto_layout = QVBoxLayout(auto_frame)
        auto_layout.setContentsMargins(16, 16, 16, 16)
        
        auto_title = QLabel("Quy trình tự động hóa (Sắp xếp / Lưu trữ / Delay)")
        auto_title.setStyleSheet("font-weight: bold; font-size: 12px; color: #10b981;")
        auto_layout.addWidget(auto_title)

        self.canvas = DropWorkflowCanvas(self)
        self.canvas.itemClicked.connect(self.on_canvas_selection_changed)
        auto_layout.addWidget(self.canvas)

        # Parameters update block
        param_layout = QHBoxLayout()
        self.param_field = QLineEdit()
        self.param_field.setPlaceholderText("Chỉnh sửa nội dung khối (Text/Delay)...")
        self.param_field.setStyleSheet("background-color: #0f172a; border-radius: 4px; padding: 4px; color: #f1f5f9; font-size: 11px;")
        param_layout.addWidget(self.param_field)
        
        self.update_param_btn = QPushButton("Cập nhật")
        self.update_param_btn.setStyleSheet("background-color: #3b82f6; color: white; padding: 4px 8px; border-radius: 4px;")
        self.update_param_btn.clicked.connect(self.update_selected_block_param)
        param_layout.addWidget(self.update_param_btn)
        auto_layout.addLayout(param_layout)

        # Control Execution Panel
        ctrl_layout = QVBoxLayout()
        ctrl_layout.setSpacing(6)
        
        row1_layout = QHBoxLayout()
        self.run_btn = QPushButton("▶ Chạy kịch bản")
        self.run_btn.setStyleSheet("background-color: #10b981; color: white; padding: 8px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.run_btn.clicked.connect(self.run_workflow)
        row1_layout.addWidget(self.run_btn)

        self.stop_btn = QPushButton("⏹ Dừng")
        self.stop_btn.setStyleSheet("background-color: #64748b; color: white; padding: 8px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_workflow)
        row1_layout.addWidget(self.stop_btn)
        ctrl_layout.addLayout(row1_layout)

        row2_layout = QHBoxLayout()
        self.save_btn = QPushButton("💾 Lưu")
        self.save_btn.setStyleSheet("background-color: #3b82f6; color: white; padding: 8px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.save_btn.clicked.connect(self.save_workflow)
        row2_layout.addWidget(self.save_btn)

        self.clear_btn = QPushButton("🧹 Xóa tất cả")
        self.clear_btn.setStyleSheet("background-color: #ef4444; color: white; padding: 8px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.clear_btn.clicked.connect(self.clear_workflow)
        row2_layout.addWidget(self.clear_btn)
        ctrl_layout.addLayout(row2_layout)

        self.delete_selected_btn = QPushButton("🗑 Xóa khối đã chọn")
        self.delete_selected_btn.setStyleSheet("background-color: #b91c1c; color: white; padding: 8px; font-weight: bold; border-radius: 4px; font-size: 11px;")
        self.delete_selected_btn.clicked.connect(self.delete_selected_block)
        ctrl_layout.addWidget(self.delete_selected_btn)

        auto_layout.addLayout(ctrl_layout)
        
        left_sub_splitter.addWidget(auto_frame)
        
        # Load saved list sidebar below automation
        saved_frame = QFrame()
        saved_frame.setStyleSheet("background-color: rgba(30, 41, 59, 0.4); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);")
        saved_layout = QVBoxLayout(saved_frame)
        saved_layout.setContentsMargins(16, 16, 16, 16)
        
        saved_title = QLabel("Kịch bản đã lưu (Click để tải):")
        saved_title.setStyleSheet("font-weight: bold; font-size: 12px; color: #a855f7;")
        saved_layout.addWidget(saved_title)
        
        self.saved_list = QListWidget()
        self.saved_list.setStyleSheet("background-color: #0f172a; border-radius: 4px; color: #e2e8f0; font-size: 11px;")
        self.saved_list.itemClicked.connect(self.load_saved_workflow)
        saved_layout.addWidget(self.saved_list)
        left_sub_splitter.addWidget(saved_frame)
        
        left_sub_splitter.setSizes([480, 180])
        right_sub_splitter.setSizes([480, 180])
        
        right_h_splitter.addWidget(left_sub_splitter)
        right_h_splitter.addWidget(right_sub_splitter)
        right_h_splitter.setSizes([420, 420])
        
        splitter.addWidget(right_h_splitter)

        splitter.setSizes([600, 700])
        layout.addWidget(splitter)
        
        # Initial load saved workflows
        self.refresh_saved_list()

    def on_auto_refresh_changed(self, state):
        if self.auto_refresh_cb.isChecked():
            self.refresh_timer.start(1500)
            self.trigger_refresh()
        else:
            self.refresh_timer.stop()

    def on_sync_steps_changed(self, state):
        if self.sync_steps_cb.isChecked():
            self.distribute_tasks_cb.setChecked(False)

    def on_distribute_tasks_changed(self, state):
        if self.distribute_tasks_cb.isChecked():
            self.sync_steps_cb.setChecked(False)

    def trigger_refresh(self):
        connected_devs = self.main_window.connected_devices
        if not connected_devs:
            # Sync to show placeholder if no devices connected
            self.sync_screen_viewers_layout()
            return
        # If worker is currently running, skip to avoid double loading
        if self.worker and self.worker.isRunning():
            return
            
        self.worker = RefreshWorker(connected_devs, self.main_window.selected_device_serial, self.is_script_running)
        self.worker.finished.connect(self.on_refresh_finished)
        self.worker.start()

    def on_refresh_finished(self, results):
        try:
            self.sync_screen_viewers_layout()
            
            for serial, (cv_img, xml_str) in results.items():
                viewer = self.screen_viewers.get(serial)
                if not viewer:
                    continue
                
                if cv_img is not None:
                    rgb_image = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
                    h, w, ch = rgb_image.shape
                    bytes_per_line = ch * w
                    qimg = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
                    viewer.set_screenshot(QPixmap.fromImage(qimg))
                    
                if serial == self.main_window.selected_device_serial:
                    if xml_str:
                        self.root_node = UITreeParser.parse(xml_str)
        except Exception as e:
            logger.error(f"Error handling visual refresh: {e}")

    def sync_screen_viewers_layout(self):
        connected_serials = list(self.main_window.connected_devices.keys())
        
        num_connected = len(connected_serials)
        num_controlled = len(self.main_window.selected_control_serials)
        self.title_label.setText(f"Visual Real-Time Screen Inspector (Đang điều khiển: {num_controlled} / {num_connected})")
        
        # 1. Initialize caches if not present
        if not hasattr(self, "containers"):
            self.containers = {}
        if not hasattr(self, "header_badges"):
            self.header_badges = {}
        if not hasattr(self, "header_buttons"):
            self.header_buttons = {}
            
        # 2. Remove viewers and containers of disconnected devices
        for s in list(self.containers.keys()):
            if s not in connected_serials:
                container = self.containers.pop(s)
                self.screens_grid_layout.removeWidget(container)
                container.deleteLater()
                if s in self.screen_viewers:
                    self.screen_viewers.pop(s)
                if s in self.header_badges:
                    self.header_badges.pop(s)
                if s in self.header_buttons:
                    self.header_buttons.pop(s)
                
        # 3. Add viewers and containers for newly connected devices
        for s in connected_serials:
            if s not in self.containers:
                viewer = VisualScreenViewer(self, s)
                viewer.setSizePolicy(
                    viewer.sizePolicy().horizontalPolicy(),
                    viewer.sizePolicy().verticalPolicy().Expanding
                )
                self.screen_viewers[s] = viewer
                
                # Container Frame (Device Card)
                container = QFrame()
                c_layout = QVBoxLayout(container)
                c_layout.setContentsMargins(8, 8, 8, 8)
                c_layout.setSpacing(6)
                
                # Title Bar Header
                header = QFrame()
                header.setStyleSheet("background: transparent; border: none;")
                h_layout = QHBoxLayout(header)
                h_layout.setContentsMargins(0, 0, 0, 0)
                h_layout.setSpacing(6)
                
                dev = self.main_window.device_manager.get_device(s)
                name_text = dev["name"] if dev else s
                if len(name_text) > 20:
                    name_text = name_text[:17] + "..."
                    
                name_lbl = QLabel(f"📱 {name_text}")
                name_lbl.setStyleSheet("font-size: 11px; font-weight: bold; color: #f1f5f9; border: none; background: transparent;")
                h_layout.addWidget(name_lbl)
                h_layout.addStretch()
                
                # active/inspecting badge
                active_badge = QLabel("INSPECTING")
                active_badge.setStyleSheet("""
                    QLabel {
                        background-color: rgba(59, 130, 246, 0.15);
                        color: #60a5fa;
                        font-size: 8px;
                        font-weight: bold;
                        padding: 2px 6px;
                        border-radius: 4px;
                        border: 1px solid rgba(59, 130, 246, 0.3);
                    }
                """)
                active_badge.setVisible(False)
                h_layout.addWidget(active_badge)
                self.header_badges[s] = active_badge
                
                # control button
                control_btn = QPushButton("MUTED")
                control_btn.setCheckable(True)
                control_btn.clicked.connect(lambda _, s=s, btn=control_btn: self.toggle_control_state_from_ui(s, btn))
                h_layout.addWidget(control_btn)
                self.header_buttons[s] = control_btn
                
                c_layout.addWidget(header)
                
                # Viewer Layout
                viewer.setStyleSheet("background-color: #020617; border: none; border-radius: 4px;")
                c_layout.addWidget(viewer)
                
                self.containers[s] = container
            
        # 4. Clear layout items safely without destroying the widgets
        while self.screens_grid_layout.count():
            self.screens_grid_layout.takeAt(0)
            
        # 5. Reset column/row stretches to prevent old stretch factors from skewing grid
        for i in range(10):
            self.screens_grid_layout.setRowStretch(i, 0)
            self.screens_grid_layout.setColumnStretch(i, 0)
            
        col_count = 2 if len(connected_serials) > 1 else 1
        for idx, s in enumerate(connected_serials):
            container = self.containers[s]
            row = idx // col_count
            col = idx % col_count
            
            is_active = (s == self.main_window.selected_device_serial)
            is_controlling = s in self.main_window.selected_control_serials
            
            # Active vs Inactive card styling
            if is_active:
                border_color = "rgba(59, 130, 246, 0.8)"  # Vibrant blue
                bg_color = "rgba(30, 41, 59, 0.5)"
            else:
                border_color = "rgba(255, 255, 255, 0.08)"
                bg_color = "rgba(15, 23, 42, 0.4)"
                
            container.setStyleSheet(f"""
                QFrame {{
                    background-color: {bg_color};
                    border: 1.5px solid {border_color};
                    border-radius: 8px;
                }}
            """)
            
            badge = self.header_badges.get(s)
            if badge:
                badge.setVisible(is_active)
                
            btn = self.header_buttons.get(s)
            if btn:
                btn.blockSignals(True)
                btn.setChecked(is_controlling)
                btn.setText("CONTROLLING" if is_controlling else "MUTED")
                if is_controlling:
                    btn.setStyleSheet("""
                        QPushButton {
                            background-color: rgba(16, 185, 129, 0.15);
                            color: #34d399;
                            font-size: 8px;
                            font-weight: bold;
                            padding: 2px 6px;
                            border-radius: 4px;
                            border: 1px solid rgba(16, 185, 129, 0.3);
                        }
                        QPushButton:hover {
                            background-color: rgba(16, 185, 129, 0.25);
                        }
                    """)
                else:
                    btn.setStyleSheet("""
                        QPushButton {
                            background-color: rgba(148, 163, 184, 0.1);
                            color: #94a3b8;
                            font-size: 8px;
                            font-weight: bold;
                            padding: 2px 6px;
                            border-radius: 4px;
                            border: 1px solid rgba(148, 163, 184, 0.2);
                        }
                        QPushButton:hover {
                            background-color: rgba(148, 163, 184, 0.2);
                        }
                    """)
                btn.blockSignals(False)
            
            self.screens_grid_layout.addWidget(container, row, col)
            self.screens_grid_layout.setColumnStretch(col, 1)
            self.screens_grid_layout.setRowStretch(row, 1)
            
        if not connected_serials:
            placeholder = QLabel("Chưa có thiết bị nào kết nối. Hãy kết nối ở tab Devices để hiển thị màn hình.")
            placeholder.setStyleSheet("color: #64748b; font-style: italic; font-size: 12px; margin: 20px; border: none; background: transparent;")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.screens_grid_layout.addWidget(placeholder, 0, 0)

    def display_node_details(self, node: UINode):
        self.fields["text"].setText(node.text)
        self.fields["resource_id"].setText(node.resource_id)
        self.fields["bounds"].setText(str(node.bounds))
        
        # Display correctly based on heuristically resolved clickable state
        is_clickable = node.clickable or "search" in node.resource_id.lower() or "search" in node.content_desc.lower()
        self.fields["clickable"].setText("True" if is_clickable else "False")

    def add_dropped_block(self, name: str, data: dict):
        item = QListWidgetItem(name)
        item.setData(Qt.ItemDataRole.UserRole, dict(data))
        self.canvas.addItem(item)

    def add_direct_click_step(self):
        res_id = self.fields["resource_id"].text()
        text = self.fields["text"].text()
        bounds_str = self.fields["bounds"].text()
        
        step_def = {"type": "click", "name": "Bấm thành phần"}
        
        # Parse coordinates for absolute raw fallback
        cx, cy = 0, 0
        matches = re.findall(r'\d+', bounds_str)
        if len(matches) == 4:
            b = [int(x) for x in matches]
            cx, cy = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2

        if text:
            step_def["selector"] = {"text": text}
            display_text = f"Click: Nút '{text}'"
        elif res_id:
            step_def["selector"] = {"resource_id": res_id}
            name_part = res_id.split('/')[-1]
            display_text = f"Click: Nút '{name_part}'"
        else:
            step_def["type"] = "click_coordinate"
            step_def["x"] = cx
            step_def["y"] = cy
            display_text = f"Click: Tọa độ ({cx}, {cy})"
            
        self.add_dropped_block(display_text, step_def)
        logger.info(f"Direct click block added: {display_text}")

    def add_direct_input_step(self):
        res_id = self.fields["resource_id"].text()
        text = self.fields["text"].text()
        
        step_def = {"type": "input", "name": "Nhập văn bản", "value": ""}
        label_name = text if text else (res_id.split('/')[-1] if res_id else "EditText")
        if res_id:
            step_def["selector"] = {"resource_id": res_id}
            display_text = f"Nhập: '' vào '{label_name}'"
        elif text:
            step_def["selector"] = {"text": text}
            display_text = f"Nhập: '' vào '{label_name}'"
        else:
            display_text = "Nhập: vào trường"
            
        self.add_dropped_block(display_text, step_def)
        logger.info(f"Direct input block added: {display_text}")

    def add_direct_delay_step(self):
        step_def = {"type": "delay", "seconds": 2.0}
        display_text = "Nghỉ chờ: 2.0 giây"
        self.add_dropped_block(display_text, step_def)
        logger.info("Direct separate delay block added")

    def get_control_drivers(self):
        selected_serials = list(self.main_window.selected_control_serials)
        drivers = []
        for s in selected_serials:
            drv = self.main_window.connected_devices.get(s)
            if drv:
                drivers.append(drv)
        if not drivers and self.driver:
            drivers = [self.driver]
        return drivers

    def handle_nav_key(self, key: str):
        from PyQt6.QtWidgets import QApplication
        modifiers = QApplication.keyboardModifiers()
        if modifiers == Qt.KeyboardModifier.ControlModifier:
            self.add_key_step_by_name(key)
        else:
            drivers = self.get_control_drivers()
            if drivers:
                loop = asyncio.get_event_loop()
                async def async_press():
                    try:
                        tasks = []
                        for drv in drivers:
                            tasks.append(loop.run_in_executor(None, drv.press, key))
                        await asyncio.gather(*tasks)
                        logger.info(f"Direct key pressed on {len(drivers)} devices: {key}")
                        await asyncio.sleep(0.5)
                        self.trigger_refresh()
                    except Exception as e:
                        self.handle_ui_exception(e, f"nhấn phím {key.upper()}")
                loop.create_task(async_press())
            else:
                logger.warning("Chưa kết nối thiết bị")

    def add_direct_key_step(self):
        items = ["up", "down", "left", "right", "enter", "back", "home", "menu"]
        key, ok = QInputDialog.getItem(self, "Thêm phím kịch bản", "Chọn phím điều hướng:", items, 0, False)
        if ok and key:
            self.add_key_step_by_name(key)

    def add_key_step_by_name(self, key: str):
        step_def = {"type": "press", "key": key}
        display_text = f"Ấn phím: {key.upper()}"
        self.add_dropped_block(display_text, step_def)
        logger.info(f"Direct key block added: {display_text}")

    def handle_fast_scroll(self, direction: str):
        drivers = self.get_control_drivers()
        if drivers:
            loop = asyncio.get_event_loop()
            async def async_scroll():
                try:
                    swipe_dir = "up" if direction == "down" else "down"
                    tasks = []
                    for drv in drivers:
                        tasks.append(loop.run_in_executor(None, lambda d=drv: d.d.swipe_ext(swipe_dir, scale=0.8)))
                    await asyncio.gather(*tasks)
                    logger.info(f"Direct fast scroll executed on {len(drivers)} devices: {swipe_dir}")
                    await asyncio.sleep(0.3)
                    self.trigger_refresh()
                except Exception as e:
                    self.handle_ui_exception(e, "cuộn màn hình nhanh")
            loop.create_task(async_scroll())
        else:
            logger.warning("Chưa kết nối thiết bị")

    def handle_wheel_scroll(self, direction: str):
        drivers = self.get_control_drivers()
        if not drivers:
            return
            
        # Prevent queue pileups by rate-limiting scroll events to device animation speed
        if getattr(self, "scroll_in_progress", False):
            return
            
        self.scroll_in_progress = True
        loop = asyncio.get_event_loop()
        
        async def async_scroll():
            try:
                tasks = []
                for drv in drivers:
                    tasks.append(loop.run_in_executor(None, lambda d=drv: d.d.swipe_ext(direction, scale=0.45)))
                await asyncio.gather(*tasks)
                logger.info(f"Wheel scroll executed on {len(drivers)} devices: swipe_ext {direction}")
            except Exception as e:
                self.handle_ui_exception(e, "cuộn màn hình bằng chuột")
            finally:
                self.scroll_in_progress = False
                
                # Debounce screen refresh to run only when scroll interaction pauses
                if not hasattr(self, "scroll_refresh_timer"):
                    self.scroll_refresh_timer = QTimer(self)
                    self.scroll_refresh_timer.setSingleShot(True)
                    self.scroll_refresh_timer.timeout.connect(self.trigger_refresh)
                
                self.scroll_refresh_timer.start(250)
                
        loop.create_task(async_scroll())

    def add_direct_scroll_step(self):
        items = ["Cuộn Xuống (Bài viết tiếp)", "Cuộn Lên (Bài viết trước)"]
        sel_item, ok = QInputDialog.getItem(self, "Thêm cuộn kịch bản", "Chọn hướng cuộn nhanh:", items, 0, False)
        if ok and sel_item:
            direction = "up" if "Xuống" in sel_item else "down"
            step_def = {"type": "fast_scroll", "direction": direction}
            display_text = f"Cuộn nhanh: {'XUỐNG' if direction == 'up' else 'LÊN'}"
            self.add_dropped_block(display_text, step_def)
            logger.info(f"Direct fast scroll block added: {display_text}")

    def tpl_add_open_link(self):
        link, ok = QInputDialog.getText(self, "Mở Link", "Nhập URL (Facebook/Bất kỳ):")
        if ok and link.strip():
            self.add_dropped_block(f"Mở link: {link.strip()}", {"type": "open_link", "url": link.strip()})
            self.add_dropped_block("Nghỉ chờ: 4.0 giây", {"type": "delay", "seconds": 4.0})
            logger.info(f"Template: Open link block added: {link.strip()}")

    def tpl_add_like(self):
        self.add_dropped_block(
            "Click: 'Like|Thích|Thích trang|👍'",
            {"type": "click", "selector": {"text": "Like|Thích|Thích trang"}, "required": False}
        )
        self.add_dropped_block("Nghỉ chờ: 1.5 giây", {"type": "delay", "seconds": 1.5})
        logger.info("Template: Like block added")

    def tpl_add_follow(self):
        self.add_dropped_block(
            "Click: 'Theo dõi|Follow|Tham gia nhóm|Join Group'",
            {"type": "click", "selector": {"text": "Theo dõi|Follow|Tham gia nhóm|Join Group"}, "required": False}
        )
        self.add_dropped_block("Nghỉ chờ: 1.5 giây", {"type": "delay", "seconds": 1.5})
        logger.info("Template: Follow block added")

    def tpl_add_scroll(self):
        self.add_dropped_block("Cuộn nhanh: XUỐNG", {"type": "fast_scroll", "direction": "up"})
        self.add_dropped_block("Nghỉ chờ: 1.0 giây", {"type": "delay", "seconds": 1.0})
        logger.info("Template: Scroll block added")

    def tpl_add_comment(self):
        text, ok = QInputDialog.getText(self, "Bình luận", "Nhập nội dung bình luận:")
        if ok and text.strip():
            self.add_dropped_block(
                "Click: 'Bình luận|Comment|Write a comment...|Viết bình luận...'",
                {"type": "click", "selector": {"text": "Bình luận|Comment|Write a comment...|Viết bình luận..."}, "required": False}
            )
            self.add_dropped_block("Nghỉ chờ: 2.0 giây", {"type": "delay", "seconds": 2.0})
            self.add_dropped_block(
                f"Nhập: '{text.strip()}' vào trường nhập",
                {"type": "input", "selector": {"text": "Viết bình luận...|Write a comment...|Bình luận dưới tên...|Bình luận..."}, "value": text.strip(), "required": False}
            )
            self.add_dropped_block("Nghỉ chờ: 1.0 giây", {"type": "delay", "seconds": 1.0})
            logger.info(f"Template: Comment block added: {text.strip()}")

    def tpl_add_send(self):
        self.add_dropped_block(
            "Click: 'Gửi|Đăng|Send|Publish|Post'",
            {"type": "click", "selector": {"text": "Gửi|Đăng|Send|Publish|Post"}, "required": False}
        )
        self.add_dropped_block("Ấn phím: ENTER", {"type": "press", "key": "enter"})
        self.add_dropped_block("Nghỉ chờ: 1.5 giây", {"type": "delay", "seconds": 1.5})
        logger.info("Template: Send/Post block added")

    def create_fb_template(self):
        # Switch to Scripts tab (index 2)
        try:
            self.main_window.nav_group[2].click()
            script_page = self.main_window.page_instances["Scripts"]
            script_page.tpl_combo.setCurrentIndex(0)
            logger.info("Redirected user to the Scripts template configurator")
        except Exception as e:
            logger.error(f"Failed to redirect to Scripts page: {e}")

    def on_canvas_selection_changed(self):
        # When user clicks a block inside the workflow list, automatically populate the update input field
        selected_item = self.canvas.currentItem()
        if not selected_item:
            return
        data = selected_item.data(Qt.ItemDataRole.UserRole)
        
        if data["type"] == "input":
            self.param_field.setText(data.get("value", ""))
        elif data["type"] == "delay":
            self.param_field.setText(str(data.get("seconds", 2.0)))
        elif data["type"] == "click":
            # Strip prefix "Click: '" and suffix "'" if present to edit the custom label easily
            current_text = selected_item.text()
            if current_text.startswith("Click: '") and current_text.endswith("'"):
                self.param_field.setText(current_text[8:-1])
            else:
                self.param_field.setText(current_text)

    def update_selected_block_param(self):
        selected_item = self.canvas.currentItem()
        if not selected_item:
            return
        data = selected_item.data(Qt.ItemDataRole.UserRole)
        param_text = self.param_field.text().strip()
        
        if data["type"] == "input":
            # If the user provides a path ending in .txt, we will treat it specially
            data["value"] = param_text
            sel = data.get("selector", {})
            sel_lbl = list(sel.values())[0].split('/')[-1] if sel else "EditText"
            
            if param_text.endswith(".txt") and os.path.exists(param_text):
                selected_item.setText(f"Nhập: [File: {os.path.basename(param_text)}] vào '{sel_lbl}'")
            else:
                selected_item.setText(f"Nhập: '{param_text}' vào '{sel_lbl}'")
                
        elif data["type"] == "click":
            selected_item.setText(f"Click: '{param_text}'")
        elif data["type"] == "delay":
            try:
                seconds = float(param_text)
                data["seconds"] = seconds
                selected_item.setText(f"Nghỉ chờ: {seconds} giây")
            except ValueError:
                pass
        
        selected_item.setData(Qt.ItemDataRole.UserRole, data)
        self.param_field.clear()

    def clear_workflow(self):
        self.canvas.clear()

    def delete_selected_block(self):
        # Retrieve selected row index and remove the item dynamically
        current_row = self.canvas.currentRow()
        if current_row >= 0:
            deleted_item = self.canvas.takeItem(current_row)
            logger.info(f"Removed step: {deleted_item.text()}")

    def refresh_saved_list(self):
        self.saved_list.clear()
        try:
            rows = self.db.query("SELECT name FROM saved_workflows ORDER BY created_at DESC")
            for r in rows:
                self.saved_list.addItem(r["name"])
        except Exception as e:
            logger.error(f"Error loading saved list: {e}")

    def save_workflow(self):
        if self.canvas.count() == 0:
            return
            
        name, ok = QInputDialog.getText(self, "Lưu kịch bản", "Nhập tên kịch bản tự động:")
        if ok and name.strip():
            steps = []
            for idx in range(self.canvas.count()):
                item = self.canvas.item(idx)
                steps.append(item.data(Qt.ItemDataRole.UserRole))
                
            steps_json = json.dumps(steps)
            try:
                self.db.execute("INSERT OR REPLACE INTO saved_workflows (name, steps_json) VALUES (?, ?)", (name.strip(), steps_json))
                logger.info(f"Kịch bản '{name}' lưu vào cơ sở dữ liệu SQLite thành công!")
                self.refresh_saved_list()
            except Exception as e:
                logger.error(f"Lỗi khi lưu kịch bản: {e}")

    def load_saved_workflow(self, item):
        name = item.text()
        try:
            row = self.db.query_one("SELECT steps_json FROM saved_workflows WHERE name = ?", (name,))
            if row:
                steps = json.loads(row["steps_json"])
                self.canvas.clear()
                for step in steps:
                    step_type = step.get("type", "")
                    label = f"Hành động: {step_type.upper()}"
                    if step_type == "click":
                        sel = step.get("selector", {})
                        label = f"Click: {list(sel.keys())[0]}='{list(sel.values())[0].split('/')[-1]}'"
                    elif step_type == "input":
                        sel = step.get("selector", {})
                        label = f"Nhập: '{step.get('value', '')}' vào {list(sel.keys())[0]}='{list(sel.values())[0].split('/')[-1]}'"
                    elif step_type == "delay":
                        label = f"Nghỉ chờ: {step.get('seconds', 1.0)}s"
                    elif step_type == "press":
                        label = f"Ấn phím: {step.get('key', '').upper()}"
                    elif step_type == "fast_scroll":
                        label = f"Cuộn nhanh: {'XUỐNG' if step.get('direction', 'up') == 'up' else 'LÊN'}"
                    elif step_type == "open_link":
                        label = f"Mở link: {step.get('url', '')}"
                        
                    self.add_dropped_block(label, step)
                logger.info(f"Đã tải kịch bản '{name}' thành công!")
        except Exception as e:
            logger.error(f"Lỗi khi tải kịch bản: {e}")

    def stop_workflow(self):
        self.is_script_running = False
        if self.current_engines:
            logger.info("Dừng kịch bản trên tất cả thiết bị theo yêu cầu...")
            for engine in self.current_engines:
                engine.stop()
            # Immediately show transition states
            self.run_btn.setText("⏳ Đang dừng...")
            self.run_btn.setEnabled(False)
            self.run_btn.setStyleSheet("background-color: #334155; color: #64748b; padding: 8px; font-weight: bold; border-radius: 4px;")
            self.stop_btn.setEnabled(False)
            self.stop_btn.setStyleSheet("background-color: #64748b; color: white; padding: 8px; font-weight: bold; border-radius: 4px;")

    def run_workflow(self):
        drivers = self.get_control_drivers()
        if not drivers:
            logger.error("Chưa kết nối hoặc chọn thiết bị để chạy kịch bản")
            return
            
        steps = []
        for idx in range(self.canvas.count()):
            item = self.canvas.item(idx)
            step_data = dict(item.data(Qt.ItemDataRole.UserRole))
            step_data["_orig_idx"] = idx
            steps.append(step_data)

        self.current_engines = []
        engines_with_serials = []
        for drv in drivers:
            executor = ActionExecutor(drv)
            engine = AutomationEngine(executor)
            engine.is_running = True
            self.current_engines.append(engine)
            engines_with_serials.append((drv.serial, engine))
        
        # Real-time running block animation callback
        def update_step_animation(step_idx: int, status: str, serial: str = None):
            try:
                # Safe GUI updates inside main thread context
                for i in range(self.canvas.count()):
                    item = self.canvas.item(i)
                    if i == step_idx:
                        if status == "running":
                            item.setBackground(QColor(245, 158, 11, 60)) # Glowing gold warning
                            item.setText(f"▶ {item.text().replace('▶ ', '').replace(' (Đang chạy...)', '')} (Đang chạy...)")
                        elif status == "completed":
                            item.setBackground(QColor(16, 185, 129, 60)) # Steady vibrant green
                            item.setText(item.text().replace('▶ ', '').replace(' (Đang chạy...)', ''))
                        elif status == "failed":
                            item.setBackground(QColor(239, 68, 68, 60)) # Alert red
                    else:
                        # Reset background for other items
                        if status == "running" and i < step_idx:
                            item.setBackground(QColor(16, 185, 129, 60)) # Completed steps stay green
                            item.setText(item.text().replace('▶ ', '').replace(' (Đang chạy...)', ''))
                # Force immediate screen refresh to show device changes in real-time
                self.trigger_refresh()
            except RuntimeError:
                pass

        # Update button states to indicate running
        self.run_btn.setEnabled(False)
        self.run_btn.setText("▶ Đang chạy...")
        self.run_btn.setStyleSheet("background-color: #334155; color: #64748b; padding: 8px; font-weight: bold; border-radius: 4px;")
        self.stop_btn.setEnabled(True)
        self.stop_btn.setStyleSheet("background-color: #ef4444; color: white; padding: 8px; font-weight: bold; border-radius: 4px;")

        # Partition jobs if "Chia đều URL" is checked
        distribute = self.distribute_tasks_cb.isChecked()
        jobs = []
        if distribute:
            current_job = []
            for step in steps:
                if step.get("type") == "open_link":
                    if current_job:
                        jobs.append(current_job)
                    current_job = [step]
                else:
                    current_job.append(step)
            if current_job:
                jobs.append(current_job)

        # Keep background refresh timer running to show live loading, but skip hierarchy dump
        # to prevent ADB congestion during script execution
        pass

        self.is_script_running = True
        loop = asyncio.get_event_loop()
        
        async def run_with_callback():
            try:
                if self.sync_steps_cb.isChecked():
                    # Synchronized mode (Step-by-step barrier synchronization)
                    for step_idx, step in enumerate(steps):
                        if not self.is_script_running:
                            logger.info("Workflow execution stopped by user (synchronized)")
                            break
                            
                        tasks = []
                        for serial, engine in engines_with_serials:
                            is_active = (serial == self.main_window.selected_device_serial)
                            cb = (lambda i, stat, s=serial: update_step_animation(i, stat, s)) if (is_active or len(engines_with_serials) == 1) else None
                            tasks.append(engine.run_step(step_idx, step, status_callback=cb))
                        
                        results = await asyncio.gather(*tasks, return_exceptions=True)
                        
                        # Halt if any required step failed
                        should_halt = False
                        halt_reason = None
                        for res in results:
                            if isinstance(res, Exception) or res is False:
                                if step.get("required", True):
                                    should_halt = True
                                    if isinstance(res, Exception):
                                        halt_reason = res
                                    break
                        if should_halt:
                            logger.error("A device failed a required step. Halting entire workflow to maintain sync.")
                            if halt_reason:
                                self.handle_ui_exception(halt_reason, f"chạy bước {step_idx + 1} của kịch bản")
                            break
                            
                        await asyncio.sleep(0.5)
                else:
                    # Independent mode (Let each device run at its own speed)
                    tasks = []
                    for idx, (serial, engine) in enumerate(engines_with_serials):
                        is_active = (serial == self.main_window.selected_device_serial)
                        cb = (lambda i, stat, s=serial: update_step_animation(i, stat, s)) if (is_active or len(engines_with_serials) == 1) else None
                        
                        if distribute and jobs:
                            device_steps = []
                            for job_idx, job in enumerate(jobs):
                                if job_idx % len(engines_with_serials) == idx:
                                    device_steps.extend(job)
                        else:
                            device_steps = steps
                            
                        tasks.append(engine.run_workflow(device_steps, status_callback=cb))
                    
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    for res in results:
                        if isinstance(res, Exception):
                            self.handle_ui_exception(res, "chạy kịch bản tự động")
                            break
            except Exception as e:
                self.handle_ui_exception(e, "chạy kịch bản tự động")
            finally:
                # Reset buttons states
                try:
                    self.run_btn.setEnabled(True)
                    self.run_btn.setText("▶ Chạy kịch bản")
                    self.run_btn.setStyleSheet("background-color: #10b981; color: white; padding: 8px; font-weight: bold; border-radius: 4px;")
                    self.stop_btn.setEnabled(False)
                    self.stop_btn.setStyleSheet("background-color: #64748b; color: white; padding: 8px; font-weight: bold; border-radius: 4px;")
                except RuntimeError:
                    pass
                self.current_engines = []
                self.is_script_running = False
                
                # Resume background refresh loop
                if self.auto_refresh_cb.isChecked():
                    self.refresh_timer.start(1500)
                self.trigger_refresh()
            
        loop.create_task(run_with_callback())

    def toggle_control_state_from_ui(self, serial: str, btn: QPushButton):
        if btn.isChecked():
            self.main_window.selected_control_serials.add(serial)
            btn.setText("CONTROLLING")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(16, 185, 129, 0.15);
                    color: #34d399;
                    font-size: 8px;
                    font-weight: bold;
                    padding: 2px 6px;
                    border-radius: 4px;
                    border: 1px solid rgba(16, 185, 129, 0.3);
                }
                QPushButton:hover {
                    background-color: rgba(16, 185, 129, 0.25);
                }
            """)
            logger.info(f"Added device {serial} to control group")
        else:
            self.main_window.selected_control_serials.discard(serial)
            btn.setText("MUTED")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(148, 163, 184, 0.1);
                    color: #94a3b8;
                    font-size: 8px;
                    font-weight: bold;
                    padding: 2px 6px;
                    border-radius: 4px;
                    border: 1px solid rgba(148, 163, 184, 0.2);
                }
                QPushButton:hover {
                    background-color: rgba(148, 163, 184, 0.2);
                }
            """)
            logger.info(f"Removed device {serial} from control group")
            
        # Update dynamic counts in inspector title label
        connected_serials = list(self.main_window.connected_devices.keys())
        num_connected = len(connected_serials)
        num_controlled = len(self.main_window.selected_control_serials)
        self.title_label.setText(f"Visual Real-Time Screen Inspector (Đang điều khiển: {num_controlled} / {num_connected})")
        
        # Sync with Devices Page table/grid if visible
        dev_page = self.main_window.page_instances.get("Devices")
        if dev_page:
            dev_page.load_devices()

    def exec_immediate_click(self):
        drivers = self.get_control_drivers()
        if not drivers:
            logger.warning("Chưa kết nối thiết bị")
            return
            
        res_id = self.fields["resource_id"].text()
        text = self.fields["text"].text()
        bounds_str = self.fields["bounds"].text()
        
        cx, cy = 0, 0
        matches = re.findall(r'\d+', bounds_str)
        if len(matches) == 4:
            b = [int(x) for x in matches]
            cx, cy = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
            
        loop = asyncio.get_event_loop()
        
        async def async_click():
            try:
                tasks = []
                if text or res_id:
                    for drv in drivers:
                        executor = ActionExecutor(drv)
                        selector = {}
                        if text:
                            selector["text"] = text
                        else:
                            selector["resource_id"] = res_id
                        tasks.append(loop.run_in_executor(None, executor.find_and_act, selector, "click", None, 3.0))
                else:
                    for drv in drivers:
                        tasks.append(loop.run_in_executor(None, drv.click, cx, cy))
                        
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for res in results:
                    if isinstance(res, Exception):
                        raise res
                logger.info(f"Executed immediate click on {len(drivers)} devices")
                await asyncio.sleep(0.5)
                self.trigger_refresh()
            except Exception as e:
                self.handle_ui_exception(e, "bấm màn hình")
                
        loop.create_task(async_click())

    def exec_immediate_input(self):
        drivers = self.get_control_drivers()
        if not drivers:
            logger.warning("Chưa kết nối thiết bị")
            return
            
        res_id = self.fields["resource_id"].text()
        text = self.fields["text"].text()
        
        val, ok = QInputDialog.getText(self, "Nhập Ngay", "Nhập văn bản cần gửi tới các thiết bị:")
        if not ok or not val:
            return
            
        loop = asyncio.get_event_loop()
        
        async def async_input():
            try:
                tasks = []
                selector = {}
                if res_id:
                    selector["resource_id"] = res_id
                elif text:
                    selector["text"] = text
                    
                if selector:
                    for drv in drivers:
                        executor = ActionExecutor(drv)
                        tasks.append(loop.run_in_executor(None, executor.find_and_act, selector, "input", val, 5.0))
                else:
                    for drv in drivers:
                        tasks.append(loop.run_in_executor(None, drv.send_text, val))
                        
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for res in results:
                    if isinstance(res, Exception):
                        raise res
                logger.info(f"Executed immediate input '{val}' on {len(drivers)} devices")
                await asyncio.sleep(0.5)
                self.trigger_refresh()
            except Exception as e:
                self.handle_ui_exception(e, "nhập văn bản")
        
        loop.create_task(async_input())

    def handle_ui_exception(self, e: Exception, context_msg: str):
        err_str = str(e)
        if "SecurityException" in err_str or "INJECT_EVENTS" in err_str or isinstance(e, PermissionError):
            QMessageBox.critical(
                self,
                "Lỗi bảo mật thiết bị (Security Exception)",
                f"Lỗi khi thực hiện <b>{context_msg}</b> do thiếu quyền bảo mật hệ thống.<br/><br/>"
                f"<b>Cách khắc phục:</b><br/>"
                f"1. Mở <b>Cài đặt -> Tùy chọn nhà phát triển</b> trên điện thoại của bạn.<br/>"
                f"2. Tìm và <b>BẬT</b> mục <b>'Gỡ lỗi USB (Cài đặt bảo mật)'</b> (USB debugging (Security settings)) hoặc <b>'Cho phép mô phỏng thao tác chạm'</b>.<br/>"
                f"3. Thử lại sau khi đã bật."
            )
        else:
            logger.error(f"{context_msg} thất bại: {e}")
