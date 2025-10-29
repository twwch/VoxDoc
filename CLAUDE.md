# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Document Parser Service implementing multi-parser architecture for intelligent document parsing across 20+ file formats. Supports downloading files from URLs and returning structured parsing results.

## Commands

### Running the Service
```bash
# Start FastAPI server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start with multiple workers (production)
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

### Testing
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_parser_api.py

# Test specific parser
python test_image_parser.py
python test_parser_priority.py
python test_pipeline_images.py
python test_plaintext_parser.py
```

### Docker Operations
```bash
# Build image
docker build -t parser-service .

# Run container
docker run -p 8000:8000 --env-file .env parser-service
```

## Architecture

### Available Parsers
1. **MinerU** - Advanced OCR with layout analysis for PDFs and images
2. **PyPDF** - Lightweight PDF parser with Chinese encoding fixes
3. **WhisperX** - Audio/video transcription with speaker diarization
4. **DOCX/PPTX/Excel** - Native Office document parsers
5. **Crawl4AI** - Web content extraction
6. **TextIn** - Commercial API for comprehensive format support
7. **PlainText** - Universal text/code file parser (NEW)

### PlainText Parser Details
The PlainText parser handles all directly readable text files:
- **Plain text**: .txt, .log, .lst, .out, .err
- **Markup**: .md, .markdown, .rst, .tex, .html, .xml
- **Code**: .py, .js, .ts, .java, .cpp, .c, .go, .rs, .rb, .php, .sh, .sql
- **Config**: .json, .yaml, .yml, .toml, .ini, .env, .gitignore
- **Extensionless**: README, LICENSE, Makefile, Dockerfile

Features:
- Automatic encoding detection (UTF-8, Latin-1, GB2312, etc.)
- Code structure extraction (imports, functions, classes)
- Language detection and syntax highlighting
- Supports files up to 50MB
- No external dependencies

### Parser Factory Pattern
The system uses `ParserFactory` in `app/core/parsers/factory.py` which:
- Manages all parser instances via `_parsers` registry
- Implements smart parser selection based on file type
- Handles dynamic file extension detection (no hardcoded lists)
- Provides fallback mechanisms when parsers fail

### Pipeline Strategy
`PipelineParserService` in `app/core/services/pipeline_service.py` implements:
1. **Web pages**: Direct to Crawl4AI
2. **Text/Code files**: PlainText → MinerU
3. **Documents**: Native parser → MinerU → TextIn
4. **Images**: MinerU (auto-OCR) → TextIn
5. **Audio/Video**: WhisperX only

### Parser Priority System
When no parser specified, selection follows:
1. File extension-specific preferences
2. General priority: PlainText → MinerU → PyPDF → DOCX → Excel → PPTX → WhisperX → Crawl4AI → TextIn
3. Local parsers prioritized over API-based (cost optimization)

### Key Implementation Details

#### Markdown Generation
- All parsers MUST generate `markdown_content` at both document and page levels
- Base class provides safety net via `postprocess()` method
- No artificial limitations (remove `[:3]`, `[:5]` slicing)

#### Image Handling
- MinerU auto-switches to OCR mode for image files
- Supports: .png, .jpg, .jpeg, .gif, .bmp
- Crawl4AI should NOT handle image files

#### Chinese Text Support
- PyPDF includes `_fix_chinese_encoding()` for proper Chinese character handling
- PlainText supports GB2312, GBK, Big5 encodings
- MinerU configured with Chinese language models
- TextIn API supports Chinese documents natively

## Configuration

### Environment Variables (.env)
```bash
# Core Settings
APP_ENV=development
LOG_LEVEL=INFO
CORS_ORIGINS=["*"]

# Parser Configuration
MINERU_ENABLED=true
WHISPERX_ENABLED=false  # GPU-intensive
CRAWL4AI_ENABLED=true
TEXTIN_ENABLED=false
PLAINTEXT_ENABLED=true  # Always available

# TextIn API (if enabled)
TEXTIN_APP_ID=your_app_id
TEXTIN_SECRET_CODE=your_secret_code

# Supported Extensions
SUPPORTED_EXTENSIONS=.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.csv,.txt,.md,.rtf,.html,.xml,.json,.png,.jpg,.jpeg,.gif,.bmp,.mp3,.wav,.m4a,.mp4,.avi,.mkv,.mov,.py,.js,.java,.cpp,.go,.rs
```

## API Endpoints

### Main Endpoints
- `POST /api/docs/v1/parse/` - Direct parser with optional parser selection
- `POST /api/docs/v1/parser/pipeline/` - Intelligent pipeline with fallbacks
- `GET /api/docs/v1/formats/` - Get all supported formats
- `GET /api/docs/v1/formats/{parser_type}` - Get formats for specific parser

### Request Format
```json
{
  "file_url": "https://example.com/document.pdf",
  "parser_type": "auto",  // Optional: mineru, pypdf, plaintext, etc.
  "parse_method": "auto"  // Optional: ocr, text, hybrid
}
```

## Common Development Tasks

### Adding a New Parser
1. Create parser class in `app/core/parsers/your_parser.py` inheriting from `BaseParser`
2. Implement required methods: `parse()`, `is_available()`, `capabilities` property
3. Register in `ParserFactory._parsers` dictionary
4. Add to `ParserType` enum in `app/models/request.py`
5. Update pipeline in `PipelineParserService._get_pipeline_for_file()`

### Testing Parser Priority
```python
# Run test scripts
python test_parser_priority.py  # Check parser selection order
python test_image_parser.py     # Verify image routing
python test_plaintext_parser.py # Test text file parsing
```

## Critical Implementation Notes

1. **Dynamic File Extension Detection**: `get_parser_for_url()` uses `get_all_supported_extensions()` - no hardcoded lists
2. **Image OCR Auto-Switch**: MinerU automatically uses OCR for image files
3. **Text File Detection**: PlainText parser uses multiple methods (extension, MIME type, content analysis)
4. **Encoding Detection**: PlainText uses chardet with fallback encodings
5. **Page-Level Content**: All parsers must set `page.markdown_content`
6. **Error Handling**: Use `ParseResponse.error()` for consistent error responses
7. **Resource Cleanup**: Temporary files cleaned after configurable delay

## Code Structure

- **test/**: Test files location
- **app/**: Core application code
  - **api/**: REST API endpoints
  - **core/**: Business logic
    - **parsers/**: Parser implementations
    - **services/**: Application services
  - **models/**: Pydantic data models
- **docs/**: Documentation files