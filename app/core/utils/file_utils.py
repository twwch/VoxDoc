"""File utility functions"""

import hashlib
from pathlib import Path


class FileUtils:
    """File handling utilities"""
    
    @staticmethod
    def get_file_hash(file_path: Path, algorithm: str = "sha256") -> str:
        """
        Calculate file hash
        
        Args:
            file_path: Path to file
            algorithm: Hash algorithm (sha256, md5, etc.)
            
        Returns:
            str: File hash
        """
        hash_func = hashlib.new(algorithm)
        
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    @staticmethod
    def get_file_type(file_path: Path) -> str:
        """
        Detect file type from content
        
        Args:
            file_path: Path to file
            
        Returns:
            str: File type
        """
        # Read first few bytes for magic number
        with open(file_path, "rb") as f:
            header = f.read(16)
        
        # Check magic numbers
        if header.startswith(b"%PDF"):
            return "PDF"
        elif header.startswith(b"PK\x03\x04"):
            # ZIP-based format (docx, xlsx, etc.)
            return FileUtils._detect_office_format(file_path)
        elif header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
            # Old Office format
            return "OFFICE_LEGACY"
        elif header.startswith(b"{\rtf"):
            return "RTF"
        else:
            # Fall back to extension
            return file_path.suffix.upper().lstrip(".")
    
    @staticmethod
    def _detect_office_format(file_path: Path) -> str:
        """
        Detect specific Office format from ZIP structure
        
        Args:
            file_path: Path to file
            
        Returns:
            str: Office format type
        """
        import zipfile
        
        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                namelist = zf.namelist()
                
                if "word/" in " ".join(namelist):
                    return "DOCX"
                elif "xl/" in " ".join(namelist):
                    return "XLSX"
                elif "ppt/" in " ".join(namelist):
                    return "PPTX"
        except Exception:
            pass
        
        return "OFFICE"
    
    @staticmethod
    def ensure_directory(path: Path) -> Path:
        """
        Ensure directory exists
        
        Args:
            path: Directory path
            
        Returns:
            Path: Directory path
        """
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @staticmethod
    def safe_filename(filename: str, max_length: int = 255) -> str:
        """
        Create safe filename
        
        Args:
            filename: Original filename
            max_length: Maximum length
            
        Returns:
            str: Safe filename
        """
        # Remove/replace unsafe characters
        safe_chars = "-_.() "
        safe_name = "".join(
            c if c.isalnum() or c in safe_chars else "_"
            for c in filename
        )
        
        # Truncate if needed
        if len(safe_name) > max_length:
            name, ext = Path(safe_name).stem, Path(safe_name).suffix
            max_name_length = max_length - len(ext)
            safe_name = name[:max_name_length] + ext
        
        return safe_name