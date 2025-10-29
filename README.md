# Document Parser Service

基于多解析器架构的智能文档解析服务，支持从URL下载文件并返回结构化解析结果。

## 🚀 特性

- ✅ **多格式支持**: PDF、Word、Excel、PowerPoint、CSV、图片、音视频、网页、文本/代码文件等
- ✅ **多解析器架构**: 
  - PyPDF（轻量级PDF）
  - MinerU v1.3.12（高级OCR，智能布局分析，支持多种文档格式）
  - WhisperX（增强版Whisper，支持时间戳对齐和说话人分离）
  - Office文档解析器（DOCX、XLSX、PPTX）
  - Crawl4AI v0.7.4（网页内容解析，LLM优化输出）
  - TextIn（合合信息API，全格式支持）
  - PlainText（通用文本/代码解析器）
  - VibeVoice（微软TTS文本转语音，支持中英文多说话人）
- ✅ **智能URL识别**: 自动区分网页链接和文件下载链接，选择合适的解析器
- ✅ **智能回退机制**: 解析失败或内容为空时自动尝试备选解析器
- ✅ **智能内容检测**: 自动识别空内容或纯图片文档，继续尝试下一个解析器
- ✅ **智能编码修复**: 自动修复中文PDF乱码问题，支持多种字符编码
- ✅ **音视频转录**: 支持MP3/WAV/MP4等格式的语音识别
- ✅ **说话人分离**: 自动识别不同说话人并分段显示
- ✅ **图片OCR**: 支持PNG、JPG、JPEG、GIF、BMP等图片文字识别
- ✅ **代码分析**: 自动识别编程语言，提取函数、类、导入语句
- ✅ **文本转语音**: VibeVoice TTS支持生成长达90分钟的自然语音
- ✅ **多说话人语音**: 支持4种不同说话人声音，中英文双语
- ✅ **格式化输出**: 结构化的JSON响应格式，统一的Markdown输出
- ✅ **RESTful API**: 标准化的HTTP接口
- ✅ **异步处理**: 高性能并发处理
- ✅ **自动清理**: 解析完成后自动清理临时文件
- ✅ **Docker支持**: 容器化部署

## 📋 支持的文件格式

### 文档格式
| 格式 | 扩展名 | 支持的解析器 | 特性 |
|------|--------|--------------|------|
| PDF | .pdf | PyPDF, MinerU, TextIn | 文本提取、OCR、表格识别、中文编码修复 |
| Word | .doc, .docx | DOCX, MinerU, TextIn | 文本、表格、元数据提取 |
| Excel | .xls, .xlsx, .csv | Excel, TextIn | 多工作表、统计分析、自动编码检测 |
| PowerPoint | .ppt, .pptx | PPTX, MinerU, TextIn | 幻灯片提取、演讲备注 |

### 文本和代码格式
| 格式 | 扩展名 | 支持的解析器 | 特性 |
|------|--------|--------------|------|
| 纯文本 | .txt, .log, .lst, .out, .err | PlainText | 自动编码检测、行数统计 |
| Markdown | .md, .markdown | PlainText | 标题提取、格式保留 |
| 源代码 | .py, .js, .java, .cpp, .go, .rs | PlainText | 语法高亮、结构分析、导入提取 |
| 配置文件 | .json, .yaml, .xml, .ini, .env | PlainText | 格式化显示、语法高亮 |
| 网页文件 | .html, .css, .scss | PlainText | 标签识别、样式提取 |
| 脚本文件 | .sh, .bash, .ps1, .bat | PlainText | 命令识别、注释提取 |
| 无扩展名 | README, LICENSE, Makefile, Dockerfile | PlainText | 智能类型检测 |

### 图片格式（OCR支持）
| 格式 | 扩展名 | 支持的解析器 | 特性 |
|------|--------|--------------|------|
| PNG | .png | MinerU, TextIn | OCR文字识别、版式分析 |
| JPG/JPEG | .jpg, .jpeg | MinerU, TextIn | OCR文字识别、版式分析 |
| GIF | .gif | MinerU, TextIn | OCR文字识别 |
| BMP | .bmp | MinerU, TextIn | OCR文字识别 |

