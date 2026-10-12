"""
Launcher script for Household Energy Multi-Agent System.
Starts the FastAPI backend and automatically opens the interactive React dashboard.
"""

import sys
import os
import time
import webbrowser
import threading
import uvicorn

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def open_browser_delayed(url: str, delay_seconds: float = 1.5):
    """Opens the web browser once the server has spun up."""
    def _open():
        time.sleep(delay_seconds)
        print(f"\n[Dashboard Ready] Opening browser at {url} ...")
        webbrowser.open(url)
    
    t = threading.Thread(target=_open, daemon=True)
    t.start()


def main():
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    url = f"http://{host}:{port}"

    print("=" * 70)
    print("  TOPIC 20: HOUSEHOLD ENERGY CONSUMPTION PREDICTOR")
    print("  AND ENERGY-SAVING ACTION RECOMMENDER (AGENTIC AI PBL)")
    print("  Bharati Vidyapeeth (DU) COE Pune - B.Tech CSBS (AY 2026-27)")
    print("=" * 70)
    print(f"[*] Starting FastAPI Server & Multi-Agent Engine on {url}")
    print("[*] Interactive Dashboard: " + url)
    print("[*] API Documentation:    " + url + "/docs")
    print("=" * 70)

    # Launch browser automatically unless running in headless/CI mode
    if "--no-browser" not in sys.argv and os.getenv("NO_BROWSER", "0") != "1":
        open_browser_delayed(url)

    try:
        uvicorn.run("api.main:app", host=host, port=port, reload=False, log_level="info")
    except KeyboardInterrupt:
        print("\n[*] Server shutdown cleanly.")


if __name__ == "__main__":
    main()
