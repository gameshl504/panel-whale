"""Genera capturas de las ocho pantallas (tele y demo) y el banner del README.

Uso: python capturas.py
"""
from __future__ import annotations

import json
import os
import threading

from playwright.sync_api import sync_playwright

import server
from test_panel import DEVICE_INFO_ANDROID, UA_ANDROID

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "capturas")
VIEWS = ["home", "analysis", "optimize", "ads", "dns", "guide", "cmds", "settings"]


def main():
    os.makedirs(OUT, exist_ok=True)
    httpd = server.make_server("127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for label, ua, info, size in [
            ("tv", UA_ANDROID, DEVICE_INFO_ANDROID, (1280, 720)),
            ("demo", None, None, (1280, 720)),
        ]:
            ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, user_agent=ua)
            page = ctx.new_page()
            page.route(
                "**/*",
                lambda r: r.continue_() if r.request.url.startswith(base) or r.request.url.startswith("data:") else r.abort(),
            )
            if info is not None:
                page.add_init_script(
                    "window.DeviceInfo = %s; window.onDeviceInfoReady = function (cb) { cb(window.DeviceInfo); };"
                    % json.dumps(info)
                )
            page.goto(base, wait_until="load")
            page.wait_for_timeout(1800)
            for v in VIEWS:
                page.click(f'.menu-item[data-view="{v}"]')
                if v == "analysis":
                    page.click("#an-run")
                    page.wait_for_timeout(500)
                    page.click('[data-an-item="dns"]')
                    page.click('[data-an-item="bloat"]')
                    page.click("#an-confirm")
                page.wait_for_timeout(120)
                page.screenshot(path=os.path.join(OUT, f"{label}-{v}.png"))
            ctx.close()

        # El banner del README sale de capturas/banner.html (lleva tv-home.png dentro)
        banner = os.path.join(OUT, "banner.html")
        if os.path.exists(banner):
            page = browser.new_page(viewport={"width": 1280, "height": 340})
            page.goto("file:///" + banner.replace("\\", "/"), wait_until="load")
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(OUT, "banner.png"))
            page.close()
        browser.close()
    httpd.shutdown()
    httpd.server_close()
    print("Capturas en", OUT)


if __name__ == "__main__":
    main()