### 音视频格式
| 格式 | 扩展名 | 支持的解析器 | 特性 |
|------|--------|--------------|------|
| 音频 | .mp3, .wav, .m4a, .flac, .ogg | WhisperX | 语音识别、说话人分离、时间戳对齐 |
| 视频 | .mp4, .avi, .mkv, .mov, .wmv | WhisperX | 音轨提取、字幕生成 |

### TTS（文本转语音）
| 功能 | 支持语言 | 支持的解析器 | 特性 |
|------|---------|--------------|------|
| 文本转语音 | 中文、英文 | VibeVoice | 最长90分钟语音生成、4种说话人声音、自然语音合成 |

### 网页格式
| 格式 | URL类型 | 支持的解析器 | 特性 |
|------|---------|--------------|------|
| 网页 | http/https | Crawl4AI | 智能内容提取、Markdown转换、表格识别、LLM优化 |

## 🛠️ 快速开始

### 1. 环境要求

- Python 3.11+
- 4GB+ RAM（推荐8GB）
- 可选：GPU支持（用于WhisperX加速）

### 2. 安装

```bash
# 克隆项目
git clone https://github.com/your-username/document-parser.git
cd document-parser

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 安装可选依赖（根据需要）
pip install -r requirements-mineru.txt  # MinerU支持
pip install -r requirements-whisperx.txt  # 音视频转录支持

# 安装VibeVoice TTS（文本转语音）
./setup_vibevoice.sh  # 自动安装脚本
# 或手动安装：
git clone https://github.com/microsoft/VibeVoice.git ~/vibevoice_workspace/VibeVoice
cd ~/vibevoice_workspace/VibeVoice
pip install -e .
```

### 3. 配置

```bash
# 复制配置文件
cp .env.example .env

# 编辑配置文件
vim .env
```

#### 基础配置
```bash
# 临时文件目录
PARSER_TEMP_DIR=/tmp/parser
# 最大文件大小（100MB）
MAX_FILE_SIZE=104857600
# 下载超时（60秒）
DOWNLOAD_TIMEOUT=60
# 解析超时（300秒）
PARSE_TIMEOUT=300
```

#### MinerU配置（高级OCR）
```bash
# 模型存储路径
MODEL_PATH=/tmp/models
# 解析方法：auto, ocr, txt
PARSE_METHOD=auto
# 自动为图片启用OCR（推荐）
MINERU_AUTO_OCR_IMAGES=true
```

#### WhisperX配置（音视频转录）
```bash
# Hugging Face Token（用于说话人分离）
# 获取地址：https://huggingface.co/settings/tokens
HF_TOKEN=your_hf_token
# Whisper模型大小：tiny/base/small/medium/large
WHISPER_MODEL=base
# 设备：cpu/cuda
WHISPER_DEVICE=cpu
```

#### TextIn API配置（可选）
```bash
# 合合信息API（全格式支持）
# 申请地址：https://www.textin.com/
TEXTIN_APP_ID=your_app_id
TEXTIN_SECRET_CODE=your_secret_code
```

#### VibeVoice TTS配置（文本转语音）
```bash
# VibeVoice模型路径（自动下载）
VIBEVOICE_MODEL_PATH=microsoft/VibeVoice-1.5B
# 音频输出目录
VIBEVOICE_OUTPUT_DIR=/tmp/vibevoice_output
# 语音样本目录
VIBEVOICE_VOICES_DIR=~/vibevoice_workspace/VibeVoice/demo/voices
```

#### 支持的文件类型配置
```bash
# 逗号分隔的文件扩展名列表
SUPPORTED_EXTENSIONS=.pdf,.doc,.docx,.xls,.xlsx,.csv,.ppt,.pptx,.png,.jpg,.jpeg,.gif,.bmp,.mp3,.wav,.m4a,.mp4,.avi,.mkv,.mov,.html,.htm,.txt,.md,.py,.js,.java,.cpp,.go,.rs
```

#### 模型下载地址

