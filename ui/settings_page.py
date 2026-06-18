import os
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QFormLayout, QFrame, QScrollArea, QComboBox, QCheckBox)
from PyQt6.QtCore import Qt, QSettings, QThread, pyqtSignal
from core.logger import LogManager

class ConnectionTestWorker(QThread):
    result_signal = pyqtSignal(bool, list, str)

    def __init__(self, api_key, base_url):
        super().__init__()
        self.api_key = api_key
        self.base_url = base_url

    def run(self):
        import requests
        try:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            url = f"{self.base_url.rstrip('/')}/models"
            res = requests.get(url, headers=headers, timeout=5.0)
            if res.status_code == 200:
                data = res.json()
                models = []
                if isinstance(data, dict) and "data" in data:
                    for m in data["data"]:
                        if isinstance(m, dict) and "id" in m:
                            models.append(m["id"])
                self.result_signal.emit(True, models, "")
            else:
                msg = f"Failed. HTTP Status: {res.status_code}"
                self.result_signal.emit(False, [], msg)
        except Exception as e:
            msg = f"Error: {str(e)}"
            self.result_signal.emit(False, [], msg)

class SettingsPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.settings = QSettings("PhoneFarm", "PhoneFarm")
        self.init_ui()

    def init_ui(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        down_arrow_path = os.path.join(current_dir, "down_arrow.png").replace("\\", "/")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header Title
        title_label = QLabel("Settings")
        title_label.setStyleSheet("font-size: 24px; font-weight: 700; color: #FFFFFF; border: none; background: transparent;")
        layout.addWidget(title_label)

        # Scroll Area for discord-like cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        scroll_lay = QVBoxLayout(scroll_content)
        scroll_lay.setContentsMargins(0, 0, 0, 0)
        scroll_lay.setSpacing(16)

        # Helper to create styled card
        def create_card(title_text):
            card = QFrame()
            card.setStyleSheet("""
                QFrame {
                    background-color: #181D2A;
                    border: 1px solid #252D3D;
                    border-radius: 12px;
                }
            """)
            card_lay = QVBoxLayout(card)
            card_lay.setContentsMargins(16, 16, 16, 16)
            card_lay.setSpacing(12)
            
            card_title = QLabel(title_text)
            card_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #4F8CFF; border: none; background: transparent;")
            card_lay.addWidget(card_title)
            
            return card, card_lay

        # Group 1: ADB Config
        adb_card, adb_lay = create_card("ADB Configuration")
        adb_form = QFormLayout()
        adb_form.setSpacing(10)
        self.adb_path_input = QLineEdit(self.settings.value("adb_path", "adb"))
        self.adb_path_input.setStyleSheet("background-color: #0F1117; border: 1px solid #252D3D; border-radius: 6px; padding: 8px; color: #FFFFFF; font-size: 12px;")
        self.adb_path_input.setMaximumWidth(480)
        self.adb_path_input.textChanged.connect(lambda text: self.settings.setValue("adb_path", text))
        
        lbl_adb = QLabel("ADB Path:")
        lbl_adb.setStyleSheet("color: #9CA3AF; font-weight: 600; font-size: 12px;")
        adb_form.addRow(lbl_adb, self.adb_path_input)
        adb_lay.addLayout(adb_form)
        scroll_lay.addWidget(adb_card)

        # Group 2: Automation Config
        auto_card, auto_lay = create_card("Automation Settings")
        auto_form = QFormLayout()
        auto_form.setSpacing(10)
        self.delay_spin = QLineEdit(str(self.settings.value("default_delay", 1000)))
        self.delay_spin.setStyleSheet("background-color: #0F1117; border: 1px solid #252D3D; border-radius: 6px; padding: 8px; color: #FFFFFF; font-size: 12px;")
        self.delay_spin.setMaximumWidth(480)
        self.delay_spin.textChanged.connect(lambda text: self.settings.setValue("default_delay", text))
        
        lbl_delay = QLabel("Default Delay (ms):")
        lbl_delay.setStyleSheet("color: #9CA3AF; font-weight: 600; font-size: 12px;")
        auto_form.addRow(lbl_delay, self.delay_spin)
        auto_lay.addLayout(auto_form)
        scroll_lay.addWidget(auto_card)

        # Group 3: UI Config
        ui_card, ui_lay = create_card("UI & Personalization")
        ui_form = QFormLayout()
        ui_form.setSpacing(10)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["SaaS Dark 2025 (Default)", "AMOLED Black"])
        self.theme_combo.setMaximumWidth(480)
        self.theme_combo.setStyleSheet("""
            QComboBox {
                background-color: #0F1117;
                border: 1px solid #252D3D;
                border-radius: 6px;
                padding: 6px 36px 6px 12px;
                color: #FFFFFF;
                font-size: 12px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
            }
            QComboBox::down-arrow {
                image: url(%s);
                width: 12px;
                height: 12px;
            }
        """ % down_arrow_path)
        
        lbl_theme = QLabel("Theme Selection:")
        lbl_theme.setStyleSheet("color: #9CA3AF; font-weight: 600; font-size: 12px;")
        ui_form.addRow(lbl_theme, self.theme_combo)
        ui_lay.addLayout(ui_form)
        scroll_lay.addWidget(ui_card)

        # Group 4: Logging & Debug
        log_card, log_lay = create_card("Logging Settings")
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["INFO", "DEBUG", "WARNING", "ERROR"])
        self.log_level_combo.setMaximumWidth(480)
        self.log_level_combo.setStyleSheet("""
            QComboBox {
                background-color: #0F1117;
                border: 1px solid #252D3D;
                border-radius: 6px;
                padding: 6px 36px 6px 12px;
                color: #FFFFFF;
                font-size: 12px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
            }
            QComboBox::down-arrow {
                image: url(%s);
                width: 12px;
                height: 12px;
            }
        """ % down_arrow_path)
        
        lbl_level = QLabel("Log Output Level:")
        lbl_level.setStyleSheet("color: #9CA3AF; font-weight: 600; font-size: 12px;")
        log_form = QFormLayout()
        log_form.addRow(lbl_level, self.log_level_combo)
        log_lay.addLayout(log_form)
        scroll_lay.addWidget(log_card)

        # Group 5: 9Router AI Config
        ai_card, ai_lay = create_card("9Router AI Configuration")
        ai_form = QFormLayout()
        ai_form.setSpacing(10)
        
        self.ai_key_input = QLineEdit(self.settings.value("9router_api_key", ""))
        self.ai_key_input.setStyleSheet("background-color: #0F1117; border: 1px solid #252D3D; border-radius: 6px; padding: 8px; color: #FFFFFF; font-size: 12px;")
        self.ai_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.ai_key_input.setMaximumWidth(480)
        self.ai_key_input.textChanged.connect(lambda text: self.settings.setValue("9router_api_key", text))
        
        self.ai_base_input = QLineEdit(self.settings.value("9router_api_base", "http://localhost:20128/v1"))
        self.ai_base_input.setStyleSheet("background-color: #0F1117; border: 1px solid #252D3D; border-radius: 6px; padding: 8px; color: #FFFFFF; font-size: 12px;")
        self.ai_base_input.setMaximumWidth(480)
        self.ai_base_input.textChanged.connect(lambda text: self.settings.setValue("9router_api_base", text))
        
        self.ai_model_combo = QComboBox()
        self.ai_model_combo.setMaximumWidth(480)
        self.ai_model_combo.setStyleSheet("""
            QComboBox {
                background-color: #0F1117;
                border: 1px solid #252D3D;
                border-radius: 6px;
                padding: 6px 36px 6px 12px;
                color: #FFFFFF;
                font-size: 12px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
            }
            QComboBox::down-arrow {
                image: url(%s);
                width: 12px;
                height: 12px;
            }
        """ % down_arrow_path)
        
        saved_model = self.settings.value("9router_model", "")
        if saved_model:
            self.ai_model_combo.addItem(saved_model)
            self.ai_model_combo.setCurrentText(saved_model)
        else:
            self.ai_model_combo.addItems(["gpt-4o-mini", "gpt-3.5-turbo", "claude-3-haiku"])
            
        self.ai_model_combo.currentTextChanged.connect(lambda text: self.settings.setValue("9router_model", text))
        
        self.test_ai_btn = QPushButton("Check Connection & Load Combos ⚡")
        self.test_ai_btn.setStyleSheet("""
            QPushButton {
                background-color: #4F8CFF;
                color: white;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover {
                background-color: #3b76e0;
            }
        """)
        self.test_ai_btn.clicked.connect(self.test_ai_connection)
        
        self.ai_status_lbl = QLabel("")
        self.ai_status_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px;")
        
        ai_form.addRow(QLabel("API Key:"), self.ai_key_input)
        ai_form.addRow(QLabel("Base URL:"), self.ai_base_input)
        ai_form.addRow(QLabel("Model / Combo:"), self.ai_model_combo)
        ai_form.addRow("", self.test_ai_btn)
        ai_form.addRow("", self.ai_status_lbl)
        ai_lay.addLayout(ai_form)
        scroll_lay.addWidget(ai_card)

        scroll_lay.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

    def test_ai_connection(self):
        self.ai_status_lbl.setText("Testing connection...")
        self.ai_status_lbl.setStyleSheet("color: #F59E0B;")
        self.test_ai_btn.setEnabled(False)
        
        api_key = self.ai_key_input.text().strip()
        base_url = self.ai_base_input.text().strip()
        
        self.test_worker = ConnectionTestWorker(api_key, base_url)
        self.test_worker.result_signal.connect(self.handle_test_result)
        self.test_worker.finished.connect(lambda: self.test_ai_btn.setEnabled(True))
        self.test_worker.start()

    def handle_test_result(self, success, models, error_msg):
        if success:
            self.ai_model_combo.clear()
            if models:
                self.ai_model_combo.addItems(models)
                saved = self.settings.value("9router_model", "")
                if saved in models:
                    self.ai_model_combo.setCurrentText(saved)
                self.ai_status_lbl.setText(f"Connected! Loaded {len(models)} models/combos successfully.")
            else:
                self.ai_model_combo.addItems(["gpt-4o-mini", "gpt-3.5-turbo", "claude-3-haiku"])
                self.ai_status_lbl.setText("Connected successfully (no dynamic models returned).")
            self.ai_status_lbl.setStyleSheet("color: #10B981;")
        else:
            self.ai_status_lbl.setText(error_msg)
            self.ai_status_lbl.setStyleSheet("color: #EF4444;")
