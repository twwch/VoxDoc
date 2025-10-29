"""Cleanup utilities"""

import asyncio
import logging
import shutil
from pathlib import Path
from typing import Set

logger = logging.getLogger(__name__)


class CleanupManager:
    """Manages cleanup of temporary files"""
    
    def __init__(self, delay: int = 60):
        """
        Initialize cleanup manager
        
        Args:
            delay: Cleanup delay in seconds (default: 60 seconds)
        """
        self.delay = delay
        self.scheduled_paths: Set[Path] = set()
        self.immediate_cleanup = delay == 0  # If delay is 0, cleanup immediately
    
    def schedule_cleanup(self, path: Path):
        """
        Schedule path for cleanup
        
        Args:
            path: Path to clean up
        """
        if path not in self.scheduled_paths:
            self.scheduled_paths.add(path)
            if self.immediate_cleanup:
                # Cleanup immediately if delay is 0
                asyncio.create_task(self.cleanup_now(path))
            else:
                asyncio.create_task(self._delayed_cleanup(path))
            logger.debug(f"Scheduled cleanup for {path} (delay: {self.delay}s)")
    
    async def _delayed_cleanup(self, path: Path):
        """
        Clean up path after delay
        
        Args:
            path: Path to clean up
        """
        try:
            await asyncio.sleep(self.delay)
            await self.cleanup_now(path)
            self.scheduled_paths.discard(path)
        except Exception as e:
            logger.error(f"Cleanup failed for {path}: {e}")
    
    async def cleanup_now(self, path: Path):
        """
        Clean up path immediately
        
        Args:
            path: Path to clean up
        """
        if not path.exists():
            return
        
        try:
            if path.is_dir():
                await asyncio.to_thread(shutil.rmtree, path, ignore_errors=True)
            else:
                await asyncio.to_thread(path.unlink, missing_ok=True)
            logger.info(f"Cleaned up {path}")
            self.scheduled_paths.discard(path)
        except Exception as e:
            logger.error(f"Failed to clean up {path}: {e}")
    
    async def cleanup_all(self):
        """Clean up all scheduled paths immediately"""
        tasks = [
            self.cleanup_now(path)
            for path in list(self.scheduled_paths)
        ]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self.scheduled_paths.clear()