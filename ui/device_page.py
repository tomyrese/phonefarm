import os
import asyncio
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
                             QCheckBox, QGridLayout, QScrollArea, QFormLayout)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap
from core.uiautomator_manager import UIAutomatorManager
from loguru import logger

class DeviceNameWidget(QWidget):
    def __init__(self, name, subtitle="Android Phone"):
        super().__init__()
        main_lay = QHBoxLayout(self)
        main_lay.setContentsMargins(10, 6, 10, 6)
        main_lay.setSpacing(12)
        main_lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        
        # Phone Icon outline
        icon_lbl = QLabel()
        current_dir = os.path.dirname(os.path.abspath(__file__))
        phone_icon_path = os.path.join(current_dir, "phone_icon.png")
        pix = QPixmap(phone_icon_path)
        icon_lbl.setPixmap(pix)
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        main_lay.addWidget(icon_lbl)
        
        # Text layout
        text_lay = QVBoxLayout()
        text_lay.setContentsMargins(0, 0, 0, 0)
        text_lay.setSpacing(2)
        
        formatted_name = name
        if name:
            # Capitalize model/brand name nicely (e.g. samsung sm-a125f -> Samsung Sm-A125f)
            parts = name.split()
            formatted_name = " ".join(p.capitalize() for p in parts)

        title_lbl = QLabel(formatted_name)
        title_lbl.setStyleSheet("font-weight: bold; color: #FFFFFF; font-size: 13px; background: transparent; border: none;")
        
        sub_lbl = QLabel(subtitle)
        sub_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; background: transparent; border: none;")
        
        text_lay.addWidget(title_lbl)
        text_lay.addWidget(sub_lbl)
        main_lay.addLayout(text_lay)

class MonospaceTagWidget(QWidget):
    def __init__(self, text):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        
        lbl = QLabel(text)
        lbl.setStyleSheet("""
            QLabel {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 6px;
                color: #CBD5E1;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                padding: 4px 8px;
            }
        """)
        lay.addWidget(lbl)

class BadgeWidget(QWidget):
    def __init__(self, text, bg_color, text_color, border_color):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        lbl = QLabel(text)
        lbl.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                border: 1px solid {border_color};
                border-radius: 6px;
                color: {text_color};
                font-weight: 600;
                font-size: 11px;
                padding: 3px 8px;
            }}
        """)
        lay.addWidget(lbl)

class BatteryBadgeWidget(QWidget):
    def __init__(self, pct_str):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        pct = 100
        try:
            cleaned = pct_str.replace("🔋", "").replace("%", "").strip()
            pct = int(cleaned)
        except:
            pass
            
        if pct >= 80:
            bg = "rgba(16, 185, 129, 0.12)"
            fg = "#34D399"
            border = "rgba(16, 185, 129, 0.25)"
            icon = "🔋"
        elif pct >= 30:
            bg = "rgba(245, 158, 11, 0.12)"
            fg = "#FBBF24"
            border = "rgba(245, 158, 11, 0.25)"
            icon = "🔋"
        else:
            bg = "rgba(239, 68, 68, 0.12)"
            fg = "#F87171"
            border = "rgba(239, 68, 68, 0.25)"
            icon = "🪫"
            
        lbl = QLabel(f"{icon} {pct}%")
        lbl.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 6px;
                color: {fg};
                font-weight: 600;
                font-size: 11px;
                padding: 3px 8px;
            }}
        """)
        lay.addWidget(lbl)

