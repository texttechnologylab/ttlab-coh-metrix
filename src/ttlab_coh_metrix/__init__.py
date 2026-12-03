"""Coh-Metrix indices for German and English texts.

Importing the package loads nothing; the resources are loaded when the first CohMetrix is created.
"""
from .api import CohMetrix
from .config import ResourceHints, Settings
from .errors import InvalidParameter, UnsupportedInput

__version__ = "0.8.3"
__all__ = ["CohMetrix", "Settings", "ResourceHints", "UnsupportedInput", "InvalidParameter", "__version__"]
