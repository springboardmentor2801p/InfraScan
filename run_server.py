import os
import sys
from pathlib import Path
import uvicorn

# Add InfraScanProject directory to sys.path
project_dir = Path(__file__).resolve().parent
if str(project_dir) not in sys.path:
    sys.path.insert(0, str(project_dir))

if __name__ == "__main__":
    print("=" * 70)
    print("   InfraScan — AI-Powered Crack & Damage Assessment Platform")
    print("=" * 70)
    print(" * Web Application: http://127.0.0.1:8000")
    print(" * OpenAPI Docs:    http://127.0.0.1:8000/docs")
    print(" * Reports Dir:     http://127.0.0.1:8000/reports")
    print(" * Status:          Serving all 22 modules across Milestones 1–4")
    print("=" * 70)

    uvicorn.run(
        "Milestone_4.api_integration.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False
    )