class StatusBadgeWidget(QWidget):
    def __init__(self, status):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        if status == "Controlling":
            bg = "rgba(79, 140, 255, 0.1)"
            fg = "#4F8CFF"
            border = "rgba(79, 140, 255, 0.25)"
            dot_color = "#4F8CFF"
        elif status == "Online":
            bg = "rgba(16, 185, 129, 0.1)"
            fg = "#10B981"
            border = "rgba(16, 185, 129, 0.25)"
            dot_color = "#10B981"
        else:
            bg = "rgba(156, 163, 175, 0.1)"
            fg = "#9CA3AF"
            border = "rgba(156, 163, 175, 0.2)"
            dot_color = "#9CA3AF"
            
        container = QFrame()
        container.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 6px;
            }}
        """)
        c_lay = QHBoxLayout(container)
        c_lay.setContentsMargins(8, 3, 8, 3)
        c_lay.setSpacing(6)
        c_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        dot = QLabel("●")
        dot.setStyleSheet(f"color: {dot_color}; font-size: 10px; background: transparent; border: none;")
        
        text = QLabel(status)
        text.setStyleSheet(f"color: {fg}; font-size: 11px; font-weight: 600; background: transparent; border: none;")
        
        c_lay.addWidget(dot)
        c_lay.addWidget(text)
        
        lay.addWidget(container)

class ActionButtonsWidget(QWidget):
    def __init__(self, serial, page):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        is_connected = serial in page.main_window.connected_devices
        
        if not is_connected:
            btn = QPushButton("Connect")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #4F8CFF;
                    color: white;
                    border-radius: 6px;
                    padding: 5px 12px;
                    font-weight: 600;
                    font-size: 11px;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #3b76e0;
                }
            """)
            btn.clicked.connect(lambda _, s=serial: page.connect_device(s))
            lay.addWidget(btn)
        else:
            inspect_btn = QPushButton("Inspect")
            inspect_btn.setStyleSheet("""
                QPushButton {
                    background-color: #10B981;
                    color: white;
                    border-radius: 6px;
                    padding: 5px 12px;
                    font-weight: 600;
                    font-size: 11px;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #059669;
                }
            """)
            inspect_btn.clicked.connect(lambda _, s=serial: page.inspect_device(s))
            lay.addWidget(inspect_btn)
            
            disc_btn = QPushButton("Disconnect")
            disc_btn.setStyleSheet("""
                QPushButton {
                    background-color: #EF4444;
                    color: white;
                    border-radius: 6px;
                    padding: 5px 12px;
                    font-weight: 600;
                    font-size: 11px;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #dc2626;
                }
            """)
            disc_btn.clicked.connect(lambda _, s=serial: page.disconnect_device(s))
            lay.addWidget(disc_btn)

