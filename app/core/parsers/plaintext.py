"""Plain text parser for directly readable text files"""

import logging
import chardet
from pathlib import Path
from typing import Optional, Dict, Any, List
import mimetypes

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class PlainTextParser(BaseParser):
    """Parser for plain text and source code files"""
    
    # Common text file extensions
    TEXT_EXTENSIONS = {
        # Plain text
        '.txt', '.text', '.log', '.lst', '.out', '.err',
        
        # Markup and config
        '.md', '.markdown', '.rst', '.adoc', '.tex', '.latex',
        '.html', '.htm', '.xhtml', '.xml', '.svg', '.rss',
        '.json', '.jsonl', '.geojson', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf', '.config',
        '.env', '.properties', '.gitignore', '.dockerignore', '.editorconfig',
        
        # Programming languages
        '.py', '.pyw', '.pyx', '.pyi',  # Python
        '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs',  # JavaScript/TypeScript
        '.java', '.kt', '.kts', '.groovy',  # JVM languages
        '.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', '.hxx',  # C/C++
        '.cs', '.vb', '.fs',  # .NET languages
        '.go', '.rs', '.swift', '.m', '.mm',  # Modern languages
        '.rb', '.php', '.pl', '.pm', '.lua', '.r', '.R',  # Scripting
        '.sh', '.bash', '.zsh', '.fish', '.ps1', '.psm1', '.bat', '.cmd',  # Shell
        '.sql', '.hql', '.cql',  # Query languages
        '.vue', '.svelte', '.astro',  # Frontend frameworks
        '.css', '.scss', '.sass', '.less', '.styl',  # Stylesheets
        '.proto', '.thrift', '.graphql', '.prisma',  # Schema languages
        
        # Data files
        '.csv', '.tsv', '.psv',
        
        # Documentation
        '.readme', '.license', '.authors', '.changelog', '.todo',
        
        # Build files
        'makefile', '.make', '.cmake', '.gradle', '.maven',
        '.dockerfile', 'dockerfile', '.containerfile',
        
        # Other
        '.diff', '.patch', '.rej',
        '.pub', '.key', '.pem', '.crt', '.cer',
        '.vim', '.vimrc', '.emacs',
    }
    
    # File patterns that don't have extensions
    EXTENSIONLESS_PATTERNS = {
        'readme', 'license', 'makefile', 'dockerfile', 'containerfile',
        'jenkinsfile', 'vagrantfile', 'gemfile', 'rakefile', 'guardfile',
        'cakefile', 'gruntfile', 'gulpfile', 'procfile', 'pipfile',
        'brewfile', 'berksfile', 'appfile', 'fastfile', 'snapfile',
        'authors', 'contributors', 'changelog', 'changes', 'history',
        'notice', 'copyright', 'copying', 'install', 'news', 'thanks',
        'todo', 'roadmap', 'security', 'sponsors', 'backers',
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize plain text parser"""
        super().__init__(config)
        self.max_file_size = config.get("max_file_size", 52428800) if config else 52428800  # 50MB default
        self.encoding_fallbacks = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'gb2312', 'gbk', 'big5']
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return parser capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=False,  # Can detect markdown tables
            supports_images=False,
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[
                FileType.TEXT,
                FileType.MARKDOWN,
                FileType.HTML,
                FileType.XML,
                FileType.JSON,
                FileType.CSV,
                FileType.UNKNOWN  # Handle any unknown text file
            ],
            max_file_size=self.max_file_size,
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """Check if parser is available"""
        return True  # Always available, no external dependencies
    
    def supports_file(self, file_path: Path) -> bool:
        """
        Check if parser supports this file
        
        Args:
            file_path: Path to check
            
        Returns:
            bool: True if file is likely a text file
        """
        # Check by extension
        ext = file_path.suffix.lower()
        if ext in self.TEXT_EXTENSIONS:
            return True
        
        # Check extensionless files
        name = file_path.name.lower()
        if name in self.EXTENSIONLESS_PATTERNS:
            return True
        
        # Check if name starts with dot (hidden config files)
        if name.startswith('.') and len(name) > 1:
            # Common hidden files
            hidden_patterns = {
                '.gitignore', '.npmignore', '.dockerignore',
                '.env', '.env.example', '.env.local',
                '.eslintrc', '.prettierrc', '.babelrc',
                '.gitconfig', '.bashrc', '.zshrc', '.vimrc',
                '.editorconfig', '.gitattributes',
            }
            if name in hidden_patterns or any(name.startswith(p) for p in hidden_patterns):
                return True
        
        # Try to detect by MIME type
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type:
            # Text MIME types
            if mime_type.startswith('text/'):
                return True
            # Application types that are text
            text_app_types = {
                'application/json', 'application/ld+json',
                'application/xml', 'application/xhtml+xml',
                'application/javascript', 'application/typescript',
                'application/x-yaml', 'application/x-sh',
                'application/x-python', 'application/x-ruby',
            }
            if mime_type in text_app_types:
                return True
        
        # As a last resort, try to detect if it's text by reading a small portion
        try:
            with open(file_path, 'rb') as f:
                sample = f.read(8192)  # Read first 8KB
                if self._is_text_content(sample):
                    return True
        except Exception:
            pass
        
        return False
    
    def _is_text_content(self, data: bytes) -> bool:
        """
        Check if byte content is likely text
        
        Args:
            data: Byte data to check
            
        Returns:
            bool: True if likely text
        """
        # Try to detect encoding
        if not data:
            return True  # Empty file is considered text
        
        try:
            result = chardet.detect(data)
            if result['encoding'] and result['confidence'] > 0.7:
                # Try to decode
                data.decode(result['encoding'])
                return True
        except Exception:
            pass
        
        # Check for binary content (null bytes)
        if b'\x00' in data:
            return False
        
        # Check if mostly printable ASCII
        printable = sum(1 for b in data if 32 <= b < 127 or b in (9, 10, 13))  # printable + tab/newline/return
        if printable / len(data) > 0.7:
            return True
        
        return False
    
    def _detect_encoding(self, file_path: Path) -> str:
        """
        Detect file encoding
        
        Args:
            file_path: Path to file
            
        Returns:
            str: Detected encoding
        """
        # Try to detect encoding
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(32768)  # Read first 32KB for detection
                if not raw_data:
                    return 'utf-8'
                
                result = chardet.detect(raw_data)
                if result['encoding'] and result['confidence'] > 0.7:
                    return result['encoding']
        except Exception as e:
            logger.debug(f"Encoding detection failed: {e}")
        
        # Try fallback encodings
        for encoding in self.encoding_fallbacks:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    f.read(1024)  # Try to read a bit
                return encoding
            except (UnicodeDecodeError, Exception):
                continue
        
        # Default to utf-8 with error handling
        return 'utf-8'
    
    def _detect_file_type(self, file_path: Path, content: str) -> FileType:
        """
        Detect specific file type from extension and content
        
        Args:
            file_path: File path
            content: File content
            
        Returns:
            FileType: Detected file type
        """
        ext = file_path.suffix.lower()
        name = file_path.name.lower()
        
        # Check specific formats
        if ext in ['.md', '.markdown'] or name in ['readme', 'readme.md']:
            return FileType.MARKDOWN
        elif ext in ['.html', '.htm', '.xhtml']:
            return FileType.HTML
        elif ext in ['.xml', '.svg', '.rss']:
            return FileType.XML
        elif ext in ['.json', '.jsonl', '.geojson']:
            return FileType.JSON
        elif ext in ['.csv', '.tsv', '.psv']:
            return FileType.CSV
        elif ext in ['.txt', '.text', '.log']:
            return FileType.TEXT
        
        # Check by content patterns
        content_lower = content[:1000].lower()
        if content_lower.startswith('<!doctype html') or content_lower.startswith('<html'):
            return FileType.HTML
        elif content_lower.startswith('<?xml'):
            return FileType.XML
        elif content.strip().startswith('{') or content.strip().startswith('['):
            try:
                import json
                json.loads(content)
                return FileType.JSON
            except Exception:
                pass
        
        # Default to TEXT for source code and other text files
        return FileType.TEXT
    
    def _extract_code_structure(self, content: str, file_path: Path) -> Dict[str, Any]:
        """
        Extract structure from source code files
        
        Args:
            content: File content
            file_path: File path
            
        Returns:
            Dict with extracted structure
        """
        ext = file_path.suffix.lower()
        structure = {
            'language': self._detect_language(ext, file_path.name),
            'line_count': len(content.splitlines()),
            'char_count': len(content),
            'has_comments': False,
            'imports': [],
            'functions': [],
            'classes': [],
        }
        
        lines = content.splitlines()
        
        # Simple pattern matching for common structures
        for line in lines:
            stripped = line.strip()
            
            # Detect comments
            if not structure['has_comments']:
                if stripped.startswith('#') or stripped.startswith('//') or stripped.startswith('/*'):
                    structure['has_comments'] = True
            
            # Python
            if ext in ['.py', '.pyw']:
                if stripped.startswith('import ') or stripped.startswith('from '):
                    structure['imports'].append(stripped)
                elif stripped.startswith('def '):
                    func_name = stripped[4:].split('(')[0].strip()
                    if func_name:
                        structure['functions'].append(func_name)
                elif stripped.startswith('class '):
                    class_name = stripped[6:].split('(')[0].split(':')[0].strip()
                    if class_name:
                        structure['classes'].append(class_name)
            
            # JavaScript/TypeScript
            elif ext in ['.js', '.ts', '.jsx', '.tsx']:
                if stripped.startswith('import ') or stripped.startswith('const ') and 'require(' in stripped:
                    structure['imports'].append(stripped)
                elif 'function ' in stripped or 'const ' in stripped and '=>' in stripped:
                    # Simple function detection
                    if 'function ' in stripped:
                        parts = stripped.split('function ')
                        if len(parts) > 1:
                            func_name = parts[1].split('(')[0].strip()
                            if func_name:
                                structure['functions'].append(func_name)
                elif stripped.startswith('class '):
                    class_name = stripped[6:].split(' ')[0].split('{')[0].strip()
                    if class_name:
                        structure['classes'].append(class_name)
        
        return structure
    
    def _detect_language(self, ext: str, filename: str) -> str:
        """Detect programming language from extension"""
        language_map = {
            '.py': 'Python', '.pyw': 'Python', '.pyx': 'Cython',
            '.js': 'JavaScript', '.jsx': 'JavaScript', '.ts': 'TypeScript', '.tsx': 'TypeScript',
            '.java': 'Java', '.kt': 'Kotlin', '.groovy': 'Groovy',
            '.c': 'C', '.h': 'C', '.cpp': 'C++', '.cc': 'C++', '.hpp': 'C++',
            '.cs': 'C#', '.vb': 'Visual Basic', '.fs': 'F#',
            '.go': 'Go', '.rs': 'Rust', '.swift': 'Swift',
            '.rb': 'Ruby', '.php': 'PHP', '.pl': 'Perl', '.lua': 'Lua',
            '.sh': 'Shell', '.bash': 'Bash', '.ps1': 'PowerShell',
            '.sql': 'SQL', '.r': 'R',
            '.html': 'HTML', '.css': 'CSS', '.scss': 'SCSS',
            '.xml': 'XML', '.json': 'JSON', '.yaml': 'YAML', '.yml': 'YAML',
            '.md': 'Markdown', '.rst': 'reStructuredText',
        }
        
        lang = language_map.get(ext, '')
        if not lang:
            # Check filename patterns
            if filename.lower() in ['makefile', 'dockerfile', 'containerfile']:
                lang = filename.capitalize()
            elif filename.lower().endswith('file'):
                lang = filename[:-4].capitalize()
        
        return lang or 'Text'
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse text file
        
        Args:
            file_path: Path to text file
            parse_method: Parse method (ignored for text)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document
        """
        logger.info(f"Parsing text file: {file_path}")
        
        # Detect encoding
        encoding = self._detect_encoding(file_path)
        logger.debug(f"Detected encoding: {encoding}")
        
        # Read file content
        try:
            with open(file_path, 'r', encoding=encoding, errors='replace') as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Failed to read file: {e}")
            # Try binary read as last resort
            with open(file_path, 'rb') as f:
                content = f.read().decode('utf-8', errors='replace')
        
        # Detect file type
        file_type = self._detect_file_type(file_path, content)
        
        # Extract metadata
        file_stat = file_path.stat()
        metadata = DocumentMetadata(
            file_type=file_type,
            file_name=file_path.name,
            file_path=str(file_path),
            file_size=file_stat.st_size,
            creation_date=str(file_stat.st_ctime),
            modification_date=str(file_stat.st_mtime),
            parser_used="PlainText",
            language=self._detect_language(file_path.suffix.lower(), file_path.name),
        )
        
        # Extract structure for source code
        if file_type == FileType.TEXT and file_path.suffix.lower() in ['.py', '.js', '.ts', '.java', '.cpp', '.go', '.rs']:
            structure = self._extract_code_structure(content, file_path)
            metadata.custom_metadata = structure
        else:
            # Add basic metadata for non-code files
            metadata.custom_metadata = {
                'line_count': len(content.splitlines()),
                'encoding': encoding
            }
        
        # Create page content
        page = PageContent(page_number=1)
        
        # Set raw text
        page.raw_text = content
        
        # Process content based on type
        lines = content.splitlines()
        
        # Extract headings for markdown
        if file_type == FileType.MARKDOWN:
            page.headings = [
                line.lstrip('#').strip() 
                for line in lines 
                if line.strip().startswith('#')
            ]
        
        # Extract paragraphs (non-empty lines)
        page.paragraphs = [line for line in lines if line.strip()]
        
        # Generate markdown content
        if file_type == FileType.MARKDOWN:
            # Already markdown
            page.markdown_content = content
        elif file_type == FileType.HTML:
            # Wrap in code block
            page.markdown_content = f"```html\n{content}\n```"
        elif file_type == FileType.JSON:
            page.markdown_content = f"```json\n{content}\n```"
        elif file_type == FileType.XML:
            page.markdown_content = f"```xml\n{content}\n```"
        elif file_path.suffix.lower() in ['.py', '.js', '.java', '.cpp', '.go', '.rs', '.cs', '.rb', '.php']:
            # Source code - use appropriate language tag
            lang = self._detect_language(file_path.suffix.lower(), file_path.name).lower()
            page.markdown_content = f"```{lang}\n{content}\n```"
        else:
            # Generic text or code
            if any(line.strip().startswith(marker) for line in lines[:20] 
                   for marker in ['#', '//', '/*', 'import ', 'from ', 'class ', 'def ', 'function ']):
                # Likely code
                page.markdown_content = f"```\n{content}\n```"
            else:
                # Plain text
                page.markdown_content = content
        
        # Calculate counts
        page.word_count = len(content.split())
        page.character_count = len(content)
        
        # Update metadata totals
        metadata.total_pages = 1
        metadata.total_words = page.word_count
        metadata.total_characters = page.character_count
        
        # Create document
        document = ParsedDocument(
            document_metadata=metadata,
            pages=[page],
            markdown_content=page.markdown_content
        )
        
        return await self.postprocess(document)