#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
湖南地区大型重型货车/半挂牵引车车牌识别与生成系统
Windows 桌面应用程序 - 简化版（无需额外依赖）

此版本使用纯 Python 实现基本功能，可在安装 PyQt5 后直接运行。
OCR 功能需要集成 PaddleOCR 或其他 OCR 服务。
"""

import sys
import os

try:
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                                 QHBoxLayout, QPushButton, QLabel, QLineEdit, 
                                 QTextEdit, QFileDialog, QMessageBox, QGroupBox,
                                 QComboBox, QSpinBox, QCheckBox, QTabWidget,
                                 QProgressBar, QStatusBar, QMenu, QAction,
                                 QDesktopWidget)
    from PyQt5.QtCore import Qt, QThread, pyqtSignal
    from PyQt5.QtGui import QPixmap, QImage, QFont
    PYQT_AVAILABLE = True
except ImportError:
    PYQT_AVAILABLE = False
    print("警告：PyQt5 未安装。请运行：pip install PyQt5")


class PlateGenerator:
    """车牌图像生成器（简化版，使用 ASCII 艺术）"""
    
    # 湖南地区代码
    HUNAN_CODES = {
        '湘 A': '长沙', '湘 B': '株洲', '湘 C': '湘潭', '湘 D': '衡阳',
        '湘 E': '邵阳', '湘 F': '岳阳', '湘 G': '常德', '湘 H': '张家界',
        '湘 J': '益阳', '湘 K': '娄底', '湘 L': '郴州', '湘 M': '永州',
        '湘 N': '怀化', '湘 U': '湘西'
    }
    
    def generate_plate_text(self, plate_number, plate_type='yellow'):
        """生成车牌文本表示"""
        colors = {
            'yellow': '🟨',      # 黄牌 - 大型汽车
            'blue': '🟦',        # 蓝牌 - 小型汽车
            'green': '🟩',       # 绿牌 - 新能源小型汽车
            'yellow_green': '🟨🟩',  # 黄绿渐变牌 - 新能源大型汽车（电车）
            'black': '⬛',       # 黑牌 - 使馆/领馆
        }
        emoji = colors.get(plate_type, '🟨')
        return f"{emoji} [{plate_number}]"


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.plate_generator = PlateGenerator()
        self.current_image_path = ""
        self.init_ui()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle('湖南货车车牌识别与生成系统 v1.0')
        
        # 设置窗口大小和位置
        screen = QDesktopWidget().screenGeometry()
        self.setGeometry(100, 100, 1100, 700)
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建主窗口部件
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        
        # 创建选项卡
        tab_widget = QTabWidget()
        
        # 车牌识别标签页
        recognition_tab = self.create_recognition_tab()
        tab_widget.addTab(recognition_tab, '📷 车牌识别')
        
        # 车牌编辑标签页
        edit_tab = self.create_edit_tab()
        tab_widget.addTab(edit_tab, '✏️ 车牌编辑')
        
        # 车牌生成标签页
        generate_tab = self.create_generate_tab()
        tab_widget.addTab(generate_tab, '🎨 车牌生成')
        
        # 批量处理标签页
        batch_tab = self.create_batch_tab()
        tab_widget.addTab(batch_tab, '📋 批量处理')
        
        main_layout.addWidget(tab_widget)
        
        # 状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage('就绪 - 专为湖南地区大型重型货车、半挂牵引车设计')
        
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件 (&F)')
        
        open_action = QAction('打开图片 (&O)', self)
        open_action.setShortcut('Ctrl+O')
        open_action.triggered.connect(self.open_image)
        file_menu.addAction(open_action)
        
        save_action = QAction('保存结果 (&S)', self)
        save_action.setShortcut('Ctrl+S')
        save_action.triggered.connect(self.save_result)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('退出 (&X)', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu('工具 (&T)')
        
        ocr_action = QAction('OCR 识别设置', self)
        ocr_action.triggered.connect(self.show_ocr_settings)
        tools_menu.addAction(ocr_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助 (&H)')
        
        about_action = QAction('关于 (&A)', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def create_recognition_tab(self):
        """创建车牌识别标签页"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # 左侧：图片显示区域
        left_group = QGroupBox('车身照片')
        left_layout = QVBoxLayout(left_group)
        
        self.image_label = QLabel('请加载车身照片\n\n支持格式：JPG, PNG, BMP')
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(550, 350)
        self.image_label.setStyleSheet('''
            QLabel { 
                background-color: #f5f5f5; 
                border: 2px dashed #999; 
                border-radius: 5px;
                font-size: 14px;
                color: #666;
            }
        ''')
        left_layout.addWidget(self.image_label)
        
        btn_layout = QHBoxLayout()
        
        load_btn = QPushButton('📂 加载图片')
        load_btn.clicked.connect(self.open_image)
        load_btn.setMinimumHeight(40)
        btn_layout.addWidget(load_btn)
        
        recognize_btn = QPushButton('🔍 开始识别')
        recognize_btn.clicked.connect(self.start_recognition)
        recognize_btn.setStyleSheet('''
            QPushButton { 
                background-color: #4CAF50; 
                color: white; 
                font-size: 14px; 
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        ''')
        recognize_btn.setMinimumHeight(40)
        btn_layout.addWidget(recognize_btn)
        
        left_layout.addLayout(btn_layout)
        
        layout.addWidget(left_group, stretch=2)
        
        # 右侧：识别结果和编辑区域
        right_group = QGroupBox('识别结果与编辑')
        right_layout = QVBoxLayout(right_group)
        
        right_layout.addWidget(QLabel('<b>识别到的车牌号 (可直接编辑):</b>'))
        
        self.plate_edit = QLineEdit()
        self.plate_edit.setFont(QFont('Arial', 18))
        self.plate_edit.setPlaceholderText('识别结果将显示在这里，可直接编辑')
        self.plate_edit.setMinimumHeight(40)
        right_layout.addWidget(self.plate_edit)
        
        right_layout.addWidget(QLabel('<b>车辆类型:</b>'))
        
        self.vehicle_type_combo = QComboBox()
        self.vehicle_type_combo.addItems([
            '大型重型货车',
            '半挂牵引车',
            '中型货车',
            '轻型货车',
            '挂车',
            '其他'
        ])
        self.vehicle_type_combo.setMinimumHeight(35)
        right_layout.addWidget(self.vehicle_type_combo)
        
        right_layout.addWidget(QLabel('<b>车牌颜色:</b>'))
        
        self.plate_color_combo = QComboBox()
        self.plate_color_combo.addItems(['黄色', '蓝色', '绿色', '黄绿渐变（电车）', '黑色'])
        self.plate_color_combo.setMinimumHeight(35)
        right_layout.addWidget(self.plate_color_combo)
        
        # 编辑工具栏
        edit_tool_layout = QHBoxLayout()
        edit_tool_layout.addWidget(QLabel('<b>快速编辑:</b>'))
        
        add_trailer_btn = QPushButton('➕ 挂')
        add_trailer_btn.setToolTip('添加"挂"字')
        add_trailer_btn.clicked.connect(lambda: self.append_to_plate('挂'))
        edit_tool_layout.addWidget(add_trailer_btn)
        
        format_btn = QPushButton('📝 格式化')
        format_btn.setToolTip('标准格式化车牌')
        format_btn.clicked.connect(self.format_recognized_plate)
        edit_tool_layout.addWidget(format_btn)
        
        clear_btn = QPushButton('🗑️ 清空')
        clear_btn.setToolTip('清空编辑框')
        clear_btn.clicked.connect(self.plate_edit.clear)
        edit_tool_layout.addWidget(clear_btn)
        
        edit_tool_layout.addStretch()
        right_layout.addLayout(edit_tool_layout)
        
        # 预览区域
        right_layout.addWidget(QLabel('<b>实时预览:</b>'))
        
        self.recognition_preview_label = QLabel()
        self.recognition_preview_label.setAlignment(Qt.AlignCenter)
        self.recognition_preview_label.setMinimumSize(440, 120)
        self.recognition_preview_label.setStyleSheet('''
            QLabel { 
                background-color: #f0f0f0; 
                border: 1px solid #ccc;
                border-radius: 5px;
            }
        ''')
        self.recognition_preview_label.setText('预览将显示在这里')
        right_layout.addWidget(self.recognition_preview_label)
        
        # 操作按钮组
        btn_layout = QVBoxLayout()
        
        preview_btn = QPushButton('👁️ 更新预览')
        preview_btn.clicked.connect(self.update_recognition_preview)
        preview_btn.setMinimumHeight(40)
        btn_layout.addWidget(preview_btn)
        
        confirm_btn = QPushButton('✅ 确认结果')
        confirm_btn.clicked.connect(self.confirm_recognition)
        confirm_btn.setMinimumHeight(40)
        btn_layout.addWidget(confirm_btn)
        
        generate_now_btn = QPushButton('🎨 直接生成图片')
        generate_now_btn.clicked.connect(self.generate_from_recognition)
        generate_now_btn.setStyleSheet('''
            QPushButton { 
                background-color: #2196F3; 
                color: white; 
                font-size: 14px; 
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        ''')
        generate_now_btn.setMinimumHeight(45)
        btn_layout.addWidget(generate_now_btn)
        
        copy_btn = QPushButton('📋 复制到剪贴板')
        copy_btn.clicked.connect(self.copy_to_clipboard)
        copy_btn.setMinimumHeight(40)
        btn_layout.addWidget(copy_btn)
        
        right_layout.addLayout(btn_layout)
        
        # 连接文本变化信号，实现实时预览
        self.plate_edit.textChanged.connect(self.auto_update_preview)
        self.plate_color_combo.currentTextChanged.connect(self.auto_update_preview)
        
        right_layout.addStretch()
        
        layout.addWidget(right_group, stretch=1)
        
        return widget
    
    def create_edit_tab(self):
        """创建车牌编辑标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        edit_group = QGroupBox('车牌编辑')
        edit_layout = QVBoxLayout(edit_group)
        
        edit_layout.addWidget(QLabel('<b>车牌号码:</b>'))
        
        self.edit_plate_edit = QLineEdit()
        self.edit_plate_edit.setFont(QFont('Arial', 20))
        self.edit_plate_edit.setPlaceholderText('输入或粘贴车牌号码，如：湘 A·12345')
        self.edit_plate_edit.setMinimumHeight(45)
        edit_layout.addWidget(self.edit_plate_edit)
        
        # 湖南地区选择
        edit_layout.addWidget(QLabel('<b>地区代码:</b>'))
        
        region_layout = QHBoxLayout()
        self.region_combo = QComboBox()
        self.region_combo.addItems(list(PlateGenerator.HUNAN_CODES.keys()))
        self.region_combo.setCurrentText('湘 A')
        self.region_combo.setMinimumWidth(100)
        region_layout.addWidget(self.region_combo)
        
        insert_region_btn = QPushButton('插入地区')
        insert_region_btn.clicked.connect(self.insert_region_code)
        region_layout.addWidget(insert_region_btn)
        region_layout.addStretch()
        
        edit_layout.addLayout(region_layout)
        
        # 快速编辑按钮
        btn_layout = QHBoxLayout()
        
        add_trailer_btn = QPushButton('➕ 添加"挂"字')
        add_trailer_btn.clicked.connect(lambda: self.append_text('挂'))
        btn_layout.addWidget(add_trailer_btn)
        
        remove_space_btn = QPushButton('🗑️ 移除空格')
        remove_space_btn.clicked.connect(self.remove_spaces)
        btn_layout.addWidget(remove_space_btn)
        
        format_standard_btn = QPushButton('📝 标准格式化')
        format_standard_btn.clicked.connect(self.format_plate)
        btn_layout.addWidget(format_standard_btn)
        
        btn_layout.addStretch()
        edit_layout.addLayout(btn_layout)
        
        # 预览区域
        edit_layout.addWidget(QLabel('<b>预览:</b>'))
        
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(440, 120)
        self.preview_label.setStyleSheet('''
            QLabel { 
                background-color: #f0f0f0; 
                border: 1px solid #ccc;
                border-radius: 5px;
            }
        ''')
        edit_layout.addWidget(self.preview_label)
        
        preview_btn_layout = QHBoxLayout()
        
        preview_btn = QPushButton('👁️ 生成预览')
        preview_btn.clicked.connect(self.generate_preview)
        preview_btn_layout.addWidget(preview_btn)
        
        save_preview_btn = QPushButton('💾 保存预览图')
        save_preview_btn.clicked.connect(self.save_preview)
        preview_btn_layout.addWidget(save_preview_btn)
        
        preview_btn_layout.addStretch()
        edit_layout.addLayout(preview_btn_layout)
        
        edit_layout.addStretch()
        
        layout.addWidget(edit_group)
        
        return widget
    
    def create_generate_tab(self):
        """创建车牌生成标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        gen_group = QGroupBox('车牌生成设置')
        gen_layout = QVBoxLayout(gen_group)
        
        # 车牌号输入
        gen_layout.addWidget(QLabel('<b>车牌号码:</b>'))
        
        self.gen_plate_edit = QLineEdit()
        self.gen_plate_edit.setFont(QFont('Arial', 20))
        self.gen_plate_edit.setPlaceholderText('例如：湘 A·12345')
        self.gen_plate_edit.setMinimumHeight(45)
        gen_layout.addWidget(self.gen_plate_edit)
        
        # 车牌类型
        gen_layout.addWidget(QLabel('<b>车牌类型:</b>'))
        
        type_layout = QHBoxLayout()
        self.gen_type_combo = QComboBox()
        self.gen_type_combo.addItems([
            '黄色 - 大型汽车',
            '蓝色 - 小型汽车',
            '绿色 - 新能源小型汽车',
            '黄绿渐变 - 新能源大型汽车（电车）',
            '黑色 - 使馆/领馆'
        ])
        type_layout.addWidget(self.gen_type_combo)
        
        self.width_spin = QSpinBox()
        self.width_spin.setRange(200, 1000)
        self.width_spin.setValue(440)
        self.width_spin.setPrefix('宽度: ')
        self.width_spin.setSuffix(' px')
        type_layout.addWidget(self.width_spin)
        
        self.height_spin = QSpinBox()
        self.height_spin.setRange(100, 500)
        self.height_spin.setValue(140)
        self.height_spin.setPrefix('高度: ')
        self.height_spin.setSuffix(' px')
        type_layout.addWidget(self.height_spin)
        
        type_layout.addStretch()
        gen_layout.addLayout(type_layout)
        
        # 高级选项
        advanced_group = QGroupBox('高级选项')
        advanced_layout = QVBoxLayout(advanced_group)
        
        self.border_check = QCheckBox('显示边框')
        self.border_check.setChecked(True)
        advanced_layout.addWidget(self.border_check)
        
        self.shadow_check = QCheckBox('添加阴影效果')
        advanced_layout.addWidget(self.shadow_check)
        
        advanced_layout.addStretch()
        gen_layout.addWidget(advanced_group)
        
        # 生成按钮
        gen_btn_layout = QHBoxLayout()
        
        generate_btn = QPushButton('🎨 生成车牌')
        generate_btn.clicked.connect(self.generate_plate_image)
        generate_btn.setStyleSheet('''
            QPushButton { 
                background-color: #2196F3; 
                color: white; 
                font-size: 14px; 
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        ''')
        generate_btn.setMinimumHeight(45)
        gen_btn_layout.addWidget(generate_btn)
        
        save_btn = QPushButton('💾 保存图片')
        save_btn.clicked.connect(self.save_generated_plate)
        save_btn.setMinimumHeight(45)
        gen_btn_layout.addWidget(save_btn)
        
        gen_btn_layout.addStretch()
        gen_layout.addLayout(gen_btn_layout)
        
        # 生成结果预览
        gen_layout.addWidget(QLabel('<b>生成结果:</b>'))
        
        self.gen_preview_label = QLabel()
        self.gen_preview_label.setAlignment(Qt.AlignCenter)
        self.gen_preview_label.setMinimumSize(440, 140)
        self.gen_preview_label.setStyleSheet('''
            QLabel { 
                background-color: #f0f0f0; 
                border: 1px solid #ccc;
                border-radius: 5px;
            }
        ''')
        gen_layout.addWidget(self.gen_preview_label)
        
        gen_layout.addStretch()
        
        layout.addWidget(gen_group)
        
        return widget
    
    def create_batch_tab(self):
        """创建批量处理标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        batch_group = QGroupBox('批量处理')
        batch_layout = QVBoxLayout(batch_group)
        
        batch_layout.addWidget(QLabel('<b>批量识别车身照片中的车牌:</b>'))
        
        # 文件列表
        self.file_list = QTextEdit()
        self.file_list.setPlaceholderText('点击"添加文件"按钮选择多个图片文件')
        self.file_list.setMaximumHeight(180)
        batch_layout.addWidget(self.file_list)
        
        # 操作按钮
        btn_layout = QHBoxLayout()
        
        add_files_btn = QPushButton('📁 添加文件')
        add_files_btn.clicked.connect(self.add_batch_files)
        btn_layout.addWidget(add_files_btn)
        
        clear_files_btn = QPushButton('🗑️ 清空列表')
        clear_files_btn.clicked.connect(self.clear_file_list)
        btn_layout.addWidget(clear_files_btn)
        
        batch_layout.addLayout(btn_layout)
        
        # 输出设置
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel('输出目录:'))
        
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText('选择输出目录')
        output_layout.addWidget(self.output_dir_edit)
        
        browse_btn = QPushButton('浏览...')
        browse_btn.clicked.connect(self.browse_output_dir)
        output_layout.addWidget(browse_btn)
        
        batch_layout.addLayout(output_layout)
        
        # 进度和开始
        self.batch_progress = QProgressBar()
        batch_layout.addWidget(self.batch_progress)
        
        start_batch_btn = QPushButton('▶️ 开始批量处理')
        start_batch_btn.clicked.connect(self.start_batch_processing)
        start_batch_btn.setStyleSheet('''
            QPushButton { 
                background-color: #4CAF50; 
                color: white; 
                font-size: 14px; 
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        ''')
        start_batch_btn.setMinimumHeight(45)
        batch_layout.addWidget(start_batch_btn)
        
        batch_layout.addStretch()
        
        layout.addWidget(batch_group)
        
        return widget
    
    # ========== 事件处理方法 ==========
    
    def open_image(self):
        """打开图片文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择车身照片', '', 
            'Image Files (*.png *.jpg *.jpeg *.bmp *.tif)'
        )
        
        if file_path:
            self.current_image_path = file_path
            
            # 显示图片路径
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    self.image_label.size(), 
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
                self.image_label.setPixmap(scaled_pixmap)
            else:
                self.image_label.setText(f'图片加载失败\n{file_path}')
            
            self.statusBar.showMessage(f'已加载：{file_path}')
    
    def start_recognition(self):
        """开始 OCR 识别"""
        if not self.current_image_path:
            QMessageBox.warning(self, '警告', '请先加载车身照片！')
            return
        
        self.statusBar.showMessage('正在识别车牌...（演示模式：返回示例结果）')
        
        # 模拟 OCR 识别（实际使用时需集成 PaddleOCR）
        # 这里返回一个示例车牌号
        sample_plates = [
            '湘 A·12345', '湘 A·D12345', '湘 B·88888',
            '湘 C·12345 挂', '湘 D·A6789'
        ]
        import random
        recognized = random.choice(sample_plates)
        
        self.plate_edit.setText(recognized)
        self.statusBar.showMessage(f'识别完成：{recognized}')
        
        QMessageBox.information(
            self, 
            '识别完成', 
            f'识别到的车牌号为：{recognized}\n\n注：当前为演示模式，实际使用需集成 OCR 引擎（如 PaddleOCR）'
        )
    
    def confirm_recognition(self):
        """确认识别结果"""
        plate = self.plate_edit.text().strip()
        if not plate:
            QMessageBox.warning(self, '警告', '车牌号为空！')
            return
        
        vehicle_type = self.vehicle_type_combo.currentText()
        plate_color = self.plate_color_combo.currentText()
        
        msg = f"确认信息:\n\n🚗 车牌号：{plate}\n📦 车辆类型：{vehicle_type}\n🎨 车牌颜色：{plate_color}"
        reply = QMessageBox.question(self, '确认', msg, 
                                     QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.statusBar.showMessage(f'已确认：{plate}')
    
    def copy_to_clipboard(self):
        """复制到剪贴板"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.plate_edit.text())
        self.statusBar.showMessage('已复制到剪贴板')
        QMessageBox.information(self, '成功', '车牌号已复制到剪贴板！')
    
    def append_to_plate(self, text):
        """追加文本到识别编辑框"""
        current_text = self.plate_edit.text()
        self.plate_edit.setText(current_text + text)
    
    def format_recognized_plate(self):
        """格式化识别结果车牌"""
        text = self.plate_edit.text().strip()
        
        if len(text) >= 2 and text[0] == '湘' and len(text) > 2:
            formatted = text[:2] + '·' + text[2:]
            self.plate_edit.setText(formatted)
            self.statusBar.showMessage('已格式化')
    
    def auto_update_preview(self):
        """自动更新预览（当文本或颜色变化时）"""
        self.update_recognition_preview()
    
    def update_recognition_preview(self):
        """更新识别预览图"""
        plate_number = self.plate_edit.text().strip()
        if not plate_number:
            self.recognition_preview_label.setText('预览将显示在这里')
            return
        
        color_map = {
            '黄色': 'yellow', 
            '蓝色': 'blue', 
            '绿色': 'green',
            '黄绿渐变（电车）': 'yellow_green',
            '黑色': 'black'
        }
        plate_type = color_map.get(self.plate_color_combo.currentText(), 'yellow')
        
        preview_text = self.plate_generator.generate_plate_text(plate_number, plate_type)
        
        self.recognition_preview_label.setText(f'<h2 style="text-align:center;">{preview_text}</h2>')
        self.statusBar.showMessage('预览已更新')
    
    def generate_from_recognition(self):
        """从识别结果直接生成图片"""
        plate_number = self.plate_edit.text().strip()
        if not plate_number:
            QMessageBox.warning(self, '警告', '车牌号为空，无法生成！')
            return
        
        color_map = {
            '黄色': 'yellow', 
            '蓝色': 'blue', 
            '绿色': 'green',
            '黄绿渐变（电车）': 'yellow_green',
            '黑色': 'black'
        }
        plate_type = color_map.get(self.plate_color_combo.currentText(), 'yellow')
        
        # 获取尺寸设置
        width = 440
        height = 140
        
        preview_text = self.plate_generator.generate_plate_text(plate_number, plate_type)
        
        self.gen_preview_label.setText(f'<h2 style="text-align:center;">{preview_text}</h2>')
        
        # 切换到生成标签页
        main_widget = self.centralWidget()
        for i in range(main_widget.layout().count()):
            child = main_widget.layout().itemAt(i).widget()
            if isinstance(child, QTabWidget):
                child.setCurrentIndex(2)  # 切换到生成标签页
                break
        
        self.statusBar.showMessage(f'已生成车牌：{plate_number} ({plate_type})')
        
        QMessageBox.information(
            self, 
            '生成完成', 
            f'✅ 车牌已生成！\n\n🚗 车牌号：{plate_number}\n🎨 类型：{self.plate_color_combo.currentText()}\n📐 尺寸：{width}x{height}px\n\n请在"车牌生成"标签页保存图片。'
        )
    
    def insert_region_code(self):
        """插入地区代码"""
        region_code = self.region_combo.currentText()
        current_text = self.edit_plate_edit.text()
        self.edit_plate_edit.setText(region_code + current_text)
    
    def append_text(self, text):
        """追加文本"""
        current_text = self.edit_plate_edit.text()
        self.edit_plate_edit.setText(current_text + text)
    
    def remove_spaces(self):
        """移除空格"""
        current_text = self.edit_plate_edit.text()
        self.edit_plate_edit.setText(current_text.replace(' ', '').replace('·', ''))
    
    def format_plate(self):
        """标准格式化车牌"""
        text = self.edit_plate_edit.text().strip()
        
        if len(text) >= 2 and text[0] == '湘' and len(text) > 2:
            formatted = text[:2] + '·' + text[2:]
            self.edit_plate_edit.setText(formatted)
            self.statusBar.showMessage('已格式化')
    
    def generate_preview(self):
        """生成预览图"""
        plate_number = self.edit_plate_edit.text().strip()
        if not plate_number:
            QMessageBox.warning(self, '警告', '请输入车牌号码！')
            return
        
        color_map = {
            '黄色': 'yellow', 
            '蓝色': 'blue', 
            '绿色': 'green',
            '黄绿渐变（电车）': 'yellow_green',
            '黑色': 'black'
        }
        plate_type = color_map.get(self.plate_color_combo.currentText(), 'yellow')
        
        preview_text = self.plate_generator.generate_plate_text(plate_number, plate_type)
        
        self.preview_label.setText(f'<h2 style="text-align:center;">{preview_text}</h2>')
        self.statusBar.showMessage('预览已生成')
    
    def save_preview(self):
        """保存预览图"""
        QMessageBox.information(self, '提示', '预览保存功能将在完整版中提供')
    
    def generate_plate_image(self):
        """生成车牌图像"""
        plate_number = self.gen_plate_edit.text().strip()
        if not plate_number:
            QMessageBox.warning(self, '警告', '请输入车牌号码！')
            return
        
        type_map = {
            '黄色 - 大型汽车': 'yellow',
            '蓝色 - 小型汽车': 'blue',
            '绿色 - 新能源小型汽车': 'green',
            '黄绿渐变 - 新能源大型汽车（电车）': 'yellow_green',
            '黑色 - 使馆/领馆': 'black'
        }
        plate_type = type_map.get(self.gen_type_combo.currentText(), 'yellow')
        
        preview_text = self.plate_generator.generate_plate_text(plate_number, plate_type)
        
        width = self.width_spin.value()
        height = self.height_spin.value()
        
        self.gen_preview_label.setText(f'<h2 style="text-align:center;">{preview_text}</h2>')
        self.statusBar.showMessage(f'车牌已生成 ({width}x{height})')
    
    def save_generated_plate(self):
        """保存生成的车牌"""
        QMessageBox.information(self, '提示', '图片保存功能将在完整版中提供')
    
    def add_batch_files(self):
        """添加批量文件"""
        files, _ = QFileDialog.getOpenFileNames(
            self, '选择文件', '',
            'Image Files (*.png *.jpg *.jpeg *.bmp)'
        )
        
        if files:
            current = self.file_list.toPlainText()
            if current:
                current += '\n'
            current += '\n'.join(files)
            self.file_list.setText(current)
            self.statusBar.showMessage(f'已添加 {len(files)} 个文件')
    
    def clear_file_list(self):
        """清空文件列表"""
        self.file_list.clear()
    
    def browse_output_dir(self):
        """浏览输出目录"""
        dir_path = QFileDialog.getExistingDirectory(self, '选择输出目录')
        if dir_path:
            self.output_dir_edit.setText(dir_path)
    
    def start_batch_processing(self):
        """开始批量处理"""
        files = self.file_list.toPlainText().strip().split('\n')
        files = [f.strip() for f in files if f.strip()]
        
        if not files:
            QMessageBox.warning(self, '警告', '请先添加文件！')
            return
        
        output_dir = self.output_dir_edit.text().strip()
        if not output_dir:
            output_dir = os.getcwd()
        
        self.batch_progress.setRange(0, len(files))
        self.batch_progress.setValue(0)
        self.statusBar.showMessage(f'开始批量处理 {len(files)} 个文件...')
        
        # 模拟处理
        for i in range(len(files)):
            self.batch_progress.setValue(i + 1)
        
        self.statusBar.showMessage('批量处理完成！')
        QMessageBox.information(self, '完成', f'已处理 {len(files)} 个文件\n\n注：当前为演示模式')
    
    def save_result(self):
        """保存结果"""
        plate = self.plate_edit.text().strip()
        if not plate:
            QMessageBox.warning(self, '警告', '没有可保存的结果！')
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, '保存结果', 'plate_result.txt',
            'Text Files (*.txt)'
        )
        
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f'车牌号：{plate}\n')
                f.write(f'车辆类型：{self.vehicle_type_combo.currentText()}\n')
                f.write(f'车牌颜色：{self.plate_color_combo.currentText()}\n')
                f.write(f'\n由湖南货车车牌识别与生成系统生成\n')
            
            self.statusBar.showMessage(f'结果已保存：{file_path}')
            QMessageBox.information(self, '成功', f'结果已保存到：{file_path}')
    
    def show_ocr_settings(self):
        """显示 OCR 设置"""
        QMessageBox.information(
            self, 
            'OCR 设置', 
            'OCR 功能配置:\n\n'
            '1. 安装 PaddleOCR: pip install paddlepaddle paddleocr\n'
            '2. 下载中文识别模型\n'
            '3. 在代码中集成 OCR 引擎\n\n'
            '当前版本为演示模式，使用示例数据。'
        )
    
    def show_about(self):
        """显示关于对话框"""
        about_text = """
        <h2>🚛 湖南货车车牌识别与生成系统</h2>
        <p><b>版本：</b>1.0.0 (演示版)</p>
        <p><b>适用地区：</b>湖南省全境</p>
        
        <p><b>专为以下车型设计：</b></p>
        <ul>
            <li>大型重型货车</li>
            <li>半挂牵引车</li>
            <li>中型/轻型货车</li>
            <li>挂车</li>
        </ul>
        
        <p><b>主要功能：</b></p>
        <ul>
            <li>📷 自动识别车身照片上的车牌</li>
            <li>✏️ 编辑和格式化车牌号码</li>
            <li>🎨 生成标准车牌图像</li>
            <li>📋 批量处理功能</li>
        </ul>
        
        <p><b>湖南地区代码支持：</b></p>
        <p>湘 A-长沙 | 湘 B-株洲 | 湘 C-湘潭 | 湘 D-衡阳<br>
           湘 E-邵阳 | 湘 F-岳阳 | 湘 G-常德 | 湘 H-张家界<br>
           湘 J-益阳 | 湘 K-娄底 | 湘 L-郴州 | 湘 M-永州<br>
           湘 N-怀化 | 湘 U-湘西</p>
        
        <p style="color: #666; font-size: 12px;">© 2024 All Rights Reserved</p>
        """
        QMessageBox.about(self, '关于', about_text)


def main():
    if not PYQT_AVAILABLE:
        print("\n错误：PyQt5 未安装！")
        print("请运行以下命令安装依赖:")
        print("  pip install PyQt5")
        print("\n或者使用简化版本（仅文本界面）")
        sys.exit(1)
    
    app = QApplication(sys.argv)
    
    # 设置应用程序样式
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
