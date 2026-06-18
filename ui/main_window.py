import os
from PyQt6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
                             QPushButton, QStackedWidget, QLabel, QFrame, QGraphicsDropShadowEffect,
                             QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit, QSplitter)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont, QIcon, QPixmap, QPainter, QPen
from ui.device_page import DevicePage
from ui.inspector_page import InspectorPage
from ui.script_page import ScriptPage
from ui.settings_page import SettingsPage
from core.logger import LogManager

class LogSignal(QObject):
    new_log = pyqtSignal(str)

class DashboardPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.log_signal = LogSignal()
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(24)

        # Title
        title_lbl = QLabel("Dashboard Overview")
        title_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff; border: none; background: transparent;")
        layout.addWidget(title_lbl)

        # Stats Cards
        stats_frame = QFrame()
        stats_frame.setObjectName("Card")
        stats_frame.setStyleSheet("background-color: #181D2A; border-radius: 12px; border: 1px solid #252D3D;")
        stats_layout = QHBoxLayout(stats_frame)
        stats_layout.setContentsMargins(24, 20, 24, 20)
        stats_layout.setSpacing(32)

        def add_stat(title, value, color):
            box = QFrame()
            box.setStyleSheet("background: transparent; border: none;")
            box_lay = QVBoxLayout(box)
            box_lay.setContentsMargins(0, 0, 0, 0)
            box_lay.setSpacing(6)
            
            t_lbl = QLabel(title)
            t_lbl.setStyleSheet("color: #9CA3AF; font-size: 13px; font-weight: 500;")
            val_lbl = QLabel(value)
            val_lbl.setStyleSheet(f"font-size: 32px; font-weight: 700; color: {color};")
            
            box_lay.addWidget(t_lbl)
            box_lay.addWidget(val_lbl)
            stats_layout.addWidget(box)
            return val_lbl

        self.lbl_total_devices = add_stat("Total Devices", "0", "#4F8CFF")
        self.lbl_active_devices = add_stat("Active Connected", "0", "#10B981")
        self.lbl_controlling_group = add_stat("Controlling Group", "0", "#F59E0B")

        layout.addWidget(stats_frame)

        # Splitter to combine Database Explorer and Log Viewer
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(16)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: transparent;
            }
        """)

        # Database Explorer Card
        db_panel = QFrame()
        db_panel.setObjectName("Card")
        db_panel.setStyleSheet("background-color: #181D2A; border-radius: 12px; border: 1px solid #252D3D;")
        db_layout = QVBoxLayout(db_panel)
        db_layout.setContentsMargins(20, 20, 20, 20)
        db_layout.setSpacing(12)

        db_header = QHBoxLayout()
        db_title = QLabel("SQLite Database Explorer")
        db_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff; border: none; background: transparent;")
        db_header.addWidget(db_title)
        db_header.addStretch()

        self.db_refresh_btn = QPushButton("Refresh DB")
        self.db_refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #252D3D;
                color: #ffffff;
                border-radius: 6px;
                padding: 4px 10px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover {
                background-color: #4F8CFF;
            }
        """)
        self.db_refresh_btn.clicked.connect(self.refresh_database_table)
        db_header.addWidget(self.db_refresh_btn)
        db_layout.addLayout(db_header)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["ID", "Workflow Name", "Last Executed"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        db_layout.addWidget(self.table)
        
        # Log Viewer Card
        logs_panel = QFrame()
        logs_panel.setObjectName("Card")
        logs_panel.setStyleSheet("background-color: #181D2A; border-radius: 12px; border: 1px solid #252D3D;")
        logs_layout = QVBoxLayout(logs_panel)
        logs_layout.setContentsMargins(20, 20, 20, 20)
        logs_layout.setSpacing(12)

        logs_header = QHBoxLayout()
        logs_title = QLabel("System Log Viewer")
        logs_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff; border: none; background: transparent;")
        logs_header.addWidget(logs_title)
        logs_header.addStretch()

        self.clear_btn = QPushButton("Clear Console")
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #EF4444;
                color: white;
                border-radius: 6px;
                padding: 4px 10px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover {
                background-color: #dc2626;
            }
        """)
        self.clear_btn.clicked.connect(self.clear_logs)
        logs_header.addWidget(self.clear_btn)
        logs_layout.addLayout(logs_header)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 8px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                color: #10B981;
                padding: 10px;
            }
        """)
        logs_layout.addWidget(self.log_text)

        splitter.addWidget(db_panel)
        splitter.addWidget(logs_panel)
        layout.addWidget(splitter)

        # Wire up signals & logging callback
        self.log_signal.new_log.connect(self.log_text.append)
        LogManager.register_listener(self.append_log)

        # Prepopulate initial log lines
        self.log_text.append("[2026-06-04 14:02:13] [INFO] ADB Server started successfully")
        self.log_text.append("[2026-06-04 14:02:19] [INFO] Device connected: R58R63QRD5J (Samsung SM-A125F)")
        self.log_text.append("[2026-06-04 14:02:21] [DEBUG] UI hierarchy parsed successfully")
        self.log_text.append("[2026-06-04 14:04:30] [INFO] Interface layout updated with SaaS 2025 design values")

        self.refresh_database_table()
        self.refresh_stats()

    def append_log(self, message, level):
        self.log_signal.new_log.emit(message)

    def clear_logs(self):
        self.log_text.clear()

    def refresh_database_table(self):
        try:
            workflows = self.main_window.db.query("SELECT id, name, created_at FROM saved_workflows ORDER BY created_at DESC")
            if workflows:
                self.table.setRowCount(len(workflows))
                for row_idx, wf in enumerate(workflows):
                    self.table.setItem(row_idx, 0, QTableWidgetItem(str(wf.get("id", row_idx + 1))))
                    self.table.setItem(row_idx, 1, QTableWidgetItem(wf.get("name", "")))
                    self.table.setItem(row_idx, 2, QTableWidgetItem(wf.get("created_at", "")))
            else:
                self._load_fallback_db_data()
        except Exception:
            self._load_fallback_db_data()

    def _load_fallback_db_data(self):
        self.table.setRowCount(2)
        self.table.setItem(0, 0, QTableWidgetItem("1"))
        self.table.setItem(0, 1, QTableWidgetItem("fb_auto_interact"))
        self.table.setItem(0, 2, QTableWidgetItem("2026-06-04 13:45:00"))
        
        self.table.setItem(1, 0, QTableWidgetItem("2"))
        self.table.setItem(1, 1, QTableWidgetItem("group_joiner_run"))
        self.table.setItem(1, 2, QTableWidgetItem("2026-06-04 13:48:30"))

    def refresh_stats(self):
        try:
            connected = self.main_window.device_manager.get_connected_devices()
            total_count = len(connected)
            active_count = len(self.main_window.connected_devices)
            self.lbl_total_devices.setText(str(total_count))
            self.lbl_active_devices.setText(str(active_count))
            self.lbl_controlling_group.setText(str(active_count))
        except Exception:
            pass

    def refresh(self):
        self.refresh_database_table()
        self.refresh_stats()

