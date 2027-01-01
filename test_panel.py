"""Pruebas automáticas de Panel Whale en Chromium (Playwright).

Comprueban los requisitos de publicación de Whale TV que dependen de la app
(MIME text/html con UTF-8, navegación con las 4 teclas, OK, Atrás con
confirmación de salida y sin desbordes) y el contenido nuevo: optimizar,
quitar publicidad y DNS de AdGuard.
"""
from __future__ import annotations

import json
import threading
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

import server

DEVICE_INFO_ANDROID = {
    "Channel": {"appStore": "Zeasn", "vendor": "CVTE", "brand": "Sankey"},
    "Product": {
        "platform": "WHALEOS10",
        "year": "2025",
        "model": "SMART2KTVSE",
        "firmwareComponentID": "WHALEOS-S2C.00000001",
        "firmwareVersion": "205.002.090.000",
    },
    "Capability": {"os": "Android", "browserEngine": "Blink", "supportUHD": "False"},
}

UA_ANDROID = (
    "Mozilla/5.0 (Linux; Android 13; WhaleTV) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/101.0.4951.61 Safari/537.36 OPR/46.0.2207.0 OMI/4.20.4.54 "
    "Model/Sankey-CLED32SDL7(205.002.090.000;_TV_am30ap_WhaleOS10) SignOn/2.0 "
    "WhaleTV/10.0 NETTV/4.6.0.1 SmartTvA/5.0.0 es"
)

VIEWS = ["home", "analysis", "optimize", "ads", "dns", "guide", "cmds", "settings"]
MENU = ["home", "analysis", "optimize", "ads", "dns", "guide", "cmds", "settings", "exit"]
N_OPT = 8
N_ADS = 6
N_CMDS = 13


