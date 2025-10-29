"""File downloader service"""

import logging
from pathlib import Path
from typing import Optional, Dict
from urllib.parse import urlparse, unquote

import aiofiles
import aiohttp

logger = logging.getLogger(__name__)


class Downloader:
    """Async file downloader"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize downloader
        
        Args:
            config: Downloader configuration
        """
        self.config = config or {}
        self.timeout = self.config.get("timeout", 60)
        self.max_size = self.config.get("max_file_size", 104857600)  # 100MB
        self.chunk_size = self.config.get("chunk_size", 8192)
        self.headers = {
            "User-Agent": self.config.get("user_agent", "DocumentParser/1.0")
        }
    
    async def download(self, url: str, output_dir: Path) -> Path:
        """
        Download file from URL
        
        Args:
            url: File URL
            output_dir: Directory to save file
            
        Returns:
            Path: Downloaded file path
            
        Raises:
            Exception: If download fails
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            ) as response:
                # Check response status
                response.raise_for_status()
                
                # Check file size
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > self.max_size:
                    raise ValueError(
                        f"File too large: {int(content_length)} bytes "
                        f"(max: {self.max_size} bytes)"
                    )
                
                # Extract filename
                filename = self._extract_filename(url, response.headers)
                file_path = output_dir / filename
                
                # Download file
                total_size = 0
                async with aiofiles.open(file_path, "wb") as f:
                    async for chunk in response.content.iter_chunked(self.chunk_size):
                        total_size += len(chunk)
                        
                        # Check size during download
                        if total_size > self.max_size:
                            await f.close()
                            file_path.unlink(missing_ok=True)
                            raise ValueError(
                                f"File too large during download: {total_size} bytes"
                            )
                        
                        await f.write(chunk)
                
                logger.info(f"Downloaded {total_size} bytes to {file_path}")
                return file_path
    
    def _extract_filename(self, url: str, headers: Dict) -> str:
        """
        Extract filename from URL or headers
        
        Args:
            url: Download URL
            headers: Response headers
            
        Returns:
            str: Filename
        """
        # Try Content-Disposition header
        content_disposition = headers.get("Content-Disposition", "")
        if "filename=" in content_disposition:
            parts = content_disposition.split("filename=")
            if len(parts) > 1:
                filename = parts[1].strip('"').strip("'")
                if filename:
                    return filename
        
        # Extract from URL
        parsed = urlparse(url)
        path = unquote(parsed.path)
        filename = Path(path).name
        
        # Validate filename
        if not filename or "." not in filename:
            # Generate default name based on content type
            content_type = headers.get("Content-Type", "")
            ext = self._get_extension_from_mime(content_type)
            filename = f"document_{hash(url)}_{ext}"
        
        return filename
    
    def _get_extension_from_mime(self, mime_type: str) -> str:
        """
        Get file extension from MIME type
        
        Args:
            mime_type: MIME type string
            
        Returns:
            str: File extension
        """
        mime_map = {
            "application/pdf": "pdf",
            "application/msword": "doc",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
            "application/vnd.ms-excel": "xls",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
            "text/plain": "txt",
            "text/html": "html",
            "text/csv": "csv",
            "application/json": "json",
            "application/xml": "xml",
        }
        
        for mime, ext in mime_map.items():
            if mime in mime_type:
                return ext
        
        return "bin"  # Default binary file