[parser-model](https://cdn.xiaoduoai.com/gpt/model-cloud/parser.tar.gz)


### 4. 启动服务

```bash
# 开发模式
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 生产模式
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 5. Docker部署

```bash
# 构建镜像
docker build -t document-parser .

# 运行容器
docker run -d \
  --name parser \
  -p 8000:8000 \
  -v /tmp/parser:/tmp/parser \
  -e HF_TOKEN=your_token \
  -e TEXTIN_APP_ID=your_app_id \
  -e TEXTIN_SECRET_CODE=your_secret \
  document-parser
```

## 📡 API使用

### 基础解析接口

```bash
# 解析文档
curl -X POST "http://localhost:8000/api/docs/v1/parse/" \
  -H "Content-Type: application/json" \
  -d '{
    "file_url": "https://example.com/document.pdf",
    "parser_type": "auto"
  }'

# 解析代码文件
curl -X POST "http://localhost:8000/api/docs/v1/parse/" \
  -H "Content-Type: application/json" \
  -d '{
    "file_url": "https://github.com/user/repo/blob/main/script.py",
    "parser_type": "plaintext"
  }'
```

### Pipeline接口（智能回退机制）

```bash
# 使用pipeline解析（自动回退）
curl -X POST "http://localhost:8000/api/docs/v1/parser/pipeline/" \
  -H "Content-Type: application/json" \
  -d '{
    "file_url": "https://example.com/document.pdf"
  }'
```

Pipeline智能回退机制：
- **文本/代码文件**: PlainText → MinerU
- **PDF文档**: PyPDF → MinerU → TextIn
- **Office文档**: 原生解析器 → MinerU → TextIn
- **图片文件**: MinerU（自动OCR）→ TextIn
- **音视频**: WhisperX（独占）
- **网页**: Crawl4AI（独占）

**智能内容检测**：Pipeline会自动检测解析结果，如果发现：
- 解析内容为空（无文本内容）
- 仅包含图片而无文本
- 解析失败或超时

系统将自动尝试下一个解析器，直到获取有效内容或所有解析器都尝试完毕。

### 文本转语音（TTS）接口

```bash
# 生成语音
curl -X POST "http://localhost:8000/api/docs/v1/tts/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is VibeVoice speaking.",
    "speaker_id": 0,
    "language": "en",
    "output_format": "wav",
    "return_base64": false
  }' \
  --output speech.wav

# 生成中文语音
curl -X POST "http://localhost:8000/api/docs/v1/tts/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "你好，这是VibeVoice文本转语音测试。",
    "speaker_id": 1,
    "language": "zh",
    "return_base64": true
  }'

# 获取可用说话人
curl "http://localhost:8000/api/docs/v1/tts/speakers"

# 获取支持的语言
curl "http://localhost:8000/api/docs/v1/tts/languages"

# 检查TTS服务状态
curl "http://localhost:8000/api/docs/v1/tts/status"
```

TTS参数说明：
- **speaker_id**: 0-3（4种不同的说话人声音）
- **language**: "en"（英文）或 "zh"（中文）
- **output_format**: "wav" 或 "mp3"
- **speed**: 0.5-2.0（语速调节）
- **temperature**: 0.1-1.0（生成随机性）
- **cfg_scale**: 0.5-3.0（CFG引导强度）
- **return_base64**: true返回base64编码，false返回二进制文件

### 获取支持的格式

```bash
# 获取所有支持的格式（按解析器分组）
curl "http://localhost:8000/api/docs/v1/formats/supported-formats"

# 获取所有支持的文件扩展名
curl "http://localhost:8000/api/docs/v1/formats/supported-extensions"

