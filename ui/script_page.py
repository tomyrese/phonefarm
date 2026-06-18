import os
import time
import asyncio
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit, QLineEdit, QApplication,
                             QComboBox, QSpinBox, QCheckBox, QFormLayout, QFrame, QStackedWidget, QFileDialog, QListWidget)
from PyQt6.QtCore import Qt, QSettings
from loguru import logger

def to_unicode_bold(text: str) -> str:
    out = []
    for c in text:
        if 'A' <= c <= 'Z':
            out.append(chr(ord(c) - ord('A') + 0x1D400))
        elif 'a' <= c <= 'z':
            out.append(chr(ord(c) - ord('a') + 0x1D41A))
        elif '0' <= c <= '9':
            out.append(chr(ord(c) - ord('0') + 0x1D7CE))
        else:
            out.append(c)
    return "".join(out)

def to_unicode_italic(text: str) -> str:
    out = []
    for c in text:
        if 'A' <= c <= 'Z':
            out.append(chr(ord(c) - ord('A') + 0x1D434))
        elif 'a' <= c <= 'z':
            out.append(chr(ord(c) - ord('a') + 0x1D44E))
        else:
            out.append(c)
    return "".join(out)

def to_unicode_underline(text: str) -> str:
    return "".join(c + "\u0332" for c in text)

def to_unicode_bubble(text: str) -> str:
    out = []
    for c in text:
        if 'A' <= c <= 'Z':
            out.append(chr(ord(c) - ord('A') + 0x24B6))
        elif 'a' <= c <= 'z':
            out.append(chr(ord(c) - ord('a') + 0x24D0))
        elif '1' <= c <= '9':
            out.append(chr(ord(c) - ord('1') + 0x2460))
        elif c == '0':
            out.append('⓪')
        else:
            out.append(c)
    return "".join(out)

def to_unicode_double_struck(text: str) -> str:
    out = []
    for c in text:
        if 'A' <= c <= 'Z':
            out.append(chr(ord(c) - ord('A') + 0x1D538))
        elif 'a' <= c <= 'z':
            out.append(chr(ord(c) - ord('a') + 0x1D552))
        elif '0' <= c <= '9':
            out.append(chr(ord(c) - ord('0') + 0x1D7D8))
        else:
            out.append(c)
    return "".join(out)

def to_unicode_script(text: str) -> str:
    out = []
    for c in text:
        if 'A' <= c <= 'Z':
            # Skip characters that lack support or look weird
            out.append(chr(ord(c) - ord('A') + 0x1D49C))
        elif 'a' <= c <= 'z':
            out.append(chr(ord(c) - ord('a') + 0x1D4B6))
        else:
            out.append(c)
    return "".join(out)

class ScriptPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()

    def init_ui(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        down_arrow_path = os.path.join(current_dir, "down_arrow.png").replace("\\", "/")

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # 1. Left Configuration Pane (Scrollable)
        left_frame = QFrame()
        left_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(30, 41, 59, 0.4);
                border-radius: 8px;
                border: 1px solid rgba(255,255,255,0.05);
            }
        """)
        left_layout = QVBoxLayout(left_frame)
        left_layout.setContentsMargins(20, 20, 20, 20)
        left_layout.setSpacing(16)

        # Header Title
        title_label = QLabel("Mẫu Kịch Bản & Cấu Hình")
        title_label.setStyleSheet("font-size: 16px; font-weight: 700; color: #3b82f6; border: none;")
        left_layout.addWidget(title_label)

        # Template Selection Combo
        left_layout.addWidget(QLabel("Chọn mẫu kịch bản:"))
        self.tpl_combo = QComboBox()
        self.tpl_combo.addItems([
            "1. Facebook Auto (Full)",
            "2. Facebook Tương tác bài viết (Newsfeed)",
            "3. Facebook Tham gia nhóm (Group Joiner)",
            "4. Facebook Gửi tin nhắn (Messenger)",
            "5. Facebook Đăng bài tự động (Auto Poster)"
        ])
        self.tpl_combo.setStyleSheet("""
            QComboBox {
                background-color: #0f172a;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 6px;
                padding: 6px 36px 6px 12px;
                color: #f1f5f9;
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
        self.tpl_combo.currentIndexChanged.connect(self.on_template_changed)
        left_layout.addWidget(self.tpl_combo)

        # Config Stack Widget (different forms for different templates)
        self.config_stack = QStackedWidget()
        self.config_stack.setStyleSheet("border: none; background: transparent;")
        
        # Form 1: Facebook Auto (Full)
        self.form1_widget = QWidget()
        form1_layout = QFormLayout(self.form1_widget)
        form1_layout.setSpacing(12)
        
        # URL input with browse button
        f1_url_widget = QWidget()
        f1_url_layout = QHBoxLayout(f1_url_widget)
        f1_url_layout.setContentsMargins(0, 0, 0, 0)
        f1_url_layout.setSpacing(4)
        self.f1_url = QLineEdit()
        self.f1_url.setPlaceholderText("Link trang/nhóm hoặc file .txt...")
        self.f1_url_btn = QPushButton("Chọn File 📁")
        self.f1_url_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
                padding: 5px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.f1_url_btn.clicked.connect(self.browse_f1_url_file)
        f1_url_layout.addWidget(self.f1_url)
        f1_url_layout.addWidget(self.f1_url_btn)
        
        self.f1_cb_like = QCheckBox("Like / Theo dõi trang")
        self.f1_cb_like.setChecked(True)
        self.f1_cb_likepost = QCheckBox("Like bài viết đầu tiên")
        self.f1_cb_likepost.setChecked(True)
        self.f1_cb_comment = QCheckBox("Bình luận bài viết đầu tiên")
        self.f1_cb_comment.setChecked(True)
        self.f1_cb_ai_comment = QCheckBox("Bình luận bằng AI (9Router)")
        self.f1_cb_ai_comment.setChecked(False)
        self.f1_comment_text = QLineEdit()
        self.f1_comment_text.setPlaceholderText("Nội dung bình luận...")
        self.f1_cb_ai_comment.toggled.connect(lambda checked: self.f1_comment_text.setEnabled(not checked))
        
        form1_layout.addRow(QLabel("Đường dẫn (URL):"), f1_url_widget)
        form1_layout.addRow("", self.f1_cb_like)
        form1_layout.addRow("", self.f1_cb_likepost)
        form1_layout.addRow("", self.f1_cb_comment)
        form1_layout.addRow("", self.f1_cb_ai_comment)
        form1_layout.addRow(QLabel("Nội dung bình luận:"), self.f1_comment_text)
        self.config_stack.addWidget(self.form1_widget)

        # Form 2: Facebook Tương tác bài viết
        self.form2_widget = QWidget()
        form2_layout = QFormLayout(self.form2_widget)
        form2_layout.setSpacing(12)
        
        # URL input with browse button for Form 2
        f2_url_widget = QWidget()
        f2_url_layout = QHBoxLayout(f2_url_widget)
        f2_url_layout.setContentsMargins(0, 0, 0, 0)
        f2_url_layout.setSpacing(4)
        self.f2_url = QLineEdit()
        self.f2_url.setPlaceholderText("Link trang/nhóm hoặc file .txt (Để trống nếu chạy trực tiếp)...")
        self.f2_url_btn = QPushButton("Chọn File 📁")
        self.f2_url_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
                padding: 5px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.f2_url_btn.clicked.connect(self.browse_f2_url_file)
        f2_url_layout.addWidget(self.f2_url)
        f2_url_layout.addWidget(self.f2_url_btn)
        
        self.f2_cb_like = QCheckBox("Like bài viết")
        self.f2_cb_like.setChecked(True)
        self.f2_cb_comment = QCheckBox("Bình luận bài viết")
        self.f2_cb_comment.setChecked(True)
        self.f2_cb_ai_comment = QCheckBox("Bình luận bằng AI (9Router)")
        self.f2_cb_ai_comment.setChecked(False)
        self.f2_comment_text = QLineEdit()
        self.f2_comment_text.setPlaceholderText("Nội dung bình luận...")
        self.f2_cb_ai_comment.toggled.connect(lambda checked: self.f2_comment_text.setEnabled(not checked))
        
        form2_layout.addRow(QLabel("Đường dẫn (URL):"), f2_url_widget)
        form2_layout.addRow("", self.f2_cb_like)
        form2_layout.addRow("", self.f2_cb_comment)
        form2_layout.addRow("", self.f2_cb_ai_comment)
        form2_layout.addRow(QLabel("Nội dung bình luận:"), self.f2_comment_text)
        self.config_stack.addWidget(self.form2_widget)

        # Form 3: Facebook Tham gia nhóm
        self.form3_widget = QWidget()
        form3_layout = QVBoxLayout(self.form3_widget)
        form3_layout.setContentsMargins(0, 0, 0, 0)
        form3_layout.setSpacing(12)
        
        f3_header_layout = QHBoxLayout()
        f3_header_layout.addWidget(QLabel("Danh sách link nhóm (Mỗi dòng 1 link):"))
        self.f3_file_btn = QPushButton("Chọn File .txt 📁")
        self.f3_file_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.f3_file_btn.clicked.connect(self.browse_f3_url_file)
        f3_header_layout.addWidget(self.f3_file_btn)
        form3_layout.addLayout(f3_header_layout)
        
        self.f3_urls = QTextEdit()
        self.f3_urls.setPlaceholderText("Nhập danh sách link nhóm, mỗi dòng 1 link hoặc dẫn đường dẫn file .txt...")
        self.f3_urls.setStyleSheet("background-color: #0f172a; border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; color: white;")
        form3_layout.addWidget(self.f3_urls)
        self.config_stack.addWidget(self.form3_widget)

        # Form 4: Facebook Gửi tin nhắn
        self.form4_widget = QWidget()
        form4_layout = QFormLayout(self.form4_widget)
        form4_layout.setSpacing(12)
        self.f4_recipient = QLineEdit()
        self.f4_recipient.setPlaceholderText("Link Messenger (Ví dụ: https://m.me/username)")
        
        # Message input with browse button
        f4_msg_widget = QWidget()
        f4_msg_layout = QHBoxLayout(f4_msg_widget)
        f4_msg_layout.setContentsMargins(0, 0, 0, 0)
        f4_msg_layout.setSpacing(4)
        
        self.f4_message = QLineEdit()
        self.f4_message.setPlaceholderText("Nội dung tin nhắn hoặc file .txt...")
        
        self.f4_msg_btn = QPushButton("Chọn File 📁")
        self.f4_msg_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
                padding: 5px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.f4_msg_btn.clicked.connect(self.browse_f4_msg_file)
        f4_msg_layout.addWidget(self.f4_message)
        f4_msg_layout.addWidget(self.f4_msg_btn)
        
        self.f4_delay = QSpinBox()
        self.f4_delay.setRange(1, 60)
        self.f4_delay.setValue(2)
        self.f4_delay.setStyleSheet("""
            QSpinBox {
                background-color: #0f172a;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 6px;
                padding: 4px;
                color: white;
            }
        """)
        
        form4_layout.addRow(QLabel("Link người nhận:"), self.f4_recipient)
        form4_layout.addRow(QLabel("Nội dung/File tin nhắn:"), f4_msg_widget)
        form4_layout.addRow(QLabel("Độ trễ giữa các tin (s):"), self.f4_delay)
        self.config_stack.addWidget(self.form4_widget)

        # Form 5: Facebook Đăng bài tự động
        self.form5_widget = QWidget()
        form5_layout = QFormLayout(self.form5_widget)
        form5_layout.setSpacing(12)
        
        # Group list URL input
        f5_url_widget = QWidget()
        f5_url_layout = QHBoxLayout(f5_url_widget)
        f5_url_layout.setContentsMargins(0, 0, 0, 0)
        f5_url_layout.setSpacing(4)
        self.f5_url = QTextEdit()
        self.f5_url.setPlaceholderText("Link group hoặc file .txt chứa danh sách link (mỗi dòng 1 link)...")
        self.f5_url.setMaximumHeight(80)
        self.f5_url.setStyleSheet("""
            QTextEdit {
                background-color: #0f172a;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
                color: #e2e8f0;
                font-size: 12px;
            }
        """)
        self.f5_url_btn = QPushButton("Chọn File 📁")
        self.f5_url_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
                padding: 5px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.f5_url_btn.clicked.connect(self.browse_f5_url_file)
        f5_url_layout.addWidget(self.f5_url)
        f5_url_layout.addWidget(self.f5_url_btn)
        
        # Post description/content
        self.f5_content = QTextEdit()
        self.f5_content.setPlaceholderText("Nhập mô tả/nội dung bài đăng vào đây...")
        self.f5_content.setStyleSheet("""
            QTextEdit {
                background-color: #0f172a;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
                color: #e2e8f0;
                font-size: 12px;
                min-height: 120px;
            }
        """)
        
        # Formatting Toolbar
        f5_format_widget = QWidget()
        f5_format_layout = QHBoxLayout(f5_format_widget)
        f5_format_layout.setContentsMargins(0, 0, 0, 0)
        f5_format_layout.setSpacing(4)
        
        self.f5_btn_bold = QPushButton("Bold 𝐁")
        self.f5_btn_italic = QPushButton("Italic 𝑰")
        self.f5_btn_underline = QPushButton("Underline U̲")
        self.f5_combo_fonts = QComboBox()
        self.f5_combo_fonts.addItems(["Mặc định", "Bold 𝐁", "Italic 𝑰", "Underline U̲", "Bubble ⓐⓑⓒ", "Double-Struck 𝔸𝔹ℂ", "Script 𝓐𝓑𝓒"])
        
        self.f5_btn_emoji = QComboBox()
        self.f5_btn_emoji.addItems(["Thêm Emoji 😃", "🔥", "✅", "❌", "🌟", "🚀", "💡", "🎯", "❤️", "👍", "👏", "🎉", "📢"])
        self.f5_btn_emoji.currentIndexChanged.connect(self.insert_selected_emoji)
        
        style_format_btn = """
            QPushButton {
                background-color: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px; padding: 4px 6px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #334155; }
        """
        self.f5_btn_bold.setStyleSheet(style_format_btn)
        self.f5_btn_italic.setStyleSheet(style_format_btn)
        self.f5_btn_underline.setStyleSheet(style_format_btn)
        self.f5_combo_fonts.setStyleSheet("""
            QComboBox {
                background-color: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px; padding: 3px 24px 3px 6px; font-size: 11px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 18px;
                border: none;
            }
            QComboBox::down-arrow {
                image: url(%s);
                width: 10px;
                height: 10px;
            }
        """ % down_arrow_path)
        self.f5_btn_emoji.setStyleSheet("""
            QComboBox {
                background-color: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px; padding: 3px 24px 3px 6px; font-size: 11px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 18px;
                border: none;
            }
            QComboBox::down-arrow {
                image: url(%s);
                width: 10px;
                height: 10px;
            }
        """ % down_arrow_path)
        
        self.f5_btn_bold.clicked.connect(lambda: self.apply_text_format("bold"))
        self.f5_btn_italic.clicked.connect(lambda: self.apply_text_format("italic"))
        self.f5_btn_underline.clicked.connect(lambda: self.apply_text_format("underline"))
        self.f5_combo_fonts.currentIndexChanged.connect(self.on_font_style_selected)
        
        f5_format_layout.addWidget(self.f5_btn_bold)
        f5_format_layout.addWidget(self.f5_btn_italic)
        f5_format_layout.addWidget(self.f5_btn_underline)
        f5_format_layout.addWidget(self.f5_combo_fonts)
        f5_format_layout.addWidget(self.f5_btn_emoji)
        
        # Image list box
        self.f5_image_list = QListWidget()
        self.f5_image_list.setStyleSheet("""
            QListWidget {
                background-color: #0f172a;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
                color: #e2e8f0;
                font-size: 11px;
                max-height: 100px;
            }
        """)
        
        # Image control buttons
        f5_img_ctrl_widget = QWidget()
        f5_img_ctrl_layout = QHBoxLayout(f5_img_ctrl_widget)
        f5_img_ctrl_layout.setContentsMargins(0, 0, 0, 0)
        f5_img_ctrl_layout.setSpacing(4)
        
        self.f5_btn_add_img = QPushButton("Thêm Ảnh 📸")
        self.f5_btn_del_img = QPushButton("Xóa Ảnh ❌")
        self.f5_btn_up_img = QPushButton("Lên ⬆")
        self.f5_btn_down_img = QPushButton("Xuống ⬇")
        
        style_img_btn = """
            QPushButton {
                background-color: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px; padding: 4px 6px; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; }
        """
        self.f5_btn_add_img.setStyleSheet(style_img_btn)
        self.f5_btn_del_img.setStyleSheet(style_img_btn)
        self.f5_btn_up_img.setStyleSheet(style_img_btn)
        self.f5_btn_down_img.setStyleSheet(style_img_btn)
        
        self.f5_btn_add_img.clicked.connect(self.f5_add_image)
        self.f5_btn_del_img.clicked.connect(self.f5_delete_image)
        self.f5_btn_up_img.clicked.connect(self.f5_move_image_up)
        self.f5_btn_down_img.clicked.connect(self.f5_move_image_down)
        
        f5_img_ctrl_layout.addWidget(self.f5_btn_add_img)
        f5_img_ctrl_layout.addWidget(self.f5_btn_del_img)
        f5_img_ctrl_layout.addWidget(self.f5_btn_up_img)
        f5_img_ctrl_layout.addWidget(self.f5_btn_down_img)
        
        form5_layout.addRow(QLabel("Đăng vào (URL):"), f5_url_widget)
        form5_layout.addRow(QLabel("Định dạng chữ:"), f5_format_widget)
        form5_layout.addRow(QLabel("Nội dung mô tả:"), self.f5_content)
        form5_layout.addRow(QLabel("Hình ảnh đăng kèm:"), self.f5_image_list)
        form5_layout.addRow("", f5_img_ctrl_widget)
        self.config_stack.addWidget(self.form5_widget)

        left_layout.addWidget(self.config_stack)

        # Action Buttons for generation
        btn_layout = QHBoxLayout()
        self.btn_load_canvas = QPushButton("🚀 Nạp vào Canvas")
        self.btn_load_canvas.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #059669);
                color: white; border-radius: 6px; padding: 10px; font-weight: bold;
            }
            QPushButton:hover { opacity: 0.9; }
        """)
        self.btn_load_canvas.clicked.connect(self.load_to_workflow_canvas)
        btn_layout.addWidget(self.btn_load_canvas)

        self.btn_gen_python = QPushButton("📋 Tạo Code Python")
        self.btn_gen_python.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #3b82f6);
                color: white; border-radius: 6px; padding: 10px; font-weight: bold;
            }
            QPushButton:hover { opacity: 0.9; }
        """)
        self.btn_gen_python.clicked.connect(self.generate_python_code)
        btn_layout.addWidget(self.btn_gen_python)

        left_layout.addLayout(btn_layout)
        left_layout.addStretch()

        main_layout.addWidget(left_frame, 30)

        # 2. Right Code Preview Pane
        right_frame = QFrame()
        right_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(30, 41, 59, 0.4);
                border-radius: 8px;
                border: 1px solid rgba(255,255,255,0.05);
            }
        """)
        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(16)

        right_header = QHBoxLayout()
        preview_title = QLabel("Python Code Preview (uiautomator2)")
        preview_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #10b981; border: none;")
        right_header.addWidget(preview_title)
        right_header.addStretch()
        
        self.btn_copy = QPushButton("Sao chép Code")
        self.btn_copy.setStyleSheet("""
            QPushButton {
                background-color: #1e293b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px; padding: 4px 10px; font-weight: 600; font-size: 11px;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_copy.clicked.connect(self.copy_code)
        right_header.addWidget(self.btn_copy)
        right_layout.addLayout(right_header)

        self.code_edit = QTextEdit()
        self.code_edit.setPlaceholderText("Mã nguồn Python tự động hóa thiết bị sẽ hiển thị tại đây...")
        self.code_edit.setStyleSheet("""
            QTextEdit {
                background-color: #0f172a;
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 8px;
                color: #38bdf8;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                padding: 10px;
            }
        """)
        right_layout.addWidget(self.code_edit)

        main_layout.addWidget(right_frame, 70)

        # Initial stack page
        self.on_template_changed(0)

    def on_template_changed(self, index):
        self.config_stack.setCurrentIndex(index)

    def get_steps_for_template(self):
        index = self.tpl_combo.currentIndex()
        steps = []
        
        if index == 0: # FB Auto (Full)
            url_or_path = self.f1_url.text().strip()
            like_page = self.f1_cb_like.isChecked()
            like_post = self.f1_cb_likepost.isChecked()
            comment = self.f1_cb_comment.isChecked()
            ai_comment = self.f1_cb_ai_comment.isChecked()
            comment_text = self.f1_comment_text.text().strip()
            
            # Resolve URLs (bulk support)
            urls = []
            if url_or_path.endswith(".txt") and os.path.exists(url_or_path):
                try:
                    with open(url_or_path, "r", encoding="utf-8") as f:
                        urls = [line.strip() for line in f.read().split("\n") if line.strip()]
                    logger.info(f"Loaded {len(urls)} URLs from file: {url_or_path}")
                except Exception as e:
                    logger.error(f"Error reading URL file: {e}")
                    urls = [url_or_path]
            elif url_or_path:
                urls = [url_or_path]
                
            for url in urls:
                steps.append({"type": "open_link", "url": url})
                steps.append({"type": "delay", "seconds": 4.0})
                if like_page:
                    steps.append({"type": "click", "selector": {"text": "Like|Thích|Theo dõi|Follow|Thích trang|Tham gia nhóm|Join Group|Tham gia|Join"}, "required": False})
                    steps.append({"type": "delay", "seconds": 1.5})
                if like_post or comment:
                    steps.append({"type": "fast_scroll", "direction": "up"})
                    steps.append({"type": "delay", "seconds": 1.0})
                    steps.append({"type": "fast_scroll", "direction": "up"})
                    steps.append({"type": "delay", "seconds": 1.5})
                if like_post:
                    steps.append({"type": "click", "selector": {"text": "Like|Thích"}, "required": False})
                    steps.append({"type": "delay", "seconds": 1.5})
                if comment:
                    if ai_comment:
                        steps.append({"type": "ai_comment", "required": False})
                    elif comment_text:
                        steps.append({"type": "click", "selector": {"text": "Bình luận|Comment|Write a comment...|Viết bình luận..."}, "required": False})
                        steps.append({"type": "delay", "seconds": 2.0})
                        steps.append({"type": "input", "selector": {"text": "Viết bình luận...|Write a comment...|Bình luận dưới tên...|Bình luận..."}, "value": comment_text, "required": False})
                        steps.append({"type": "delay", "seconds": 1.0})
                        steps.append({"type": "click", "selector": {"text": "Gửi|Đăng|Send|Publish|Post"}, "required": False})
                        steps.append({"type": "delay", "seconds": 1.5})
                
        elif index == 1: # FB Tương tác bài viết
            url_or_path = self.f2_url.text().strip()
            like_post = self.f2_cb_like.isChecked()
            comment = self.f2_cb_comment.isChecked()
            ai_comment = self.f2_cb_ai_comment.isChecked()
            comment_text = self.f2_comment_text.text().strip()
            
            # Resolve URLs (bulk support)
            urls = []
            if url_or_path.endswith(".txt") and os.path.exists(url_or_path):
                try:
                    with open(url_or_path, "r", encoding="utf-8") as f:
                        urls = [line.strip() for line in f.read().split("\n") if line.strip()]
                    logger.info(f"Loaded {len(urls)} URLs from file: {url_or_path}")
                except Exception as e:
                    logger.error(f"Error reading URL file: {e}")
                    urls = [url_or_path]
            elif url_or_path:
                urls = [url_or_path]
                
            for url in urls:
                steps.append({"type": "open_link", "url": url})
                steps.append({"type": "delay", "seconds": 4.0})
                
                steps.append({"type": "delay", "seconds": 1.0})
                if like_post:
                    steps.append({"type": "click", "selector": {"text": "Like|Thích"}, "required": False})
                    steps.append({"type": "delay", "seconds": 1.5})
                if comment:
                    if ai_comment:
                        steps.append({"type": "ai_comment", "required": False})
                    elif comment_text:
                        steps.append({"type": "click", "selector": {"text": "Bình luận|Comment|Write a comment...|Viết bình luận..."}, "required": False})
                        steps.append({"type": "delay", "seconds": 2.0})
                        steps.append({"type": "input", "selector": {"text": "Viết bình luận...|Write a comment...|Bình luận dưới tên...|Bình luận..."}, "value": comment_text, "required": False})
                        steps.append({"type": "delay", "seconds": 1.0})
                        steps.append({"type": "click", "selector": {"text": "Gửi|Đăng|Send|Publish|Post"}, "required": False})
                        steps.append({"type": "delay", "seconds": 2.0})
                        steps.append({"type": "press", "key": "back"}) # close comment panel
                        steps.append({"type": "delay", "seconds": 1.5})
                
        elif index == 2: # FB Tham gia nhóm
            raw_text = self.f3_urls.toPlainText().strip()
            urls = []
            if raw_text.endswith(".txt") and os.path.exists(raw_text):
                try:
                    with open(raw_text, "r", encoding="utf-8") as f:
                        urls = [line.strip() for line in f.read().split("\n") if line.strip()]
                except Exception as e:
                    logger.error(f"Lỗi đọc file link nhóm: {e}")
            else:
                urls = [u.strip() for u in raw_text.split("\n") if u.strip()]
                
            for url in urls:
                steps.append({"type": "open_link", "url": url})
                steps.append({"type": "delay", "seconds": 2.0})
                steps.append({"type": "click", "selector": {"text": "Tham gia nhóm|Join Group|Tham gia|Join"}, "timeout": 30.0, "required": False})
                steps.append({"type": "delay", "seconds": 2.0})
                
        elif index == 3: # FB Gửi tin nhắn
            recipient = self.f4_recipient.text().strip()
            message_or_path = self.f4_message.text().strip()
            delay_sec = float(self.f4_delay.value())
            
            if recipient and message_or_path:
                steps.append({"type": "open_link", "url": recipient})
                steps.append({"type": "delay", "seconds": 4.0})
                
                messages = []
                if message_or_path.endswith(".txt") and os.path.exists(message_or_path):
                    try:
                        with open(message_or_path, "r", encoding="utf-8") as f:
                            messages = [line.strip() for line in f.read().split("\n") if line.strip()]
                    except Exception as e:
                        logger.error(f"Error reading message file: {e}")
                        messages = [message_or_path]
                else:
                    messages = [message_or_path]
                    
                for msg in messages:
                    steps.append({"type": "input", "selector": {"text": "Nhắn tin...|Aa|Type a message...|Message..."}, "value": msg, "required": False})
                    steps.append({"type": "delay", "seconds": 1.0})
                    steps.append({"type": "click", "selector": {"content_desc": "Gửi|Send|Đăng|Publish|Post"}, "required": False})
                    steps.append({"type": "press", "key": "enter"})
                    steps.append({"type": "delay", "seconds": delay_sec})
                
        elif index == 4: # FB Auto Post
            url_or_path = self.f5_url.toPlainText().strip()
            post_content = self.f5_content.toPlainText().strip()
            image_paths = [self.f5_image_list.item(i).text() for i in range(self.f5_image_list.count())]
            
            urls = []
            if url_or_path.endswith(".txt") and os.path.exists(url_or_path):
                try:
                    with open(url_or_path, "r", encoding="utf-8") as f:
                        urls = [line.strip() for line in f.read().split("\n") if line.strip()]
                except Exception as e:
                    logger.error(f"Error reading URL file: {e}")
                    urls = [url_or_path]
            elif url_or_path:
                urls = [line.strip() for line in url_or_path.split("\n") if line.strip()]
                
            if not urls:
                urls = [""]
                
            for url in urls:
                if url:
                    steps.append({"type": "open_link", "url": url})
                    steps.append({"type": "delay", "seconds": 5.0})
                
                if image_paths:
                    steps.append({"type": "push_images", "images": image_paths})
                    steps.append({"type": "delay", "seconds": 2.0})
                    
                steps.append({"type": "click", "selector": {"text": "Bạn đang nghĩ gì?|Viết gì đó...|Write something...|Tạo bài viết công khai...|Tạo bài viết...|Create a public post...|Bạn viết gì đi...|Bạn viết gì đi"}, "required": False})
                steps.append({"type": "delay", "seconds": 3.0})
                
                if post_content:
                    steps.append({"type": "input", "selector": {"text": "Bạn đang nghĩ gì?|Viết gì đó...|Write something...|Tạo bài viết công khai...|Tạo bài viết...|Create a public post...|Bạn viết gì đi...|Bạn viết gì đi"}, "value": post_content, "required": False})
                    steps.append({"type": "delay", "seconds": 2.0})
                    
                if image_paths:
                    steps.append({"type": "hide_keyboard"})
                    steps.append({"type": "delay", "seconds": 1.5})
                    steps.append({"type": "click", "selector": {"text": "Ảnh/Video|Photo/Video|Ảnh|Photo"}, "required": False})
                    steps.append({"type": "delay", "seconds": 3.0})
                    steps.append({"type": "select_photos", "count": len(image_paths)})
                    steps.append({"type": "delay", "seconds": 2.0})
                    steps.append({"type": "click", "selector": {"text": "Tiếp|Next|Xong|Done|Tiếp tục"}, "required": False})
                    steps.append({"type": "delay", "seconds": 2.0})
                    
                steps.append({"type": "click", "selector": {"content_desc": "Đăng|Post|Publish"}, "required": False})
                steps.append({"type": "delay", "seconds": 4.0})
                
        return steps
        
    def browse_f1_url_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file chứa danh sách Link", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            self.f1_url.setText(file_path)

    def browse_f2_url_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file chứa danh sách Link", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            self.f2_url.setText(file_path)

    def browse_f3_url_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file chứa danh sách Link", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.f3_urls.setPlainText(content)
            except Exception as e:
                logger.error(f"Lỗi đọc file link nhóm: {e}")

    def browse_f4_msg_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file chứa tin nhắn", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            self.f4_message.setText(file_path)

    def browse_f5_url_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file chứa danh sách Link", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            self.f5_url.setPlainText(file_path)

    def insert_selected_emoji(self, index):
        if index == 0:
            return
        emoji = self.f5_btn_emoji.itemText(index)
        self.f5_content.insertPlainText(emoji)
        self.f5_btn_emoji.setCurrentIndex(0) # reset
        
    def on_font_style_selected(self, index):
        if index == 0:
            return
        font_name = self.f5_combo_fonts.itemText(index)
        cursor = self.f5_content.textCursor()
        if not cursor.hasSelection():
            self.f5_combo_fonts.setCurrentIndex(0)
            return
        selected_text = cursor.selectedText()
        formatted = ""
        if "Bold" in font_name:
            formatted = to_unicode_bold(selected_text)
        elif "Italic" in font_name:
            formatted = to_unicode_italic(selected_text)
        elif "Underline" in font_name:
            formatted = to_unicode_underline(selected_text)
        elif "Bubble" in font_name:
            formatted = to_unicode_bubble(selected_text)
        elif "Double-Struck" in font_name:
            formatted = to_unicode_double_struck(selected_text)
        elif "Script" in font_name:
            formatted = to_unicode_script(selected_text)
            
        cursor.insertText(formatted)
        self.f5_combo_fonts.setCurrentIndex(0) # reset
        
    def apply_text_format(self, format_type):
        cursor = self.f5_content.textCursor()
        if not cursor.hasSelection():
            return
        selected_text = cursor.selectedText()
        formatted = ""
        if format_type == "bold":
            formatted = to_unicode_bold(selected_text)
        elif format_type == "italic":
            formatted = to_unicode_italic(selected_text)
        elif format_type == "underline":
            formatted = to_unicode_underline(selected_text)
        cursor.insertText(formatted)

    def f5_add_image(self):
        file_paths, _ = QFileDialog.getOpenFileNames(self, "Chọn hình ảnh đăng kèm", "", "Image Files (*.png *.jpg *.jpeg *.webp *.gif);;All Files (*)")
        if file_paths:
            self.f5_image_list.addItems(file_paths)
            
    def f5_delete_image(self):
        current_row = self.f5_image_list.currentRow()
        if current_row >= 0:
            self.f5_image_list.takeItem(current_row)
            
    def f5_move_image_up(self):
        row = self.f5_image_list.currentRow()
        if row > 0:
            item = self.f5_image_list.takeItem(row)
            self.f5_image_list.insertItem(row - 1, item)
            self.f5_image_list.setCurrentRow(row - 1)
            
    def f5_move_image_down(self):
        row = self.f5_image_list.currentRow()
        if row < self.f5_image_list.count() - 1 and row >= 0:
            item = self.f5_image_list.takeItem(row)
            self.f5_image_list.insertItem(row + 1, item)
            self.f5_image_list.setCurrentRow(row + 1)

    def load_to_workflow_canvas(self):
        steps = self.get_steps_for_template()
        if not steps:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập cấu hình trước khi nạp kịch bản.")
            return
            
        inspector_page = self.main_window.page_instances["UI Inspector"]
        inspector_page.canvas.clear()
        
        for step in steps:
            step_type = step.get("type", "")
            label = f"Hành động: {step_type.upper()}"
            if step_type == "click":
                sel = step.get("selector", {})
                label = f"Click: '{list(sel.values())[0]}'"
            elif step_type == "input":
                sel = step.get("selector", {})
                label = f"Nhập: '{step.get('value', '')}' vào '{list(sel.values())[0].split('/')[-1]}'"
            elif step_type == "delay":
                label = f"Nghỉ chờ: {step.get('seconds', 1.0)} giây"
            elif step_type == "press":
                label = f"Ấn phím: {step.get('key', '').upper()}"
            elif step_type == "hide_keyboard":
                label = "Ẩn bàn phím ảo (nếu hiện)"
            elif step_type == "fast_scroll":
                label = f"Cuộn nhanh: {'XUỐNG' if step.get('direction', 'up') == 'up' else 'LÊN'}"
            elif step_type == "open_link":
                label = f"Mở link: {step.get('url', '')}"
            elif step_type == "push_images":
                label = f"Đẩy {len(step.get('images', []))} ảnh lên đt"
            elif step_type == "select_photos":
                label = f"Chọn {step.get('count', 1)} ảnh từ thư viện"
                
            inspector_page.add_dropped_block(label, step)
            
        # Switch tab to UI Inspector (index 1)
        self.main_window.nav_group[1].click()
        logger.info("Script successfully loaded to Inspector canvas")

    def generate_python_code(self):
        serials = list(self.main_window.selected_control_serials) or [self.main_window.selected_device_serial or "R5GYC25E11H"]
        index = self.tpl_combo.currentIndex()
        
        if index == 4: # Auto Poster
            url_or_path = self.f5_url.toPlainText().strip()
            post_content = self.f5_content.toPlainText().strip()
            image_paths = [self.f5_image_list.item(i).text() for i in range(self.f5_image_list.count())]
            
            post_content_esc = post_content.replace("'", "\\'").replace("\n", "\\n")
            url_or_path_esc = url_or_path.replace("'", "\\'").replace("\n", "\\n")
            
            code = (
                "import uiautomator2 as u2\n"
                "import time\n"
                "import subprocess\n"
                "import os\n"
                "import concurrent.futures\n\n"
                f"# Danh sách các thiết bị điều khiển\n"
                f"serials = {repr(serials)}\n\n"
                f"images = {repr(image_paths)}\n"
                f"post_content = '{post_content_esc}'\n\n"
                "def push_images(serial, img_list):\n"
                "    if not img_list:\n"
                "        return\n"
                "    print(f'[{serial}] Đang đẩy {len(img_list)} ảnh lên thiết bị...')\n"
                "    subprocess.run(['adb', '-s', serial, 'shell', 'rm', '-rf', '/sdcard/phoneFarm_temp'])\n"
                "    subprocess.run(['adb', '-s', serial, 'shell', 'mkdir', '-p', '/sdcard/phoneFarm_temp'])\n"
                "    for idx, img_path in enumerate(img_list):\n"
                "        if os.path.exists(img_path):\n"
                "            ext = os.path.splitext(img_path)[1] or '.jpg'\n"
                "            dest = f'/sdcard/phoneFarm_temp/img_{idx}{ext}'\n"
                "            subprocess.run(['adb', '-s', serial, 'push', img_path, dest])\n"
                "            subprocess.run(['adb', '-s', serial, 'shell', 'am', 'broadcast', '-a', 'android.intent.action.MEDIA_SCANNER_SCAN_FILE', '-d', f'file://{dest}'])\n\n"
                "def select_photos(d, count):\n"
                "    photo_nodes = d(classNameMatches='(?i).*(ViewGroup|FrameLayout).*', clickable=True)\n"
                "    clicked = 0\n"
                "    for node in photo_nodes:\n"
                "        try:\n"
                "            b = node.bounds()\n"
                "            if b[1] < 140:\n"
                "                continue\n"
                "            if b[0] < 50 and b[1] < 200: # skip camera cell\n"
                "                continue\n"
                "            node.click()\n"
                "            time.sleep(1.0)\n"
                "            clicked += 1\n"
                "            if clicked >= count:\n"
                "                break\n"
                "        except Exception:\n"
                "            pass\n"
                "    return clicked >= count\n\n"
                "def find_write_post_box(d):\n"
                "    elem = d(textMatches='(?i).*(B\\u1ea1n \\u0111ang ngh\\u0129 g\\u00ec|Vi\\u1ebft g\\u00ec \\u0111\\u00f3|Write something|T\\u1ea1o b\\u00e0i vi\\u1ebft c\\u00f4ng khai|T\\u1ea1o b\\u00e0i vi\\u1ebft|Create a public post|B\\u1ea1n vi\\u1ebft g\\u00ec \\u0111i).*')\n"
                "    if elem.exists:\n"
                "        return elem\n"
                "    width, height = d.info['displayWidth'], d.info['displayHeight']\n"
                "    for node in d(className='android.view.ViewGroup', clickable=True):\n"
                "        try:\n"
                "            b = node.bounds()\n"
                "            w, h = b[2] - b[0], b[3] - b[1]\n"
                "            y1, x1 = b[1], b[0]\n"
                "            if (0.25 * height <= y1 <= 0.85 * height and 0.60 * width <= w <= 0.90 * width and 0.02 * height <= h <= 0.08 * height and 0.06 * width <= x1 <= 0.25 * width):\n"
                "                return node\n"
                "        except Exception:\n"
                "            pass\n"
                "    return None\n\n"
                "def find_compose_input_field(d):\n"
                "    width, height = d.info['displayWidth'], d.info['displayHeight']\n"
                "    for node in d(clickable=True):\n"
                "        try:\n"
                "            b = node.bounds()\n"
                "            w, h = b[2] - b[0], b[3] - b[1]\n"
                "            y1 = b[1]\n"
                "            if (node.info.get('className') in ['android.view.ViewGroup', 'android.widget.EditText', 'android.view.View'] and w >= 0.85 * width and 0.15 * height <= h <= 0.45 * height and 0.08 * height <= y1 <= 0.25 * height):\n"
                "                return node\n"
                "        except Exception:\n"
                "            pass\n"
                "    return None\n\n"
                "def find_publish_button(d):\n"
                "    for node in d(descriptionMatches='(?i).*(\\u0110\\u0103ng|Post|Publish).*'):\n"
                "        return node\n"
                "    for node in d(textMatches='(?i).*(\\u0110\\u0103ng|Post|Publish).*'):\n"
                "        return node\n"
                "    width, height = d.info['displayWidth'], d.info['displayHeight']\n"
                "    candidates = []\n"
                "    for node in d(clickable=True):\n"
                "        try:\n"
                "            b = node.bounds()\n"
                "            w, h = b[2] - b[0], b[3] - b[1]\n"
                "            y1, x1 = b[1], b[0]\n"
                "            is_top_right = (y1 <= 0.15 * height and x1 >= 0.55 * width and w <= 0.45 * width and h <= 0.12 * height)\n"
                "            is_bottom_wide = (y1 >= 0.80 * height and w >= 0.75 * width and 0.02 * height <= h <= 0.12 * height)\n"
                "            if is_top_right or is_bottom_wide:\n"
                "                candidates.append((node, y1))\n"
                "        except Exception:\n"
                "            pass\n"
                "    if candidates:\n"
                "        candidates.sort(key=lambda x: x[1], reverse=True)\n"
                "        return candidates[0][0]\n"
                "    return None\n\n"
                "def find_photo_video_button(d):\n"
                "    for node in d(textMatches='(?i).*(Ảnh/Video|Photo/Video|Ảnh|Photo).*'):\n"
                "        return node\n"
                "    for node in d(descriptionMatches='(?i).*(Ảnh/Video|Photo/Video|Ảnh|Photo).*'):\n"
                "        return node\n"
                "    width, height = d.info['displayWidth'], d.info['displayHeight']\n"
                "    type_a_candidates = []\n"
                "    type_b_candidates = []\n"
                "    for node in d(className='android.view.ViewGroup', clickable=True):\n"
                "        try:\n"
                "            b = node.bounds()\n"
                "            w, h = b[2] - b[0], b[3] - b[1]\n"
                "            y1, x1 = b[1], b[0]\n"
                "            is_type_a = (0.35 * height <= y1 <= 0.65 * height and w <= 0.25 * width and h <= 0.10 * height and 0.10 * width <= x1 <= 0.22 * width)\n"
                "            is_type_b = (0.45 * height <= y1 <= 0.75 * height and w >= 0.80 * width and 0.02 * height <= h <= 0.08 * height)\n"
                "            if is_type_a:\n"
                "                type_a_candidates.append((node, y1))\n"
                "            elif is_type_b:\n"
                "                type_b_candidates.append((node, y1))\n"
                "        except Exception:\n"
                "            pass\n"
                "    if type_b_candidates:\n"
                "        type_b_candidates.sort(key=lambda x: x[1])\n"
                "        return type_b_candidates[0][0]\n"
                "    elif type_a_candidates:\n"
                "        type_a_candidates.sort(key=lambda x: x[1])\n"
                "        return type_a_candidates[0][0]\n"
                "    return None\n\n"
                "def run_device_automation(serial):\n"
                "    try:\n"
                "        d = u2.connect(serial)\n"
                "        print(f'[{serial}] Connected to device')\n"
                f"        url_or_path = '{url_or_path_esc}'\n"
                "        urls = []\n"
                "        if url_or_path.endswith('.txt') and os.path.exists(url_or_path):\n"
                "            try:\n"
                "                with open(url_or_path, 'r', encoding='utf-8') as f:\n"
                "                    urls = [line.strip() for line in f.read().split('\\n') if line.strip()]\n"
                "            except Exception as e:\n"
                "                print(f'[{serial}] Error reading file:', e)\n"
                "                urls = [url_or_path]\n"
                "        elif url_or_path:\n"
                "            urls = [line.strip() for line in url_or_path.split('\\n') if line.strip()]\n\n"
                "        if not urls:\n"
                "            urls = ['']\n\n"
                "        for url in urls:\n"
                "            if url:\n"
                "                print(f'[{serial}] Mở link:', url)\n"
                "                subprocess.run(['adb', '-s', serial, 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', url])\n"
                "                time.sleep(5.0)\n\n"
                "            if images:\n"
                "                push_images(serial, images)\n"
                "                time.sleep(2.0)\n\n"
                "            # Click Bạn đang nghĩ gì?\n"
                 "            elem = find_write_post_box(d)\n"
                 "            if elem is not None:\n"
                 "                elem.click()\n"
                 "                time.sleep(3.0)\n"
                 "                if post_content:\n"
                 "                    input_field = find_compose_input_field(d)\n"
                 "                    if input_field is not None:\n"
                 "                        input_field.set_text(post_content)\n"
                 "                    else:\n"
                 "                        d(focused=True).set_text(post_content)\n"
                 "                    time.sleep(2.0)\n\n"
                 "                if images:\n"
                 "                    res_kb = subprocess.run(['adb', '-s', serial, 'shell', 'dumpsys', 'input_method'], stdout=subprocess.PIPE, text=True)\n"
                 "                    if 'mInputShown=true' in res_kb.stdout:\n"
                 "                        d.press('back')\n"
                 "                        time.sleep(1.5)\n"
                 "                    elem_media = find_photo_video_button(d)\n"
                 "                    if elem_media is not None:\n"
                 "                        elem_media.click()\n"
                 "                        time.sleep(3.0)\n"
                 "                        select_photos(d, len(images))\n"
                 "                        time.sleep(2.0)\n"
                 "                        elem_done = None\n"
                 "                        for val in ['Tiếp', 'Next', 'Xong', 'Done', 'Tiếp tục']:\n"
                 "                            if d(text=val).exists:\n"
                 "                                elem_done = d(text=val)\n"
                 "                                break\n"
                 "                            elif d(description=val).exists:\n"
                 "                                elem_done = d(description=val)\n"
                 "                                break\n"
                 "                        if elem_done is not None:\n"
                 "                            elem_done.click()\n"
                 "                            time.sleep(2.0)\n\n"
                 "                elem_post = find_publish_button(d)\n"
                 "                if elem_post is not None:\n"
                 "                    elem_post.click()\n"
                 "                    time.sleep(4.0)\n"
                "    except Exception as e:\n"
                "        print(f'[{serial}] Lỗi khi chạy kịch bản: {e}')\n\n"
                "def run_automation():\n"
                "    with concurrent.futures.ThreadPoolExecutor(max_workers=len(serials)) as executor:\n"
                "        executor.map(run_device_automation, serials)\n\n"
                "if __name__ == '__main__':\n"
                "    run_automation()\n"
            )
            self.code_edit.setPlainText(code)
            return

        steps = self.get_steps_for_template()
        
        code = (
            "import uiautomator2 as u2\n"
            "import time\n"
            "import subprocess\n"
            "import concurrent.futures\n"
            "import os\n\n"
            "# Danh sách các thiết bị điều khiển\n"
            f"serials = {repr(serials)}\n\n"
            "def run_device_automation(serial):\n"
            "    try:\n"
            "        # Kết nối thiết bị qua uiautomator2\n"
            "        d = u2.connect(serial)\n"
            "        print(f'[{serial}] Connected to device')\n"
        )
        
        if not steps:
            code += "        print('Không có bước kịch bản nào được thiết lập.')\n"
        else:
            for idx, step in enumerate(steps):
                step_type = step.get("type", "")
                code += f"        # Bước {idx + 1}: {step_type.upper()}\n"
                if step_type == "open_link":
                    url = step.get("url", "")
                    code += (
                        f"        print(f'[{{serial}}] Mở link: {url}')\n"
                        f"        subprocess.run(['adb', '-s', serial, 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', '{url}'])\n"
                    )
                elif step_type == "delay":
                    sec = step.get("seconds", 1.0)
                    code += f"        time.sleep({sec})\n"
                elif step_type == "click":
                    sel = step.get("selector", {})
                    timeout = step.get("timeout", 15.0)
                    if "text" in sel:
                        term = sel["text"]
                        code += (
                            f"        # Click theo văn bản (regex match)\n"
                            f"        elem = d(textMatches='(?i).*({term}).*')\n"
                            f"        if elem.wait(timeout={timeout}):\n"
                            f"            elem.click()\n"
                            f"        else:\n"
                            f"            print(f'[{{serial}}] Không tìm thấy element {term} trong {timeout}s, tiếp tục kịch bản...')\n"
                        )
                    elif "content_desc" in sel:
                        term = sel["content_desc"]
                        code += (
                            f"        # Click theo mô tả content-desc\n"
                            f"        elem = d(descriptionMatches='(?i).*({term}).*')\n"
                            f"        if elem.wait(timeout={timeout}):\n"
                            f"            elem.click()\n"
                        )
                elif step_type == "input":
                    sel = step.get("selector", {})
                    val = step.get("value", "")
                    term = list(sel.values())[0]
                    # Escape newlines and single quotes inside generated code strings safely
                    val_esc = val.replace("'", "\\'").replace("\n", "\\n")
                    code += (
                        f"        # Nhập văn bản vào text field\n"
                        f"        elem = d(textMatches='(?i).*({term}).*')\n"
                        f"        if elem.exists:\n"
                        f"            elem.click()\n"
                        f"            time.sleep(0.3)\n"
                        f"            elem.set_text('{val_esc}')\n"
                        f"        else:\n"
                        f"            d(focused=True).set_text('{val_esc}')\n"
                    )
                elif step_type == "press":
                    key = step.get("key", "back")
                    code += f"        d.press('{key}')\n"
                elif step_type == "hide_keyboard":
                    code += (
                        f"        # Ẩn bàn phím ảo nếu đang hiện\n"
                        f"        res_kb = subprocess.run(['adb', '-s', serial, 'shell', 'dumpsys', 'input_method'], stdout=subprocess.PIPE, text=True)\n"
                        f"        if 'mInputShown=true' in res_kb.stdout:\n"
                        f"            d.press('back')\n"
                        f"            time.sleep(1.5)\n"
                    )
                elif step_type == "fast_scroll":
                    direction = step.get("direction", "up")
                    code += f"        d.swipe_ext('{direction}', scale=0.8)\n"
                code += "\n"
                
        code += (
            "    except Exception as e:\n"
            "        print(f'[{{serial}}] Lỗi khi chạy kịch bản: {e}')\n\n"
            "def run_automation():\n"
            "    with concurrent.futures.ThreadPoolExecutor(max_workers=len(serials)) as executor:\n"
            "        executor.map(run_device_automation, serials)\n\n"
            "if __name__ == '__main__':\n"
            "    run_automation()\n"
        )
        self.code_edit.setPlainText(code)

    def copy_code(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.code_edit.toPlainText())
        logger.info("Script copied to system clipboard successfully")
