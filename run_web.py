"""Start the PIEZO1 simulator web interface on http://127.0.0.1:8116 (local only).

    pip install -r requirements-web.txt
    python run_web.py
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("piezo1.web.app:app", host="127.0.0.1", port=8116)
