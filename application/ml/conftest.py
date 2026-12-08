"""Configure sys.path so ML test modules can import from the ml package directory."""
import sys
from pathlib import Path

# Insert the ml/ directory at the front of sys.path so that
# `from analysis_result import ...` etc. resolve correctly.
_ML_DIR = Path(__file__).resolve().parent
if str(_ML_DIR) not in sys.path:
    sys.path.insert(0, str(_ML_DIR))
