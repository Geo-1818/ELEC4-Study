"""Capture documented before/after screenshots from the live app.
Run manually; Playwright is a capture tool, not a runtime dependency.
"""

from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright


BASE = os.getenv("SCREENSHOT_BASE", "http://127.0.0.1:5050")
OUTPUT = Path("app/static/img/compare")


def capture():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    before = Path("ai_slop/monitoring_naive.html").resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page.goto(before)
        page.screenshot(path=str(OUTPUT / "before-desktop.png"), full_page=True)
        shutil.copyfile(OUTPUT / "before-desktop.png", OUTPUT / "before-feature-workflow.png")
        page.goto(f"{BASE}/login")
        page.screenshot(path=str(OUTPUT / "after-desktop-login.png"), full_page=True)
        page.fill("#username", "admin")
        page.fill("#password", "Admin123!")
        page.click("#login-submit")
        page.wait_for_url("**/dashboard", timeout=30000)
        page.screenshot(path=str(OUTPUT / "after-desktop.png"), full_page=True)
        page.goto(f"{BASE}/monitoring")
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(OUTPUT / "after-feature-workflow.png"), full_page=True)
        page.goto(f"{BASE}/pipeline")
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(OUTPUT / "after-pipeline.png"), full_page=True)

        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        mobile.goto(before)
        mobile.screenshot(path=str(OUTPUT / "before-mobile.png"), full_page=True)
        mobile.goto(f"{BASE}/login")
        mobile.screenshot(path=str(OUTPUT / "after-mobile-login.png"), full_page=True)
        mobile.fill("#username", "admin")
        mobile.fill("#password", "Admin123!")
        mobile.click("#login-submit")
        mobile.wait_for_url("**/dashboard", timeout=30000)
        mobile.screenshot(path=str(OUTPUT / "after-mobile-dashboard.png"), full_page=True)
        shutil.copyfile(OUTPUT / "after-mobile-dashboard.png", OUTPUT / "after-mobile.png")
        browser.close()


if __name__ == "__main__":
    capture()
