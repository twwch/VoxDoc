"""Warning suppressions for the application"""

import warnings
import logging

def suppress_warnings():
    """Suppress known warnings that don't affect functionality"""
    
    # Suppress torchaudio deprecation warnings
    warnings.filterwarnings(
        "ignore",
        message="torchaudio._backend.list_audio_backends has been deprecated",
        category=UserWarning
    )
    
    # Suppress pyannote version mismatch warnings
    warnings.filterwarnings(
        "ignore",
        message="Model was trained with pyannote.audio",
        category=UserWarning
    )
    
    warnings.filterwarnings(
        "ignore",
        message="Model was trained with torch",
        category=UserWarning
    )
    
    # Suppress pytorch lightning upgrade messages
    logging.getLogger("pytorch_lightning.utilities.migration.utils").setLevel(logging.WARNING)
    
    # Suppress speechbrain debug messages
    logging.getLogger("speechbrain.utils.checkpoints").setLevel(logging.WARNING)
    logging.getLogger("speechbrain.utils.quirks").setLevel(logging.WARNING)
    
    # Suppress pyannote std() warning
    warnings.filterwarnings(
        "ignore",
        message="std\\(\\): degrees of freedom is <= 0",
        category=UserWarning
    )