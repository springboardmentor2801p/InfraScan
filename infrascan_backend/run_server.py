"""
InfraScan Permanent Backend Server Entry Point
Eliminates shell wildcard expansion errors and prevents mid-inference reloads
when images, masks, ONNX models, or PDF reports are written to disk.
"""

from pathlib import Path
import uvicorn


def ensure_runtime_directories() -> None:
    for rel_path in ("uploads/raw", "uploads/processed", "uploads/reports"):
        Path(rel_path).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    ensure_runtime_directories()
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=["."],
        reload_includes=["*.py"],
        reload_excludes=[
            "uploads",
            "uploads/*",
            "venv",
            "venv/*",
            "__pycache__",
            "*.onnx",
            "*.pt",
            "*.json",
            "*.pdf",
            "*.jpg",
            "*.png",
            "*.npy"
        ]
    )