#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
湖南地区大型重型货车/半挂牵引车车牌识别与生成系统
Windows 桌面应用程序
"""

import sys
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QLineEdit, 
                             QTextEdit, QFileDialog, QMessageBox, QGroupBox,
                             QComboBox, QSpinBox, QCheckBox, QTabWidget,
                             QProgressBar, QStatusBar, QMenuBar, QMenu, QAction)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage, QFont, QIcon


class OCRWorker(QThread):
    """OCR 识别工作线程"""
    result_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path
    
    def run(self):
        try:
            # 这里集成 OCR 识别逻辑
            # 当前为示例实现，实际使用时可集成 PaddleOCR 或其他 OCR 服务
            plate_number = self.recognize_plate(self.image_path)
            self.result_ready.emit(plate_number)
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def recognize_plate(self, image_path):
        """
        车牌识别核心函数
        支持湖南地区大型货车车牌格式：
        - 普通车牌：湘 A·12345
        - 大型汽车：湘 A·12345（黄牌）
        - 新能源：湘 A·D12345
        - 挂车：湘 A·12345 挂
        """
        # TODO: 集成真实的 OCR 模型
        # 当前返回示例结果
        return "湘 A·12345"


class PlateGenerator:
    """车牌图像生成器"""
    
    # 湖南地区代码
    HUNAN_CODES = {
        '湘 A': '长沙', '湘 B': '株洲', '湘 C': '湘潭', '湘 D': '衡阳',
        '湘 E': '邵阳', '湘 F': '岳阳', '湘 G': '常德', '湘 H': '张家界',
        '湘 J': '益阳', '湘 K': '娄底', '湘 L': '郴州', '湘 M': '永州',
        '湘 N': '怀化', '湘 U': '湘西'
    }
    
    def __init__(self):
        self.font_path = self._find_font()
    
    def _find_font(self):
        """查找合适的中文字体"""
        font_paths = [
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
            '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/msyh.ttc',
        ]
        for path in font_paths:
            if os.path.exists(path):
                return path
        return None
    
    def generate_plate(self, plate_number, plate_type='yellow', output_path=None):
        """
        生成车牌图像
        
        Args:
            plate_number: 车牌号码
            plate_type: 车牌类型 ('yellow'-黄牌，'blue'-蓝牌，'green'-新能源)
            output_path: 输出路径
        
        Returns:
            PIL Image 对象
        """
        # 车牌尺寸标准（按比例）
        width, height = 440, 140
        
        # 颜色配置
        colors = {
            'yellow': ('#FDB913', '#000000'),  # 黄底黑字
            'blue': ('#00A0E9', '#FFFFFF'),    # 蓝底白字
            'green': ('#00CF56', '#000000'),   # 绿底黑字（新能源）
        }
        
        bg_color, text_color = colors.get(plate_type, colors['yellow'])
        
        # 创建图像
        img = Image.new('RGB', (width, height), color=bg_color)
        draw = ImageDraw.Draw(img)
        
        # 绘制边框
        border_width = 8
        draw.rectangle([0, 0, width-1, height-1], outline=text_color, width=border_width)
        
        # 添加车牌号文字
        try:
            if self.font_path:
                font = ImageFont.truetype(self.font_path, 72)
            else:
                font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # 计算文字位置（居中）
        bbox = draw.textbbox((0, 0), plate_number, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (width - text_width) // 2
        y = (height - text_height) // 2 - 5
        
        draw.text((x, y), plate_number, fill=text_color, font=font)
        
        # 保存或返回
        if output_path:
            img.save(output_path)
        
        return img


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.plate_generator = PlateGenerator()
        self.current_image = None
        self.recognized_plate = ""
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle('湖南货车车牌识别与生成系统')
        self.setGeometry(100, 100, 1200, 800)
        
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
        tab_widget.addTab(recognition_tab, '车牌识别')
        
        # 车牌编辑标签页
        edit_tab = self.create_edit_tab()
        tab_widget.addTab(edit_tab, '车牌编辑')
        
        # 车牌生成标签页
        generate_tab = self.create_generate_tab()
        tab_widget.addTab(generate_tab, '车牌生成')
        
        # 批量处理标签页
        batch_tab = self.create_batch_tab()
        tab_widget.addTab(batch_tab, '批量处理')
        
        main_layout.addWidget(tab_widget)
        
        # 状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage('就绪')
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.statusBar.addPermanentWidget(self.progress_bar)
        
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        open_action = QAction('打开图片', self)
        open_action.setShortcut('Ctrl+O')
        open_action.triggered.connect(self.open_image)
        file_menu.addAction(open_action)
        
        save_action = QAction('保存结果', self)
        save_action.setShortcut('Ctrl+S')
        save_action.triggered.connect(self.save_result)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('退出', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def create_recognition_tab(self):
        """创建车牌识别标签页"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # 左侧：图片显示区域
        left_group = QGroupBox('车身照片')
        left_layout = QVBoxLayout(left_group)
        
        self.image_label = QLabel('请加载车身照片')
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(600, 400)
        self.image_label.setStyleSheet('QLabel { background-color: #f0f0f0; border: 2px dashed #ccc; }')
        left_layout.addWidget(self.image_label)
        
        load_btn = QPushButton('加载图片')
        load_btn.clicked.connect(self.open_image)
        left_layout.addWidget(load_btn)
        
        recognize_btn = QPushButton('开始识别')
        recognize_btn.clicked.connect(self.start_recognition)
        recognize_btn.setStyleSheet('QPushButton { background-color: #4CAF50; color: white; font-size: 14px; padding: 10px; }')
        left_layout.addWidget(recognize_btn)
        
        layout.addWidget(left_group)
        
        # 右侧：识别结果
        right_group = QGroupBox('识别结果')
        right_layout = QVBoxLayout(right_group)
        
        right_layout.addWidget(QLabel('识别到的车牌号:'))
        
        self.plate_edit = QLineEdit()
        self.plate_edit.setFont(QFont('Arial', 16))
        self.plate_edit.setPlaceholderText('识别结果将显示在这里')
        right_layout.addWidget(self.plate_edit)
        
        right_layout.addWidget(QLabel('车辆类型:'))
        
        self.vehicle_type_combo = QComboBox()
        self.vehicle_type_combo.addItems([
            '大型重型货车',
            '半挂牵引车',
            '中型货车',
            '轻型货车',
            '其他'
        ])
        right_layout.addWidget(self.vehicle_type_combo)
        
        right_layout.addWidget(QLabel('车牌颜色:'))
        
        self.plate_color_combo = QComboBox()
        self.plate_color_combo.addItems(['黄色', '蓝色', '绿色', '黑色'])
        right_layout.addWidget(self.plate_color_combo)
        
        confirm_btn = QPushButton('确认结果')
        confirm_btn.clicked.connect(self.confirm_recognition)
        right_layout.addWidget(confirm_btn)
        
        copy_btn = QPushButton('复制到剪贴板')
        copy_btn.clicked.connect(self.copy_to_clipboard)
        right_layout.addWidget(copy_btn)
        
        right_layout.addStretch()
        
        layout.addWidget(right_group)
        
        return widget
    
    def create_edit_tab(self):
        """创建车牌编辑标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        edit_group = QGroupBox('车牌编辑')
        edit_layout = QVBoxLayout(edit_group)
        
        edit_layout.addWidget(QLabel('车牌号码:'))
        
        self.edit_plate_edit = QLineEdit()
        self.edit_plate_edit.setFont(QFont('Arial', 18))
        self.edit_plate_edit.setPlaceholderText('输入或粘贴车牌号码')
        edit_layout.addWidget(self.edit_plate_edit)
        
        # 湖南地区选择
        edit_layout.addWidget(QLabel('地区代码:'))
        
        region_layout = QHBoxLayout()
        self.region_combo = QComboBox()
        self.region_combo.addItems(list(PlateGenerator.HUNAN_CODES.keys()))
        self.region_combo.setCurrentText('湘 A')
        region_layout.addWidget(self.region_combo)
        
        insert_region_btn = QPushButton('插入地区代码')
        insert_region_btn.clicked.connect(self.insert_region_code)
        region_layout.addWidget(insert_region_btn)
        region_layout.addStretch()
        
        edit_layout.addLayout(region_layout)
        
        # 快速编辑按钮
        btn_layout = QHBoxLayout()
        
        add_trailer_btn = QPushButton('添加"挂"字')
        add_trailer_btn.clicked.connect(lambda: self.append_text('挂'))
        btn_layout.addWidget(add_trailer_btn)
        
        remove_space_btn = QPushButton('移除空格')
        remove_space_btn.clicked.connect(self.remove_spaces)
        btn_layout.addWidget(remove_space_btn)
        
        format_standard_btn = QPushButton('标准格式化')
        format_standard_btn.clicked.connect(self.format_plate)
        btn_layout.addWidget(format_standard_btn)
        
        btn_layout.addStretch()
        edit_layout.addLayout(btn_layout)
        
        # 预览区域
        edit_layout.addWidget(QLabel('预览:'))
        
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(440, 140)
        self.preview_label.setStyleSheet('QLabel { background-color: #f0f0f0; border: 1px solid #ccc; }')
        edit_layout.addWidget(self.preview_label)
        
        preview_btn = QPushButton('生成预览')
        preview_btn.clicked.connect(self.generate_preview)
        edit_layout.addWidget(preview_btn)
        
        save_preview_btn = QPushButton('保存预览图')
        save_preview_btn.clicked.connect(self.save_preview)
        edit_layout.addWidget(save_preview_btn)
        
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
        gen_layout.addWidget(QLabel('车牌号码:'))
        
        self.gen_plate_edit = QLineEdit()
        self.gen_plate_edit.setFont(QFont('Arial', 18))
        self.gen_plate_edit.setPlaceholderText('例如：湘 A·12345')
        gen_layout.addWidget(self.gen_plate_edit)
        
        # 车牌类型
        gen_layout.addWidget(QLabel('车牌类型:'))
        
        type_layout = QHBoxLayout()
        self.gen_type_combo = QComboBox()
        self.gen_type_combo.addItems([
            '黄色 - 大型汽车',
            '蓝色 - 小型汽车',
            '绿色 - 新能源汽车',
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
        
        generate_btn = QPushButton('生成车牌')
        generate_btn.clicked.connect(self.generate_plate_image)
        generate_btn.setStyleSheet('QPushButton { background-color: #2196F3; color: white; font-size: 14px; padding: 10px; }')
        gen_btn_layout.addWidget(generate_btn)
        
        save_btn = QPushButton('保存图片')
        save_btn.clicked.connect(self.save_generated_plate)
        gen_btn_layout.addWidget(save_btn)
        
        open_folder_btn = QPushButton('打开保存文件夹')
        open_folder_btn.clicked.connect(self.open_save_folder)
        gen_btn_layout.addWidget(open_folder_btn)
        
        gen_btn_layout.addStretch()
        gen_layout.addLayout(gen_btn_layout)
        
        # 生成结果预览
        gen_layout.addWidget(QLabel('生成结果:'))
        
        self.gen_preview_label = QLabel()
        self.gen_preview_label.setAlignment(Qt.AlignCenter)
        self.gen_preview_label.setMinimumSize(440, 140)
        self.gen_preview_label.setStyleSheet('QLabel { background-color: #f0f0f0; border: 1px solid #ccc; }')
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
        
        batch_layout.addWidget(QLabel('批量识别车身照片中的车牌:'))
        
        # 文件列表
        self.file_list = QTextEdit()
        self.file_list.setPlaceholderText('拖拽文件或点击"添加文件"按钮')
        self.file_list.setMaximumHeight(200)
        batch_layout.addWidget(self.file_list)
        
        # 操作按钮
        btn_layout = QHBoxLayout()
        
        add_files_btn = QPushButton('添加文件')
        add_files_btn.clicked.connect(self.add_batch_files)
        btn_layout.addWidget(add_files_btn)
        
        clear_files_btn = QPushButton('清空列表')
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
        
        start_batch_btn = QPushButton('开始批量处理')
        start_batch_btn.clicked.connect(self.start_batch_processing)
        start_batch_btn.setStyleSheet('QPushButton { background-color: #4CAF50; color: white; font-size: 14px; padding: 10px; }')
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
            self.current_image = cv2.imread(file_path)
            self.display_image(self.current_image, self.image_label)
            self.statusBar.showMessage(f'已加载：{file_path}')
    
    def display_image(self, image, label):
        """在标签上显示图像"""
        if image is None:
            return
        
        # 转换 OpenCV BGR 到 RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        # 缩放以适应标签
        scaled_pixmap = pixmap.scaled(label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        label.setPixmap(scaled_pixmap)
    
    def start_recognition(self):
        """开始 OCR 识别"""
        if self.current_image is None:
            QMessageBox.warning(self, '警告', '请先加载车身照片！')
            return
        
        # 保存临时文件用于 OCR
        temp_path = 'temp_ocr_image.jpg'
        cv2.imwrite(temp_path, self.current_image)
        
        # 启动 OCR 线程
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 无限进度
        self.statusBar.showMessage('正在识别车牌...')
        
        self.ocr_worker = OCRWorker(temp_path)
        self.ocr_worker.result_ready.connect(self.on_recognition_complete)
        self.ocr_worker.error_occurred.connect(self.on_recognition_error)
        self.ocr_worker.start()
    
    def on_recognition_complete(self, plate_number):
        """识别完成回调"""
        self.progress_bar.setVisible(False)
        self.plate_edit.setText(plate_number)
        self.recognized_plate = plate_number
        self.statusBar.showMessage(f'识别完成：{plate_number}')
        
        # 清理临时文件
        if os.path.exists('temp_ocr_image.jpg'):
            os.remove('temp_ocr_image.jpg')
    
    def on_recognition_error(self, error_msg):
        """识别错误回调"""
        self.progress_bar.setVisible(False)
        QMessageBox.critical(self, '错误', f'识别失败：{error_msg}')
        self.statusBar.showMessage('识别失败')
    
    def confirm_recognition(self):
        """确认识别结果"""
        plate = self.plate_edit.text().strip()
        if not plate:
            QMessageBox.warning(self, '警告', '车牌号为空！')
            return
        
        vehicle_type = self.vehicle_type_combo.currentText()
        plate_color = self.plate_color_combo.currentText()
        
        msg = f"确认信息:\n\n车牌号：{plate}\n车辆类型：{vehicle_type}\n车牌颜色：{plate_color}"
        reply = QMessageBox.question(self, '确认', msg, 
                                     QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.statusBar.showMessage(f'已确认：{plate}')
            # 自动切换到编辑标签页
            self.centralWidget().layout().itemAt(0).widget().setCurrentIndex(1)
    
    def copy_to_clipboard(self):
        """复制到剪贴板"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.plate_edit.text())
        self.statusBar.showMessage('已复制到剪贴板')
    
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
        
        # 简单的格式化逻辑
        if len(text) >= 2 and text[0] == '湘' and len(text) > 2:
            # 插入分隔符
            formatted = text[:2] + '·' + text[2:]
            self.edit_plate_edit.setText(formatted)
    
    def generate_preview(self):
        """生成预览图"""
        plate_number = self.edit_plate_edit.text().strip()
        if not plate_number:
            QMessageBox.warning(self, '警告', '请输入车牌号码！')
            return
        
        # 确定车牌类型
        color_map = {'黄色': 'yellow', '蓝色': 'blue', '绿色': 'green'}
        plate_type = color_map.get(self.plate_color_combo.currentText(), 'yellow')
        
        # 生成预览
        img = self.plate_generator.generate_plate(plate_number, plate_type)
        
        # 转换为 QPixmap 显示
        img.save('temp_preview.png')
        pixmap = QPixmap('temp_preview.png')
        scaled_pixmap = pixmap.scaled(self.preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview_label.setPixmap(scaled_pixmap)
        
        self.statusBar.showMessage('预览已生成')
    
    def save_preview(self):
        """保存预览图"""
        if self.preview_label.pixmap() is None:
            QMessageBox.warning(self, '警告', '先生成预览！')
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, '保存预览图', 'plate_preview.png',
            'PNG Files (*.png);;JPEG Files (*.jpg)'
        )
        
        if file_path:
            self.preview_label.pixmap().save(file_path)
            self.statusBar.showMessage(f'已保存：{file_path}')
    
    def generate_plate_image(self):
        """生成车牌图像"""
        plate_number = self.gen_plate_edit.text().strip()
        if not plate_number:
            QMessageBox.warning(self, '警告', '请输入车牌号码！')
            return
        
        # 获取参数
        type_map = {
            '黄色 - 大型汽车': 'yellow',
            '蓝色 - 小型汽车': 'blue',
            '绿色 - 新能源汽车': 'green',
            '黑色 - 使馆/领馆': 'black'
        }
        plate_type = type_map.get(self.gen_type_combo.currentText(), 'yellow')
        
        width = self.width_spin.value()
        height = self.height_spin.value()
        
        # 生成
        img = self.plate_generator.generate_plate(plate_number, plate_type)
        
        # 调整尺寸
        img = img.resize((width, height), Image.Resampling.LANCZOS)
        
        # 显示
        img.save('temp_generated.png')
        pixmap = QPixmap('temp_generated.png')
        scaled_pixmap = pixmap.scaled(self.gen_preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.gen_preview_label.setPixmap(scaled_pixmap)
        
        self.statusBar.showMessage('车牌已生成')
    
    def save_generated_plate(self):
        """保存生成的车牌"""
        if self.gen_preview_label.pixmap() is None:
            QMessageBox.warning(self, '警告', '先生成车牌！')
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, '保存车牌', 'generated_plate.png',
            'PNG Files (*.png);;JPEG Files (*.jpg)'
        )
        
        if file_path:
            self.gen_preview_label.pixmap().save(file_path)
            self.statusBar.showMessage(f'已保存：{file_path}')
    
    def open_save_folder(self):
        """打开保存文件夹"""
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.getcwd()))
    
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
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        self.batch_progress.setRange(0, len(files))
        self.batch_progress.setValue(0)
        self.statusBar.showMessage(f'开始批量处理 {len(files)} 个文件...')
        
        # 简化处理：仅模拟
        for i, file_path in enumerate(files):
            if os.path.exists(file_path):
                # 这里执行实际的批量处理逻辑
                self.batch_progress.setValue(i + 1)
        
        self.statusBar.showMessage('批量处理完成！')
        QMessageBox.information(self, '完成', f'已处理 {len(files)} 个文件')
    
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
            
            self.statusBar.showMessage(f'结果已保存：{file_path}')
    
    def show_about(self):
        """显示关于对话框"""
        about_text = """
        <h2>湖南货车车牌识别与生成系统</h2>
        <p>版本：1.0.0</p>
        <p>专为湖南地区大型重型货车、半挂牵引车设计</p>
        <p>功能：</p>
        <ul>
            <li>自动识别车身照片上的车牌</li>
            <li>编辑和格式化车牌号码</li>
            <li>生成标准车牌图像</li>
            <li>批量处理功能</li>
        </ul>
        <p>© 2024 All Rights Reserved</p>
        """
        QMessageBox.about(self, '关于', about_text)


def main():
    app = QApplication(sys.argv)
    
    # 设置应用程序样式
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