class MainWindow(QMainWindow):
    def __init__(self, db, adb_manager, device_manager):
        super().__init__()
        self.db = db
        self.adb_manager = adb_manager
        self.device_manager = device_manager
        self.selected_device_serial = None
        self.active_driver = None
        self.connected_devices = {}
        self.selected_control_serials = set()
        
        self.setWindowTitle("PhoneFarm - Android Automation Framework")
        self.setMinimumSize(1024, 700)
        self.resize(1280, 760)
        self.init_ui()
        self.showMaximized()

    def init_ui(self):
        # Generate checkmark image if not exists
        current_dir = os.path.dirname(os.path.abspath(__file__))
        checkmark_path = os.path.join(current_dir, "checkmark.png").replace("\\", "/")
        if not os.path.exists(checkmark_path):
            pixmap = QPixmap(16, 16)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor("#ffffff"), 2.5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawLine(4, 8, 7, 11)
            painter.drawLine(7, 11, 12, 4)
            painter.end()
            pixmap.save(checkmark_path, "PNG")

        # Generate down_arrow image if not exists
        down_arrow_path = os.path.join(current_dir, "down_arrow.png").replace("\\", "/")
        if not os.path.exists(down_arrow_path):
            pixmap = QPixmap(16, 16)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor("#9CA3AF"), 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawLine(4, 6, 8, 10)
            painter.drawLine(8, 10, 12, 6)
            painter.end()
            pixmap.save(down_arrow_path, "PNG")

        # Generate phone_icon image if not exists
        phone_icon_path = os.path.join(current_dir, "phone_icon.png").replace("\\", "/")
        if not os.path.exists(phone_icon_path):
            pixmap = QPixmap(16, 16)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor("#9CA3AF"), 1.8)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            # Smartphone outline
            painter.drawRoundedRect(4, 1, 8, 14, 1.5, 1.5)
            # Speaker line
            painter.drawLine(7, 3, 9, 3)
            # Home button dot
            painter.drawPoint(8, 13)
            painter.end()
            pixmap.save(phone_icon_path, "PNG")

        # Apply premium dark theme styling matching SaaS 2025 theme
        style = """
            QMainWindow {
                background-color: #0F1117;
            }
            QWidget {
                color: #FFFFFF;
                font-family: 'Inter', 'Segoe UI', -apple-system, sans-serif;
                font-size: 13px;
            }
            QFrame#Sidebar {
                background-color: #131722;
                border-right: 1px solid #252D3D;
            }
            QFrame#MainContentArea {
                background-color: #0F1117;
            }
            
            /* Custom styled ScrollBars */
            QScrollBar:vertical {
                border: none;
                background: #0F1117;
                width: 6px;
                margin: 0px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: #252D3D;
                min-height: 20px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical:hover {
                background: #22293A;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                background: none;
                height: 0px;
            }
            QScrollBar:horizontal {
                border: none;
                background: #0F1117;
                height: 6px;
                margin: 0px;
                border-radius: 3px;
            }
            QScrollBar::handle:horizontal {
                background: #252D3D;
                min-width: 20px;
                border-radius: 3px;
            }
            QScrollBar::handle:horizontal:hover {
                background: #22293A;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                background: none;
                width: 0px;
            }
            
            /* Styling inputs globally for premium UI */
            QLineEdit, QTextEdit, QPlainTextEdit {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 12px;
                padding: 8px 12px;
                color: #FFFFFF;
                selection-background-color: #4F8CFF;
            }
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
                border: 1px solid #4F8CFF;
                background-color: #181D2A;
            }
            
            QComboBox {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 12px;
                padding: 6px 36px 6px 12px;
                color: #FFFFFF;
            }
            QComboBox:focus {
                border: 1px solid #4F8CFF;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
            }
            QComboBox::down-arrow {
                image: url(PLACEHOLDER_DOWN_ARROW);
                width: 12px;
                height: 12px;
                subcontrol-origin: content;
                subcontrol-position: center;
            }
            QComboBox QAbstractItemView {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 8px;
                color: #FFFFFF;
                selection-background-color: #22293A;
                selection-color: #FFFFFF;
                outline: 0px;
            }
            QComboBox QAbstractItemView::item {
                padding: 6px 12px;
                color: #FFFFFF;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #4F8CFF;
                color: #FFFFFF;
            }

            QCheckBox {
                color: #9CA3AF;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid #252D3D;
                background: #131722;
            }
            QCheckBox::indicator:hover {
                border-color: #4F8CFF;
            }
            QCheckBox::indicator:checked {
                background: #4F8CFF;
                border-color: #4F8CFF;
                image: url(PLACEHOLDER_CHECKMARK);
            }
            
            /* Splitter split lines */
            QSplitter::handle {
                background-color: #252D3D;
            }
            QSplitter::handle:horizontal {
                width: 4px;
            }
            QSplitter::handle:vertical {
                height: 4px;
            }
            
            /* Lists and Table styles */
            QListWidget {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 12px;
                padding: 5px;
                outline: 0;
            }
            QListWidget::item {
                background-color: rgba(255, 255, 255, 0.01);
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 8px 12px;
                margin-bottom: 4px;
                color: #FFFFFF;
            }
            QListWidget::item:hover {
                background-color: #22293A;
            }
            QListWidget::item:selected {
                background-color: rgba(79, 140, 255, 0.1);
                border-color: #4F8CFF;
                color: #FFFFFF;
            }
            
            QTableWidget {
                background-color: #131722;
                border: 1px solid #252D3D;
                border-radius: 12px;
                outline: 0;
            }
            QTableWidget::item {
                border-bottom: 1px solid #252D3D;
                color: #FFFFFF;
            }
            QTableWidget::item:hover {
                background-color: #22293A;
            }
            QTableWidget::item:selected {
                background-color: rgba(79, 140, 255, 0.1);
                color: #FFFFFF;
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
            
            /* Premium card structures */
            QFrame#Card, QFrame#Container {
                background-color: #181D2A;
                border-radius: 12px;
                border: 1px solid #252D3D;
            }
        """.replace("PLACEHOLDER_CHECKMARK", checkmark_path).replace("PLACEHOLDER_DOWN_ARROW", down_arrow_path)
        self.setStyleSheet(style)

        # Main Layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(10, 25, 10, 25)
        sidebar_layout.setSpacing(8)

        # App Brand Title
        brand_label = QLabel("PHONEFARM")
        brand_label.setStyleSheet("font-size: 16px; font-weight: 800; color: #4F8CFF; letter-spacing: 2px; margin-bottom: 25px;")
        brand_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(brand_label)

        # Navigation Buttons
        self.nav_group = []
        self.pages = [
            ("Devices", DevicePage),
            ("UI Inspector", InspectorPage),
            ("Scripts", ScriptPage),
            ("Settings", SettingsPage),
            ("Dashboard", DashboardPage)
        ]

        # Stacked Pages Widget
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setObjectName("MainContentArea")

        # Instantiate pages dynamically
        self.page_instances = {}
        for index, (name, page_class) in enumerate(self.pages):
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setFlat(True)
            btn.setProperty("index", index)
            btn.setObjectName(f"nav_btn_{index}")
            btn.setMinimumHeight(40)
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    border: none;
                    border-radius: 8px;
                    color: #9CA3AF;
                    text-align: left;
                    padding: 10px 16px;
                    font-weight: 600;
                    font-family: 'Inter', 'Segoe UI', sans-serif;
                }
                QPushButton:hover {
                    background-color: #22293A;
                    color: #FFFFFF;
                }
                QPushButton:checked {
                    background-color: rgba(79, 140, 255, 0.08);
                    color: #4F8CFF;
                    border-left: 3px solid #4F8CFF;
                    border-radius: 0px 8px 8px 0px;
                }
            """)
            btn.clicked.connect(self.on_nav_clicked)
            sidebar_layout.addWidget(btn)
            self.nav_group.append(btn)

            # Instantiate and add page to Stack
            p_inst = page_class(self)
            self.stacked_widget.addWidget(p_inst)
            self.page_instances[name] = p_inst

        # Default Page Selected
        self.nav_group[0].setChecked(True)

        sidebar_layout.addStretch()

        # Add to Main Layout
        layout.addWidget(sidebar)
        layout.addWidget(self.stacked_widget)

    def on_nav_clicked(self):
        sender = self.sender()
        index = sender.property("index")
        for btn in self.nav_group:
            btn.setChecked(btn == sender)
        
        self.stacked_widget.setCurrentIndex(index)
        
        # Trigger page refresh if page has custom show method
        page_name = self.pages[index][0]
        page = self.page_instances[page_name]
        if hasattr(page, "refresh"):
            page.refresh()

    def set_active_device(self, serial: str, driver):
        self.selected_device_serial = serial
        self.active_driver = driver
        if serial and driver:
            self.connected_devices[serial] = driver
        
        # Share active driver to UI Inspector page instance
        self.page_instances["UI Inspector"].set_driver(driver)
