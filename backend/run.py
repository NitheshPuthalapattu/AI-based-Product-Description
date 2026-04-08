"""
run.py — one-command launcher for development.
Usage:  python run.py
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,           # Auto-reload on file changes
        log_level="info",
    )