# 获取可用的解析器
curl "http://localhost:8000/api/docs/v1/formats/available-parsers"
```

### API响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "document_metadata": {
      "title": "文档标题",
      "author": "作者",
      "file_type": "PDF",
      "file_size": 1024000,
      "total_pages": 10,
      "parser_used": "MinerU",
      "language": "Python",  // 代码文件会显示语言
      "custom_metadata": {
        "line_count": 200,   // 文本文件行数
        "encoding": "utf-8",  // 检测到的编码
        "imports": [...],     // 代码文件的导入
        "functions": [...],   // 定义的函数
        "classes": [...]      // 定义的类
      }
    },
    "pages": [
      {
        "page_number": 1,
        "raw_text": "页面文本内容",
        "headings": ["标题1", "标题2"],
        "paragraphs": ["段落1", "段落2"],
        "tables": [...],
        "images": [...],
        "markdown_content": "# Page 1\n..."
      }
    ],
    "markdown_content": "# 完整文档的Markdown内容\n...",
    "total_words": 5000,
    "total_characters": 10000
  }
}
```

## 🔧 解析器详细说明

### PlainText（新增）
- 通用文本/代码解析器
- 支持：所有文本格式、源代码、配置文件
- 特性：
  - 自动编码检测（UTF-8、GBK、GB2312、Big5等）
  - 代码结构分析（函数、类、导入提取）
  - 语言自动识别和语法高亮
  - MIME类型检测
  - 支持无扩展名文件（README、Makefile等）
- 优势：快速、轻量、无外部依赖

### PyPDF
- 轻量级PDF解析器
- 适合：文本型PDF
- 特性：快速、低资源消耗、中文编码修复

### MinerU
- 高级文档解析器
- 支持：PDF、DOC、DOCX、PPT、PPTX、PNG、JPG、JPEG、GIF、BMP
- 特性：
  - 智能OCR（自动为图片启用）
  - 版式分析
  - 表格识别
  - 公式识别
- 优势：处理扫描件、复杂版式

### WhisperX
- 音视频转录引擎
- 支持：MP3、WAV、M4A、MP4、AVI、MKV等
- 特性：高精度识别、说话人分离、时间戳对齐
- 模型选择：tiny（39M）、base（74M）、small（244M）、medium（769M）、large（1550M）

### TextIn（合合信息）
- 商业API服务
- 支持：几乎所有文档格式
- 特性：高精度OCR、多语言支持、表格识别
- 注意：需要API配额，建议作为备选

### Crawl4AI
- 网页内容提取器
- 支持：HTTP/HTTPS网页
- 特性：智能提取、Markdown转换、LLM优化输出
- 适用：新闻、博客、文档页面

## 🎯 选择合适的解析器

| 场景 | 推荐解析器 | 原因 |
|------|------------|------|
| 源代码文件 | PlainText | 代码结构分析、语法高亮 |
| 配置文件 | PlainText | 格式保留、编码检测 |
| 日志文件 | PlainText | 快速处理大文件 |
| 文本型PDF | PyPDF | 快速、资源消耗低 |
| 扫描版PDF | MinerU | OCR能力强 |
| Office文档 | 原生解析器 | 格式保持最好 |
| 音视频转录 | WhisperX | 支持说话人分离 |
| 网页内容 | Crawl4AI | 智能提取 |
| 图片OCR | MinerU | 自动OCR、版式分析 |
| 未知格式 | Pipeline接口 | 自动选择和回退 |

## 🎯 VibeVoice TTS使用示例

### Python示例

```python
import requests
import base64

# TTS API地址
api_url = "http://localhost:8000/api/docs/v1/tts/generate"

# 生成英文语音
response = requests.post(api_url, json={
    "text": "Hello! This is VibeVoice, Microsoft's text-to-speech system.",
    "speaker_id": 0,
    "language": "en",
    "output_format": "wav",
    "return_base64": False
})

# 保存音频文件
with open("output_en.wav", "wb") as f:
    f.write(response.content)

# 生成中文语音（返回base64）
response = requests.post(api_url, json={
    "text": "大家好，我是VibeVoice语音合成系统。",
    "speaker_id": 1,
    "language": "zh",
    "return_base64": True
})

if response.status_code == 200:
    data = response.json()
    audio_base64 = data["data"]["audio_data"]
    audio_bytes = base64.b64decode(audio_base64)
    
    with open("output_zh.wav", "wb") as f:
        f.write(audio_bytes)
```

### 多说话人对话示例

