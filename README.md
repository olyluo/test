# 湖南货车车牌识别与生成系统

## 项目简介

这是一个专为**湖南地区大型重型货车、半挂牵引车**设计的 Windows 桌面应用程序，提供以下核心功能：

- 📷 **自动识别**车身照片上的车牌
- ✏️ **编辑**和格式化车牌号码
- 🎨 **生成**标准车牌图像
- 📋 **批量处理**多张图片

## 系统要求

- Windows 7/8/10/11
- Python 3.8+
- PyQt5

## 安装步骤

### 方法一：使用简化版（推荐初次使用）

```bash
# 1. 安装依赖
pip install PyQt5

# 2. 运行程序
python hunan_plate_simple.py
```

### 方法二：完整版（需要 OCR 功能）

```bash
# 1. 安装所有依赖
pip install PyQt5 opencv-python-headless numpy pillow paddlepaddle paddleocr

# 2. 运行程序
python hunan_plate_system.py
```

## 功能说明

### 1. 车牌识别

- 支持加载 JPG、PNG、BMP 等格式的车身照片
- 自动识别车牌号码（需集成 OCR 引擎）
- 识别结果可手动编辑确认
- 支持车辆类型选择（大型重型货车、半挂牵引车等）
- 支持车牌颜色选择（黄牌、蓝牌、绿牌）

### 2. 车牌编辑

- 支持湖南所有地区代码快速插入：
  - 湘 A - 长沙
  - 湘 B - 株洲
  - 湘 C - 湘潭
  - 湘 D - 衡阳
  - 湘 E - 邵阳
  - 湘 F - 岳阳
  - 湘 G - 常德
  - 湘 H - 张家界
  - 湘 J - 益阳
  - 湘 K - 娄底
  - 湘 L - 郴州
  - 湘 M - 永州
  - 湘 N - 怀化
  - 湘 U - 湘西

- 快速编辑功能：
  - 添加"挂"字（挂车专用）
  - 移除空格
  - 标准格式化（自动添加分隔符·）

### 3. 车牌生成

- 支持多种车牌类型：
  - 黄色 - 大型汽车（货车、半挂车）
  - 蓝色 - 小型汽车
  - 绿色 - 新能源小型汽车（渐变绿牌）
  - **黄绿渐变 - 新能源大型汽车（电车）** ⭐ 新增
  - 黑色 - 使馆/领馆车辆

- 自定义尺寸设置
- 实时预览
- 保存为 PNG/JPG 格式

### 4. 批量处理

- 批量导入多张车身照片
- 自动识别并保存结果
- 自定义输出目录
- 进度显示

## 使用说明

### 快速开始

1. **车牌识别与编辑**（⭐ 新增增强功能）
   - 点击"📷 车牌识别"标签页
   - 点击"📂 加载图片"选择车身照片
   - 点击"🔍 开始识别"进行 OCR 识别
   - **直接在编辑框中修改识别结果**
   - 使用快速编辑工具栏：
     - ➕ 挂：快速添加"挂"字（半挂车专用）
     - 📝 格式化：自动添加分隔符·
     - 🗑️ 清空：清空编辑框
   - **实时预览**：编辑时自动显示车牌效果
   - 选择车辆类型和车牌颜色
   - **🎨 直接生成图片**：一键生成并跳转到生成标签页

2. **精细编辑车牌**
   - 切换到"✏️ 车牌编辑"标签页
   - 输入或粘贴车牌号码
   - 使用地区代码快速插入
   - 点击"👁️ 生成预览"查看效果
   - 保存预览图

3. **生成车牌**
   - 切换到"车牌生成"标签页
   - 输入车牌号码
   - 选择车牌类型
   - 点击"🎨 生成车牌"
   - 点击"💾 保存图片"导出

## OCR 集成指南

当前版本为演示模式，如需完整的 OCR 识别功能，请按以下步骤集成 PaddleOCR：

### 安装 PaddleOCR

```bash
pip install paddlepaddle paddleocr
```

### 代码集成示例

在 `hunan_plate_system.py` 中的 `OCRWorker` 类中添加真实 OCR 逻辑：

```python
from paddleocr import PaddleOCR

class OCRWorker(QThread):
    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path
        self.ocr = PaddleOCR(use_angle_cls=True, lang='ch')
    
    def run(self):
        try:
            result = self.ocr.ocr(self.image_path, cls=True)
            plate_number = self.parse_result(result)
            self.result_ready.emit(plate_number)
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def parse_result(self, result):
        # 解析 OCR 结果，提取车牌号
        # 实现车牌号过滤和验证逻辑
        pass
```

## 打包为 Windows 可执行文件

使用 PyInstaller 将程序打包为独立的 .exe 文件：

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包程序
pyinstaller --onefile --windowed --name="湖南车牌识别系统" hunan_plate_simple.py

# 生成的 exe 文件在 dist 目录中
```

### 高级打包选项

```bash
pyinstaller --onefile --windowed \
  --name="湖南车牌识别系统" \
  --icon=app_icon.ico \
  --add-data "resources;resources" \
  hunan_plate_simple.py
```

## 项目结构

```
/workspace/
├── README.md                 # 项目说明文档
├── hunan_plate_simple.py     # 简化版主程序
├── hunan_plate_system.py     # 完整版主程序
└── build_extras/             # 打包相关资源（可选）
    ├── app_icon.ico          # 应用图标
    └── resources/            # 其他资源文件
```

## 常见问题

### Q: 识别准确率不高怎么办？

A: 
1. 确保车身照片清晰，车牌区域无遮挡
2. 调整拍摄角度，避免反光
3. 集成更专业的 OCR 模型
4. 手动校对识别结果

### Q: 如何支持更多地区？

A: 在 `PlateGenerator.HUNAN_CODES` 字典中添加其他地区代码即可。

### Q: 程序运行时出现乱码？

A: 确保系统安装了中文字体，或在代码中指定正确的字体路径。

## 技术栈

- **GUI 框架**: PyQt5
- **图像处理**: OpenCV, PIL/Pillow
- **OCR 引擎**: PaddleOCR (可选)
- **打包工具**: PyInstaller

## 更新日志

### v1.2.0 (2024) ⭐ 最新版本
- **新增识别结果直接编辑功能**：在识别标签页可直接编辑识别到的车牌号
- **实时预览**：编辑车牌号时自动更新预览效果
- **快速生成**：一键从识别结果生成车牌图片，自动跳转到生成标签页
- **增强编辑工具栏**：添加"挂"字、格式化、清空等快捷操作
- 新增黄绿渐变车牌类型（新能源大型汽车/电车）
- 优化车牌颜色选项，区分新能源小型和大型汽车
- 支持湖南全境地区代码
- 基础 OCR 识别框架
- 车牌编辑和生成功能
- 批量处理支持

### v1.1.0 (2024)
- 新增黄绿渐变车牌类型（新能源大型汽车/电车）
- 优化车牌颜色选项，区分新能源小型和大型汽车
- 支持湖南全境地区代码
- 基础 OCR 识别框架
- 车牌编辑和生成功能
- 批量处理支持

### v1.0.0 (2024)
- 初始版本发布
- 支持湖南全境地区代码
- 基础 OCR 识别框架
- 车牌编辑和生成功能
- 批量处理支持

## 许可证

本项目仅供学习和研究使用。

---

**注意**: 本软件仅供合法用途，请勿用于非法目的。使用本软件产生的任何后果由使用者自行承担。