@unittest.skipUnless(sync_playwright, "Prueba de navegador opcional: instala playwright")
class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server.make_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}/"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(channel="chrome", headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.httpd.shutdown()
        cls.httpd.server_close()

    # -- utilidades -------------------------------------------------
    def new_page(self, user_agent=None, device_info=None, width=1280, height=720):
        ctx = self.browser.new_context(
            viewport={"width": width, "height": height},
            user_agent=user_agent or None,
        )
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on(
            "console",
            lambda msg: errors.append(msg.text)
            if msg.type == "error" and "Failed to load resource" not in msg.text
            else None,
        )

        def route(r):
            url = r.request.url
            if url.startswith(self.base) or url.startswith("data:"):
                r.continue_()
            else:
                r.abort()

        page.route("**/*", route)
        if device_info is not None:
            page.add_init_script(
                "window.DeviceInfo = %s;"
                "window.onDeviceInfoReady = function (cb) { cb(window.DeviceInfo); };" % json.dumps(device_info)
            )
        page.goto(self.base, wait_until="load")
        self.addCleanup(ctx.close)
        return page, errors

    def wait_kicker(self, page, selector, text, timeout=12000):
        page.wait_for_function(
            "([sel, txt]) => (document.querySelector(sel) || {}).textContent.includes(txt)",
            arg=[selector, text],
            timeout=timeout,
        )

    def visible(self, page, screen):
        return page.evaluate(
            "(name) => !document.querySelector('.screen[data-screen=\"' + name + '\"]').hidden",
            screen,
        )

    def focused_id(self, page):
        return page.evaluate("() => (document.activeElement && (document.activeElement.id || document.activeElement.getAttribute('data-view') || document.activeElement.getAttribute('data-index') || document.activeElement.textContent.trim().slice(0,30))) || ''")

    # -- pruebas ----------------------------------------------------
    def test_01_mime_type_utf8(self):
        import urllib.request

        with urllib.request.urlopen(self.base) as resp:
            ctype = resp.headers.get("Content-Type", "")
            body = resp.read().decode("utf-8")
        self.assertTrue(ctype.lower().startswith("text/html"), ctype)
        self.assertIn("charset=utf-8", ctype.lower())
        self.assertIn("Panel Whale", body)
        self.assertIn("lang=\"es\"", body)

    def test_02_demo_mode_without_tv(self):
        page, errors = self.new_page()
        self.wait_kicker(page, "#home-kicker", "MODO DEMO")
        self.assertIn("No parece una TV Whale", page.inner_text("#home-title"))
        self.assertEqual(page.locator(".fact").count(), 3)
        self.assertEqual(page.locator("#home-chips .chip").count(), 4)
        self.assertEqual(page.locator(".menu-item").count(), len(MENU))
        self.assertEqual(errors, [])

    def test_03_android_verdict_from_whale_api(self):
        page, errors = self.new_page(user_agent=UA_ANDROID, device_info=DEVICE_INFO_ANDROID)
        self.wait_kicker(page, "#home-kicker", "WHALE OS SOBRE ANDROID")
        self.assertIn("Listo para optimizar a fondo", page.inner_text("#home-title"))
        chips = page.inner_text("#home-chips")
        for expected in ["Sankey", "SMART2KTVSE", "Android 13", "0 de 8", "0 de 6"]:
            self.assertIn(expected, chips)
        # la acción principal del hero lleva a Analizar
        page.click('.hero-actions button[data-go="analysis"]')
        self.assertTrue(self.visible(page, "analysis"))
        page.click("#an-run")
        self.wait_kicker(page, "#an-kicker", "COMPATIBLE")
        self.assertIn("Compatible", page.inner_text("#an-title"))
        self.assertEqual(page.locator("#an-list .an-item").count(), 5)
        page.click('.menu-item[data-view="optimize"]')
        self.assertTrue(self.visible(page, "optimize"))
        self.assertEqual(page.locator("#opt-list .task-item").count(), N_OPT)
        self.assertIn("Borra las apps", page.inner_text("#opt-title"))
        self.assertEqual(errors, [])

    def test_04_linux_variant_hides_adb_screens(self):
        info = {
            "Channel": {"vendor": "X", "brand": "Y"},
            "Product": {"model": "Z", "platform": "LINUX"},
            "Capability": {"os": "Linux"},
        }
        page, errors = self.new_page(device_info=info)
        self.wait_kicker(page, "#home-kicker", "VARIANTE LINUX")
        self.assertIn("sin Android dentro", page.inner_text("#home-title"))
        self.assertIn("router", page.inner_text("#home-text"))
        # DNS: en Linux solo queda la opción del router, con el aviso delante
        page.click('.menu-item[data-view="dns"]')
        self.assertTrue(self.visible(page, "dns"))
        dns = page.inner_text('[data-screen="dns"]')
        for expected in [
            "Whale OS sobre Linux",
            "94.140.14.14",
            "94.140.15.15",
            "En el router (toda la casa)",
        ]:
            self.assertIn(expected, dns)
        for hidden in ["Opción A", "Opción B", "private_dns_specifier dns.adguard.com", "Comandos ADB"]:
            self.assertNotIn(hidden, dns)
        self.assertFalse(page.locator("#dns-a").is_visible())
        self.assertFalse(page.locator("#dns-b").is_visible())
        self.assertTrue(page.locator("#dns-linux-note").is_visible())
        # Guía ADB y Comandos: aviso de que no aplican, sin pasos ni comandos
        page.click('.menu-item[data-view="guide"]')
        self.assertTrue(page.locator("#guide-na").is_visible())
        self.assertFalse(page.locator("#guide-layout").is_visible())
        self.assertNotIn("adb connect", page.inner_text('[data-screen="guide"]'))
        page.click('.menu-item[data-view="cmds"]')
        self.assertTrue(page.locator("#cmds-na").is_visible())
        self.assertFalse(page.locator("#cmds-layout").is_visible())
        self.assertNotIn("adb connect", page.inner_text('[data-screen="cmds"]'))
        # en la variante Linux solo queda la acción del router, sin ADB ni privacidad inventada
        page.click('.menu-item[data-view="analysis"]')
        page.click("#an-run")
        self.wait_kicker(page, "#an-kicker", "NO COMPATIBLE CON ADB")
        self.assertEqual(page.locator("#an-list .an-item").count(), 1)
        self.assertIn("router", page.inner_text("#an-list"))
        an_screen = page.inner_text('[data-screen="analysis"]')
        self.assertNotIn("pm disable-user", an_screen)
        self.assertNotIn("Privacidad", page.inner_text("#an-safe"))
        self.assertIn("router", page.inner_text("#an-safe"))
        # confirmar el plan manual: sin comandos, solo texto de «a mano»
        page.click('[data-an-item="router"]')
        page.click("#an-confirm")
        plan = page.inner_text("#an-plan")
        self.assertIn("a mano", plan.lower())
        self.assertIn("router", plan.lower())
        self.assertNotIn("adb", plan.lower())
        # y la interface Linux tampoco desborda en los tres tamaños del portal
        for width, height in [(960, 540), (1280, 720), (1920, 1080)]:
            page.set_viewport_size({"width": width, "height": height})
            for view in VIEWS:
                page.click(f'.menu-item[data-view="{view}"]')
                page.wait_for_timeout(40)
                res = page.evaluate("""() => {
                  const iw = innerWidth, ih = innerHeight;
                  const bad = [];
                  document.querySelectorAll('.screen:not([hidden]) .panel, .screen:not([hidden]) .screen-head').forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 && r.height === 0) return;
                    if (r.right > iw + 1 || r.bottom > ih + 1 || r.left < -1 || r.top < -1) {
                      bad.push(String(el.className) + ' ' + Math.round(r.left) + ',' + Math.round(r.top) + ',' + Math.round(r.right) + ',' + Math.round(r.bottom));
                    }
                  });
                  return { overW: document.documentElement.scrollWidth > iw, overH: document.documentElement.scrollHeight > ih, bad };
                }""")
                ctx = f"{width}x{height} linux view={view}"
                self.assertFalse(res["overW"], f"scroll horizontal en {ctx}")
                self.assertFalse(res["overH"], f"scroll vertical en {ctx}")
                self.assertEqual(res["bad"], [], f"elementos fuera de pantalla en {ctx}: {res['bad']}")
        self.assertEqual(errors, [])

    def test_05_remote_four_keys_and_ok(self):
        page, _ = self.new_page()
        self.wait_kicker(page, "#home-kicker", "MODO DEMO")
        self.assertEqual(self.focused_id(page), "home")  # foco inicial en el menú
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.focused_id(page), "analysis")
        page.keyboard.press("Enter")
        self.assertTrue(self.visible(page, "analysis"))
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.focused_id(page), "optimize")
        page.keyboard.press("Enter")
        self.assertTrue(self.visible(page, "optimize"))
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.focused_id(page), "ads")
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.focused_id(page), "dns")
        page.keyboard.press("ArrowLeft")
        self.assertEqual(self.focused_id(page), "ads")
        page.keyboard.press("ArrowLeft")
        self.assertEqual(self.focused_id(page), "optimize")
        # dentro de la pantalla, bajar lleva a la primera tarea y OK la marca
        page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "0")
        self.assertIn("Borra las apps", page.inner_text("#opt-title"))
        page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "1")
        self.assertIn("Quita banners", page.inner_text("#opt-title"))
        page.keyboard.press("Enter")
        self.assertEqual(page.inner_text("#opt-count"), "1 de 8")
        self.assertEqual(page.locator("#opt-list .task-item.is-done").count(), 1)
        self.assertEqual(page.inner_text("#opt-toggle"), "Marcar como pendiente")

    def test_06_back_returns_home_and_exit_confirms(self):
        page, _ = self.new_page()
        self.wait_kicker(page, "#home-kicker", "MODO DEMO")
        page.click('.menu-item[data-view="cmds"]')
        self.assertTrue(self.visible(page, "cmds"))
        page.keyboard.press("Escape")  # Atrás
        self.assertTrue(self.visible(page, "home"))
        self.assertFalse(self.visible(page, "cmds"))

        for _ in range(len(MENU) - 1):
            page.keyboard.press("ArrowRight")
        self.assertEqual(self.focused_id(page), "exit")
        page.keyboard.press("Enter")
        self.assertIsNone(page.locator("#exit-overlay").get_attribute("hidden"))
        self.assertEqual(self.focused_id(page), "exit-cancel")
        page.keyboard.press("Escape")  # cancelar con Atrás
        self.assertIsNotNone(page.locator("#exit-overlay").get_attribute("hidden"))
        self.assertEqual(self.focused_id(page), "home")

        for _ in range(len(MENU) - 1):
            page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.focused_id(page), "exit-ok")
        page.keyboard.press("Enter")
        page.wait_for_function("document.getElementById('exit-title').textContent.includes('Ya puedes cerrar')", timeout=3000)

    def test_07_guide_steps_and_remote_shortcuts(self):
        page, _ = self.new_page()
        page.click('.menu-item[data-view="guide"]')
        self.assertTrue(self.visible(page, "guide"))
        self.assertTrue(page.locator("#step-prev").is_disabled())
        self.assertFalse(page.locator("#step-next").is_disabled())
        self.assertIn("1 de 8", page.inner_text("#guide-count"))
        self.assertEqual(page.locator("#guide-dots .dot").count(), 8)
        page.click("#step-next")
        self.assertIn("PASO 2 DE 8", page.inner_text("#step-kicker"))
        self.assertIn("siete veces", page.inner_text("#step-text"))
        page.keyboard.press("PageDown")  # CH+ del mando
        self.assertIn("PASO 3 DE 8", page.inner_text("#step-kicker"))
        page.keyboard.press("5")
        self.assertIn("PASO 5 DE 8", page.inner_text("#step-kicker"))
        self.assertIn("adb connect 192.168.1.150:5555", page.inner_text("#step-code"))
        page.keyboard.press("PageUp")
        self.assertIn("PASO 4 DE 8", page.inner_text("#step-kicker"))
        # último paso: el botón siguiente se desactiva
        page.keyboard.press("8")
        self.assertIn("PASO 8 DE 8", page.inner_text("#step-kicker"))
        self.assertTrue(page.locator("#step-next").is_disabled())
        self.assertIn("no es posible", page.inner_text("#step-text"))

    def test_08_commands_list_follows_focus(self):
        page, _ = self.new_page()
        page.click('.menu-item[data-view="cmds"]')
        self.assertEqual(page.locator(".cmd-item").count(), N_CMDS)
        page.keyboard.press("ArrowDown")  # del menú al primer comando
        self.assertEqual(self.focused_id(page), "0")
        self.assertIn("COMANDO 01 DE 13", page.inner_text("#cmd-kicker"))
        self.assertIn("adb connect", page.inner_text("#cmd-code"))
        page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "1")
        self.assertIn("Comprobar la conexión", page.inner_text("#cmd-title"))
        self.assertIn("adb devices", page.inner_text("#cmd-code"))
        page.keyboard.press("ArrowUp")
        self.assertEqual(self.focused_id(page), "0")
        for _ in range(N_CMDS - 1):
            page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), str(N_CMDS - 1))
        self.assertIn("adb disconnect", page.inner_text("#cmd-code"))
        # el comando del DNS usa dns.adguard.com
        page.evaluate("() => { document.querySelectorAll('.cmd-item')[10].focus(); }")
        self.assertIn("private_dns_specifier dns.adguard.com", page.inner_text("#cmd-code"))
        self.assertNotIn("dns.adguard-dns.com", page.inner_text("#cmd-code"))

    def test_09_settings_toggle_and_persist(self):
        page, _ = self.new_page()
        page.click('.menu-item[data-view="settings"]')
        page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "set-big")
        page.keyboard.press("Enter")
        self.assertEqual(page.evaluate("document.documentElement.className"), "is-big")
        self.assertEqual(page.inner_text("#set-big-val"), "Grande")
        page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "set-h24")
        page.keyboard.press("Enter")
        self.assertEqual(page.inner_text("#set-h24-val"), "No")
        clock = page.inner_text("#clock-time")
        self.assertRegex(clock, r"a\. m\.|p\. m\.")
        page.reload(wait_until="load")
        self.assertEqual(page.evaluate("document.documentElement.className"), "is-big")
        page.click('.menu-item[data-view="settings"]')
        self.assertEqual(page.inner_text("#set-h24-val"), "No")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "set-reset")
        page.keyboard.press("Enter")
        self.assertEqual(page.evaluate("document.documentElement.className"), "")
        self.assertEqual(page.inner_text("#set-h24-val"), "Sí")

    def test_10_clock_shows_time_and_date(self):
        page, _ = self.new_page()
        self.assertRegex(page.inner_text("#clock-time"), r"^\d{2}:\d{2}$")
        date = page.inner_text("#clock-date")
        self.assertRegex(date, r"^(lunes|martes|miércoles|jueves|viernes|sábado|domingo) \d{1,2} de [a-z]+$")

    def test_11_tasks_ads_and_progress_reset(self):
        page, _ = self.new_page()
        page.click('.menu-item[data-view="optimize"]')
        self.assertEqual(page.locator("#opt-list .task-item").count(), N_OPT)
        self.assertEqual(page.inner_text("#opt-count"), "0 de 8")
        page.click('#opt-list .task-item[data-index="0"]')
        self.assertEqual(page.inner_text("#opt-count"), "1 de 8")
        self.assertEqual(page.inner_text("#opt-toggle"), "Marcar como pendiente")
        page.click("#opt-toggle")
        self.assertEqual(page.inner_text("#opt-count"), "0 de 8")
        page.click("#opt-toggle")
        self.assertEqual(page.inner_text("#opt-count"), "1 de 8")
        # la lista refleja el estado
        self.assertEqual(page.locator("#opt-list .task-item.is-done").count(), 1)

        page.click('.menu-item[data-view="ads"]')
        self.assertEqual(page.locator("#ads-list .task-item").count(), N_ADS)
        self.assertEqual(page.inner_text("#ads-count"), "0 de 6")
        self.assertIn("Apaga los anuncios personalizados", page.inner_text("#ads-title"))
        page.click('#ads-list .task-item[data-index="3"]')
        self.assertEqual(page.inner_text("#ads-count"), "1 de 6")
        self.assertIn("AdGuard", page.inner_text("#ads-title"))
        self.assertEqual(page.locator("#ads-list .task-item.is-done").count(), 1)

        # persiste al recargar
        page.reload(wait_until="load")
        page.click('.menu-item[data-view="optimize"]')
        self.assertEqual(page.inner_text("#opt-count"), "1 de 8")
        self.assertEqual(page.locator("#opt-list .task-item.is-done").count(), 1)

        # borrar progreso desde Ajustes
        page.click('.menu-item[data-view="settings"]')
        for _ in range(4):
            page.keyboard.press("ArrowDown")
        self.assertEqual(self.focused_id(page), "set-progress")
        page.keyboard.press("Enter")
        self.assertEqual(page.inner_text("#set-progress-val"), "Hecho ✓")
        page.click('.menu-item[data-view="optimize"]')
        self.assertEqual(page.inner_text("#opt-count"), "0 de 8")
        self.assertEqual(page.locator("#opt-list .task-item.is-done").count(), 0)

    def test_13_analysis_waits_for_manual_confirmation(self):
        page, errors = self.new_page()
        self.wait_kicker(page, "#home-kicker", "MODO DEMO")
        page.click('.hero-actions button[data-go="analysis"]')
        self.assertTrue(self.visible(page, "analysis"))
        self.assertIn("ANÁLISIS PENDIENTE", page.inner_text("#an-kicker"))
        self.assertEqual(page.locator("#an-list .an-item").count(), 0)
        self.assertTrue(page.locator("#an-confirm").is_disabled())
        self.assertEqual(page.inner_text("#an-plan"), "")
        # el botón Analizar lee la tele y muestra la lista, sin cambiar nada
        page.click("#an-run")
        self.wait_kicker(page, "#an-kicker", "MODO DEMO")
        self.assertEqual(page.locator("#an-list .an-item").count(), 5)
        self.assertTrue(page.locator("#an-confirm").is_disabled())
        self.assertIn("Confirmar y ver comandos (0)", page.inner_text("#an-confirm"))
        self.assertEqual(page.inner_text("#an-plan"), "")
        # marcar dos acciones habilita la confirmación manual
        page.click('[data-an-item="dns"]')
        page.click('[data-an-item="bloat"]')
        self.assertEqual(page.locator("#an-list .an-item.is-on").count(), 2)
        self.assertIn("Sí, quitar", page.inner_text('[data-an-item="dns"]'))
        self.assertIn("riesgo medio", page.inner_text('[data-an-item="bloat"]').lower())
        self.assertFalse(page.locator("#an-confirm").is_disabled())
        self.assertIn("(2)", page.inner_text("#an-confirm"))
        self.assertEqual(page.inner_text("#an-plan"), "")
        # confirmar muestra los comandos exactos y el foco pasa al plan
        page.click("#an-confirm")
        self.assertEqual(self.focused_id(page), "an-plan")
        plan = page.inner_text("#an-plan")
        for expected in [
            "plan confirmado · 2 acciones",
            "private_dns_specifier dns.adguard.com",
            "pm disable-user",
            "deshacer",
            "pm enable",
            "la app no ejecuta nada sola",
        ]:
            self.assertIn(expected, plan.lower())
        # desmarcar una acción vuelve a pedir confirmación y quita el plan
        page.click('[data-an-item="bloat"]')
        self.assertIn("(1)", page.inner_text("#an-confirm"))
        self.assertEqual(page.inner_text("#an-plan"), "")
        # volver a analizar reinicia la confirmación
        page.click("#an-confirm")
        page.click("#an-run")
        self.wait_kicker(page, "#an-kicker", "MODO DEMO")
        self.assertTrue(page.locator("#an-confirm").is_disabled())
        self.assertEqual(page.locator("#an-list .an-item.is-on").count(), 0)
        self.assertEqual(errors, [])

    def test_14_analysis_on_compatible_tv(self):
        page, errors = self.new_page(user_agent=UA_ANDROID, device_info=DEVICE_INFO_ANDROID)
        self.wait_kicker(page, "#home-kicker", "WHALE OS SOBRE ANDROID")
        page.click('.hero-actions button[data-go="analysis"]')
        self.assertTrue(self.visible(page, "analysis"))
        self.assertIn("ANÁLISIS PENDIENTE", page.inner_text("#an-kicker"))
        page.keyboard.press("ArrowDown")  # del menú al primer control de la pantalla
        self.assertEqual(self.focused_id(page), "an-run")
        page.keyboard.press("Enter")
        self.wait_kicker(page, "#an-kicker", "COMPATIBLE · WHALE OS SOBRE ANDROID")
        self.assertIn("Compatible", page.inner_text("#an-title"))
        self.assertIn("Nada se ha cambiado", page.inner_text("#an-note"))
        chips = page.inner_text("#an-chips")
        for expected in ["sankey", "android 13", "adb por red", "sí"]:
            self.assertIn(expected, chips.lower())
        self.assertEqual(page.locator("#an-list .an-item").count(), 5)
        self.assertIn("riesgo medio", page.inner_text('[data-an-item="bloat"]').lower())
        self.assertTrue(page.locator("#an-confirm").is_disabled())
        self.assertEqual(page.inner_text("#an-plan"), "")
        # la confirmación es manual: con una acción marcada ya se puede confirmar
        page.click('[data-an-item="bloat"]')
        page.click('[data-an-item="privacy"]')
        self.assertIn("(2)", page.inner_text("#an-confirm"))
        page.click("#an-confirm")
        plan = page.inner_text("#an-plan")
        for expected in [
            "plan confirmado · 2 acciones",
            "pm disable-user --user 0",
            "deshacer: adb shell pm enable",
            "a mano en tu tele",
        ]:
            self.assertIn(expected, plan.lower())
        self.assertNotIn("private_dns_specifier", plan.lower())
        self.assertEqual(errors, [])

    def test_12_layout_no_overflow(self):
        page, _ = self.new_page()
        self.wait_kicker(page, "#home-kicker", "MODO DEMO")
        sizes = [(960, 540), (1280, 720), (1920, 1080)]
        probe = """() => {
          const iw = window.innerWidth, ih = window.innerHeight;
          const out = { iw, ih, overW: document.documentElement.scrollWidth > iw,
                        overH: document.documentElement.scrollHeight > ih, bad: [] };
          const sel = '.screen:not([hidden]) .panel, .screen:not([hidden]) .screen-head, ' +
                      '.screen:not([hidden]) .guide-nav, .topbar, .hints, .screen:not([hidden]) .fact, ' +
                      '.screen:not([hidden]) .btn';
          const scrolled = (el) => {
            let p = el.parentElement;
            while (p && p !== document.body) {
              const cs = getComputedStyle(p);
              if ((cs.overflowY === 'auto' || cs.overflowY === 'scroll') && p.scrollHeight > p.clientHeight + 2) return true;
              p = p.parentElement;
            }
            return false;
          };
          document.querySelectorAll(sel).forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.width === 0 && r.height === 0) return;
            if (scrolled(el)) return;
            if (r.right > iw + 1 || r.bottom > ih + 1 || r.left < -1 || r.top < -1) {
              out.bad.push((typeof el.className === 'string' ? el.className : el.tagName) + ' ' +
                           Math.round(r.left) + ',' + Math.round(r.top) + ',' + Math.round(r.right) + ',' + Math.round(r.bottom));
            }
          });
          // texto recortado dentro de los bloques que no tienen scroll
          document.querySelectorAll('.screen:not([hidden]) .hero, .screen:not([hidden]) .hero-card, .screen:not([hidden]) .fact').forEach(el => {
            if (el.scrollHeight > el.clientHeight + 2 && el.clientHeight > 0) {
              out.bad.push('contenido recortado en .' + el.className + ' ' + el.scrollHeight + '>' + el.clientHeight);
            }
          });
          return out;
        }"""
        for width, height in sizes:
            page.set_viewport_size({"width": width, "height": height})
            for big in (False, True):
                if big:
                    page.evaluate("() => { localStorage.setItem('whalePanel.settings.v1', JSON.stringify({big:true,h24:true})); }")
                    page.reload(wait_until="load")
                    self.wait_kicker(page, "#home-kicker", "MODO DEMO")
                for view in VIEWS:
                    page.click(f'.menu-item[data-view="{view}"]')
                    page.wait_for_timeout(60)
                    res = page.evaluate(probe)
                    ctx = f"{width}x{height} big={big} view={view}"
                    self.assertFalse(res["overW"], f"scroll horizontal en {ctx}")
                    self.assertFalse(res["overH"], f"scroll vertical en {ctx}")
                    self.assertEqual(res["bad"], [], f"elementos fuera de pantalla en {ctx}: {res['bad']}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