```python
# 生成对话
dialogue = [
    {"speaker": 0, "text": "Hey, have you tried the new TTS system?", "lang": "en"},
    {"speaker": 1, "text": "Yes! It sounds really natural.", "lang": "en"},
    {"speaker": 2, "text": "我觉得中文效果也很好。", "lang": "zh"},
    {"speaker": 3, "text": "确实，语音很自然。", "lang": "zh"}
]

for i, line in enumerate(dialogue):
    response = requests.post(api_url, json={
        "text": line["text"],
        "speaker_id": line["speaker"],
        "language": line["lang"],
        "output_format": "wav"
    })
    
    with open(f"dialogue_{i}.wav", "wb") as f:
        f.write(response.content)
```

### 性能说明

- **首次加载**: 需要下载模型（约3GB），耗时较长
- **生成速度**: 
  - GPU (RTX 3060): RTF ~0.5x（2倍实时速度）
  - CPU (M1/M2): RTF ~2-3x（比实时慢2-3倍）
- **内存需求**: 约4-6GB RAM
- **最大时长**: 单次可生成90分钟语音

## 📊 性能优化建议

1. **文本文件处理**
   - PlainText解析器支持50MB以内文件
   - 自动检测编码，无需预处理
   - 代码文件会提取结构信息

2. **合理选择Whisper模型**
   - tiny/base：快速，适合实时场景
   - small/medium：平衡速度和精度
   - large：最高精度，需要GPU

3. **使用GPU加速**
   ```bash
   WHISPER_DEVICE=cuda  # 需要NVIDIA GPU
   ```

4. **调整超时设置**
   ```bash
   DOWNLOAD_TIMEOUT=120  # 大文件下载
   PARSE_TIMEOUT=600     # 复杂文档解析
   ```

5. **配置清理策略**
   ```bash
   CLEANUP_AFTER_SECONDS=0  # 立即清理，节省磁盘
   ```

6. **VibeVoice TTS优化**
   - 使用GPU显著提升生成速度
   - 预加载模型避免首次延迟
   - 批量生成时重用模型实例
   - 调整cfg_scale平衡质量和速度

## 🔍 故障排查

### 常见问题

1. **MinerU模型下载失败**
   ```bash
   # 手动下载模型
   python -m magic_pdf.tools.download_models
   ```

2. **WhisperX说话人分离不工作**
   - 确保设置了HF_TOKEN
   - 接受模型使用协议：
     - https://huggingface.co/pyannote/speaker-diarization-3.1
     - https://huggingface.co/pyannote/segmentation-3.0

3. **中文PDF乱码**
   - 系统会自动尝试修复
   - 如仍有问题，使用MinerU或TextIn

4. **文本文件编码错误**
   - PlainText自动检测编码
   - 支持UTF-8、GBK、GB2312、Big5等
   - 如检测失败，会使用UTF-8并忽略错误

5. **VibeVoice TTS问题**
   - **模型加载失败**: 运行 `python download_models.py` 下载模型
   - **内存不足**: VibeVoice需要4-6GB内存
   - **生成速度慢**: 使用GPU加速，或降低cfg_scale
   - **首次运行慢**: 模型需要下载约3GB数据

6. **内存不足**
   - 减小MAX_FILE_SIZE
   - 使用较小的Whisper模型
   - 增加系统swap空间

## 📝 开发指南

### 添加新解析器

1. 继承BaseParser类
2. 实现必要方法
3. 注册到ParserFactory
4. 更新ParserType枚举

```python
from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import ParsedDocument, FileType

class MyParser(BaseParser):
    @property
    def capabilities(self) -> ParserCapabilities:
        return ParserCapabilities(
            supports_ocr=False,
            supported_formats=[FileType.TEXT],
            max_file_size=10485760  # 10MB
        )
    
    def is_available(self) -> bool:
        return True
    
    async def parse(self, file_path: Path, **kwargs) -> ParsedDocument:
        # 实现解析逻辑
        pass
```

### API扩展

查看 `/docs` 获取完整API文档（Swagger UI）


## 🤝 贡献

欢迎提交Issue和Pull Request！