class DevicePage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.adb = main_window.adb_manager
        self.dm = main_window.device_manager
        self.init_ui()
        
        # Auto refresh devices table every 5 seconds
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_devices)
        self.timer.start(5000)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header Title
        title_label = QLabel("Device Manager")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #FFFFFF; border: none; background: transparent;")
        layout.addWidget(title_label)

        toolbar_layout = QHBoxLayout()
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(12)
        
        self.scan_btn = QPushButton("+ Scan")
        self.scan_btn.setStyleSheet("""
            QPushButton {
                background-color: #4F8CFF;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover {
                background-color: #3b76e0;
            }
        """)
        self.scan_btn.clicked.connect(self.load_devices)
        toolbar_layout.addWidget(self.scan_btn)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #181D2A;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                border: 1px solid #252D3D;
            }
            QPushButton:hover {
                background-color: #22293A;
            }
        """)
        self.refresh_btn.clicked.connect(self.load_devices)
        toolbar_layout.addWidget(self.refresh_btn)

        self.connect_all_btn = QPushButton("Connect All")
        self.connect_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover {
                background-color: #059669;
            }
        """)
        self.connect_all_btn.clicked.connect(self.connect_all_devices)
        toolbar_layout.addWidget(self.connect_all_btn)

        self.disconnect_all_btn = QPushButton("Disconnect All")
        self.disconnect_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #EF4444;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover {
                background-color: #dc2626;
            }
        """)
        self.disconnect_all_btn.clicked.connect(self.disconnect_all_devices)
        toolbar_layout.addWidget(self.disconnect_all_btn)

        self.select_all_btn = QPushButton("Select All")
        self.select_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #181D2A;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                border: 1px solid #252D3D;
            }
            QPushButton:hover {
                background-color: #22293A;
            }
        """)
        self.select_all_btn.clicked.connect(self.control_all_devices)
        toolbar_layout.addWidget(self.select_all_btn)

        self.clear_select_btn = QPushButton("Clear Selection")
        self.clear_select_btn.setStyleSheet("""
            QPushButton {
                background-color: #181D2A;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                border: 1px solid #252D3D;
            }
            QPushButton:hover {
                background-color: #22293A;
            }
        """)
        self.clear_select_btn.clicked.connect(self.mute_all_devices)
        toolbar_layout.addWidget(self.clear_select_btn)

        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)

        # Device Table Widget
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(56)
        self.table.setShowGrid(False)
        
        # Explicit horizontal header items with alignment
        headers = ["☑", "Device", "Serial", "Android", "Resolution", "Battery", "Status", "Actions"]
        for idx, text in enumerate(headers):
            item = QTableWidgetItem(text)
            if idx in (1, 2):
                item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            else:
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
            self.table.setHorizontalHeaderItem(idx, item)

        # Specific column width configurations for balanced visual distribution
        self.table.setColumnWidth(0, 48)   # Checkbox
        self.table.setColumnWidth(2, 140)  # Serial
        self.table.setColumnWidth(3, 110)  # Android
        self.table.setColumnWidth(4, 110)  # Resolution
        self.table.setColumnWidth(5, 100)  # Battery
        self.table.setColumnWidth(6, 130)  # Status
        self.table.setColumnWidth(7, 180)  # Actions
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)   # Checkbox
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch) # Device name fills leftover space
        
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 12px;
            }
            QHeaderView::section {
                background-color: #131722;
                color: #9CA3AF;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 11px;
                border-bottom: 1px solid #252D3D;
            }
        """)
        self.table.setMaximumHeight(240)
        layout.addWidget(self.table)

        # Active Devices Panel (Visual Phone Farm Grid Layout)
        self.grid_title = QLabel("Đang hoạt động (Connected Devices Grid)")
        self.grid_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #10b981; margin-top: 15px; border: none;")
        layout.addWidget(self.grid_title)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("background: transparent; border: none;")
        
        self.grid_widget = QWidget()
        self.grid_widget.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(20)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        
        self.scroll_area.setWidget(self.grid_widget)
        layout.addWidget(self.scroll_area)
        
        self.load_devices()

    def load_devices(self):
        if getattr(self, "load_in_progress", False):
            return
        self.load_in_progress = True
        loop = asyncio.get_event_loop()
        loop.create_task(self.load_devices_async())

    async def load_devices_async(self):
        try:
            devices = await asyncio.to_thread(self.dm.scan_devices)
            self.cached_devices = devices
            self.table.setRowCount(len(devices))
            
            for idx, dev in enumerate(devices):
                serial = dev["serial"]
                is_controlling = serial in self.main_window.selected_control_serials
                is_connected = serial in self.main_window.connected_devices
                
                # Column 0: Checkbox
                cb_widget = QWidget()
                cb_layout = QHBoxLayout(cb_widget)
                cb_layout.setContentsMargins(0, 0, 0, 0)
                cb_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cb = QCheckBox()
                cb.blockSignals(True)
                cb.setChecked(is_controlling)
                cb.blockSignals(False)
                cb.stateChanged.connect(lambda state, s=serial: self.on_control_checkbox_changed(s, state))
                cb_layout.addWidget(cb)
                self.table.setCellWidget(idx, 0, cb_widget)
                
                # Column 1: DeviceNameWidget
                name_widget = DeviceNameWidget(dev["name"])
                self.table.setCellWidget(idx, 1, name_widget)
                
                # Column 2: Serial (Monospace tag aligned left)
                serial_widget = MonospaceTagWidget(serial)
                self.table.setCellWidget(idx, 2, serial_widget)
                
                # Column 3: Android Version (Purple pill badge)
                android_widget = BadgeWidget(
                    f"Android {dev['android_version']}", 
                    "rgba(139, 92, 246, 0.12)", 
                    "#C084FC", 
                    "rgba(139, 92, 246, 0.25)"
                )
                self.table.setCellWidget(idx, 3, android_widget)
                
                # Column 4: Resolution (Teal pill badge)
                res_widget = BadgeWidget(
                    dev["resolution"], 
                    "rgba(13, 148, 136, 0.12)", 
                    "#2DD4BF", 
                    "rgba(13, 148, 136, 0.25)"
                )
                self.table.setCellWidget(idx, 4, res_widget)
                
                # Column 5: Battery (Color-coded dynamic battery status badge)
                bat_widget = BatteryBadgeWidget(f"{dev['battery_level']}%")
                self.table.setCellWidget(idx, 5, bat_widget)
                
                # Column 6: StatusBadgeWidget
                status_str = "Controlling" if is_controlling else ("Online" if is_connected else "Offline")
                status_widget = StatusBadgeWidget(status_str)
                self.table.setCellWidget(idx, 6, status_widget)
                
                # Column 7: ActionButtonsWidget
                actions_widget = ActionButtonsWidget(serial, self)
                self.table.setCellWidget(idx, 7, actions_widget)
                
            self.update_connected_grid()
        except Exception as e:
            logger.error(f"Error loading devices asynchronously: {e}")
        finally:
            self.load_in_progress = False

    def connect_device(self, serial: str):
        loop = asyncio.get_event_loop()
        loop.create_task(self.connect_device_async(serial))

    async def connect_device_async(self, serial: str):
        logger.info(f"User requested connection to: {serial}")
        
        # Show "Connecting..." status on the button to provide immediate visual feedback
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 1)
            if item and item.text() == serial:
                btn = self.table.cellWidget(row, 6)
                if btn:
                    btn.setText("Connecting...")
                    btn.setEnabled(False)
                    btn.setStyleSheet("background-color: #4b5563; color: #9ca3af; border-radius: 4px; padding: 4px 8px; font-size: 11px;")
        
        u2_driver = UIAutomatorManager(serial)
        success = await asyncio.to_thread(u2_driver.connect)
        
        if success:
            self.main_window.connected_devices[serial] = u2_driver
            self.main_window.selected_control_serials.add(serial)
            self.main_window.set_active_device(serial, u2_driver)
            logger.info(f"Connected to device serial: {serial} via uiautomator2")
            self.load_devices()
            
            # Navigate directly to UI Inspector Page automatically to provide excellent UX
            self.main_window.nav_group[1].setChecked(True)
            self.main_window.stacked_widget.setCurrentIndex(1)
            self.main_window.page_instances["UI Inspector"].trigger_refresh()
        else:
            logger.error(f"Failed connection setup to: {serial}")
            self.load_devices()

    def disconnect_device(self, serial: str):
        if serial in self.main_window.connected_devices:
            self.main_window.connected_devices.pop(serial, None)
            self.main_window.selected_control_serials.discard(serial)
            logger.info(f"Disconnected device: {serial}")
            if self.main_window.selected_device_serial == serial:
                if self.main_window.connected_devices:
                    next_serial = list(self.main_window.connected_devices.keys())[0]
                    self.main_window.set_active_device(next_serial, self.main_window.connected_devices[next_serial])
                else:
                    self.main_window.set_active_device(None, None)
            self.load_devices()

    def inspect_device(self, serial: str):
        u2_driver = self.main_window.connected_devices.get(serial)
        if u2_driver:
            self.main_window.set_active_device(serial, u2_driver)
            # Navigate directly to UI Inspector Page automatically
            self.main_window.nav_group[1].setChecked(True)
            self.main_window.stacked_widget.setCurrentIndex(1)
            self.main_window.page_instances["UI Inspector"].trigger_refresh()

    def on_control_checkbox_changed(self, serial: str, state):
        loop = asyncio.get_event_loop()
        loop.create_task(self.on_control_checkbox_changed_async(serial, state))

    async def on_control_checkbox_changed_async(self, serial: str, state):
        if state == 2 or state == Qt.CheckState.Checked:
            if serial not in self.main_window.connected_devices:
                logger.info(f"Checking device {serial} - auto connecting...")
                u2_driver = UIAutomatorManager(serial)
                success = await asyncio.to_thread(u2_driver.connect)
                if success:
                    self.main_window.connected_devices[serial] = u2_driver
                    self.main_window.set_active_device(serial, u2_driver)
                    logger.info(f"Auto-connected {serial}")
                else:
                    logger.error(f"Failed auto-connect {serial}")
                    self.load_devices()
                    return
            self.main_window.selected_control_serials.add(serial)
        else:
            self.main_window.selected_control_serials.discard(serial)
        self.load_devices()

    def update_connected_grid(self):
        # Clear existing widgets from grid layout
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
                
        connected_serials = list(self.main_window.connected_devices.keys())
        devices = getattr(self, "cached_devices", [])
        connected_devs = [d for d in devices if d["serial"] in connected_serials]
        
        num_connected = len(connected_serials)
        num_controlled = len(self.main_window.selected_control_serials)
        self.grid_title.setText(f"Đang hoạt động (Đang điều khiển: {num_controlled} | Đã kết nối: {num_connected})")
        
        col_count = 3
        for idx, dev in enumerate(connected_devs):
            card = QFrame()
            card.setMinimumWidth(280)
            card.setMaximumWidth(360)
            card.setStyleSheet("""
                QFrame {
                    background-color: rgba(30, 41, 59, 0.6);
                    border-radius: 12px;
                    border: 1px solid rgba(16, 185, 129, 0.3);
                }
            """)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(15, 15, 15, 15)
            card_layout.setSpacing(6)
            
            # Header row
            header = QHBoxLayout()
            name_lbl = QLabel(dev["name"])
            name_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #f1f5f9; border: none; background: transparent;")
            header.addWidget(name_lbl)
            header.addStretch()
            
            is_controlling = dev["serial"] in self.main_window.selected_control_serials
            dot_color = "#10b981" if is_controlling else "#3b82f6"
            dot_text = "● Controlling" if is_controlling else "● Connected"
            status_lbl = QLabel(dot_text)
            status_lbl.setStyleSheet(f"font-size: 11px; font-weight: bold; color: {dot_color}; border: none; background: transparent;")
            header.addWidget(status_lbl)
            card_layout.addLayout(header)
            
            # Details Form
            details = QFormLayout()
            details.setSpacing(6)
            details.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
            details.setFormAlignment(Qt.AlignmentFlag.AlignLeft)
            
            def add_row(lbl_text, val_text):
                lbl = QLabel(lbl_text)
                lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 600; border: none; background: transparent;")
                val = QLabel(val_text)
                val.setStyleSheet("color: #cbd5e1; font-size: 11px; border: none; background: transparent;")
                details.addRow(lbl, val)
                
            add_row("Serial:", dev["serial"])
            add_row("OS Version:", f"Android {dev['android_version']}")
            add_row("Resolution:", dev["resolution"])
            add_row("Battery:", f"{dev['battery_level']}%")
            card_layout.addLayout(details)
            
            # Action panel
            btn_layout = QHBoxLayout()
            cb = QCheckBox("Multi-control")
            cb.setStyleSheet("color: #cbd5e1; font-size: 11px; border: none; background: transparent;")
            cb.setChecked(is_controlling)
            cb.stateChanged.connect(lambda state, s=dev["serial"]: self.on_control_checkbox_changed(s, state))
            btn_layout.addWidget(cb)
            btn_layout.addStretch()
            
            disc_btn = QPushButton("Disconnect")
            disc_btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(239, 68, 68, 0.1);
                    color: #f87171;
                    border: 1px solid rgba(239, 68, 68, 0.2);
                    border-radius: 4px;
                    padding: 4px 8px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #ef4444;
                    color: white;
                }
            """)
            disc_btn.clicked.connect(lambda _, s=dev["serial"]: self.disconnect_device(s))
            btn_layout.addWidget(disc_btn)
            card_layout.addLayout(btn_layout)
            
            row = idx // col_count
            col = idx % col_count
            self.grid_layout.addWidget(card, row, col)
            
        # Add stretch spacer to prevent grid card skewing when columns are empty
        if connected_devs:
            row_count = (len(connected_devs) - 1) // col_count + 1
            self.grid_layout.setColumnStretch(col_count, 1)
            self.grid_layout.setRowStretch(row_count, 1)
            
        if not connected_devs:
            placeholder = QLabel("Chưa có thiết bị nào kết nối. Bấm 'Connect' ở danh sách phía trên để bắt đầu.")
            placeholder.setStyleSheet("color: #64748b; font-style: italic; font-size: 12px; margin: 15px; border: none; background: transparent;")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid_layout.addWidget(placeholder, 0, 0)

    def restart_adb(self):
        self.adb.kill_server()
        self.adb.start_server()
        self.load_devices()
        
    def refresh(self):
        self.load_devices()

    def connect_all_devices(self):
        devices = getattr(self, "cached_devices", [])
        if not devices:
            return
        loop = asyncio.get_event_loop()
        for dev in devices:
            serial = dev["serial"]
            if serial not in self.main_window.connected_devices:
                loop.create_task(self.connect_device_async(serial))

    def disconnect_all_devices(self):
        connected_serials = list(self.main_window.connected_devices.keys())
        for s in connected_serials:
            self.disconnect_device(s)

    def control_all_devices(self):
        devices = getattr(self, "cached_devices", [])
        loop = asyncio.get_event_loop()
        for dev in devices:
            serial = dev["serial"]
            self.main_window.selected_control_serials.add(serial)
            if serial not in self.main_window.connected_devices:
                loop.create_task(self.connect_device_async(serial))
        self.load_devices()

    def mute_all_devices(self):
        self.main_window.selected_control_serials.clear()
        self.load_devices()
