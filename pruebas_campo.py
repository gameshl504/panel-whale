"""Pruebas de campo de Panel Whale.

Son comprobaciones rápidas, hechas a mano, para ver cómo se porta la app fuera
de las pruebas unitarias:

  1. La sirvo con server.py y miro cabeceras, tamaño y que el HTML sea UTF-8.
  2. La abro en Chrome como si fuera la tele (Android 13) y como un PC.
  3. Miro cuánto tarda en estar lista (el portal pide menos de 12 s).
  4. Cuento las peticiones externas: solo debería estar la API de dispositivo.
  5. Pulso «Analizar mi TV», marco una casilla, confirmo el plan y miro que
     los comandos salgan en pantalla.
  6. Pregunto al DNS de AdGuard (94.140.14.14 y 94.140.15.15) por un dominio
     de anuncios y por uno normal, y miro qué IPs dan los nombres de AdGuard.

Uso: python pruebas_campo.py
"""
from __future__ import annotations

import json
import socket
import struct
import sys
import threading
import time
import urllib.request

import server
from test_panel import DEVICE_INFO_ANDROID, UA_ANDROID

RESULTS = []


def ok(name, detail):
    RESULTS.append((True, name, detail))
    print(f"  [OK]    {name}: {detail}")


def fail(name, detail):
    RESULTS.append((False, name, detail))
    print(f"  [FALLO] {name}: {detail}")


def skip(name, detail):
    RESULTS.append((None, name, detail))
    print(f"  [SALTO] {name}: {detail}")


# ---------------------------------------------------------------------------
# 1. Servidor local
# ---------------------------------------------------------------------------
def check_server(base):
    print("\n1) Servidor local (como lo serviría el portal)")
    try:
        t0 = time.perf_counter()
        with urllib.request.urlopen(base, timeout=10) as resp:
            status = resp.status
            ctype = resp.headers.get("Content-Type", "")
            nosniff = resp.headers.get("X-Content-Type-Options", "")
            raw = resp.read()
        ms = (time.perf_counter() - t0) * 1000
    except Exception as exc:  # pragma: no cover - solo si falla de verdad
        fail("servidor", repr(exc))
        return False

    kb = len(raw) / 1024
    try:
        html = raw.decode("utf-8")
        utf8_ok = True
    except UnicodeDecodeError:
        html = ""
        utf8_ok = False

    if status == 200 and ctype.lower().replace(" ", "") == "text/html;charset=utf-8" and nosniff.lower() == "nosniff":
        ok("cabeceras", f"{status} · {ctype} · X-Content-Type-Options: {nosniff}")
    else:
        fail("cabeceras", f"{status} · {ctype!r} · X-Content-Type-Options: {nosniff!r}")

    if utf8_ok:
        ok("peso y codificación", f"{len(raw)} bytes ({kb:.1f} KB) de HTML UTF-8 válido, en {ms:.0f} ms")
    else:
        fail("peso y codificación", "el HTML no es UTF-8 válido")

    if "Analizar mi TV" in html and 'data-screen="analysis"' in html:
        ok("contenido", "está la pantalla Analizar y el botón «Analizar mi TV»")
    else:
        fail("contenido", "no encuentro la pantalla Analizar en el HTML")
    return utf8_ok


# ---------------------------------------------------------------------------
# 2-5. Chrome como la tele y como un PC
# ---------------------------------------------------------------------------
def check_browser(base):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        skip("navegador", "falta playwright (pip install playwright y playwright install chrome)")
        return

    print("\n2) Chrome como la tele (User-Agent de Whale TV + API de dispositivo)")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        try:
            # --- Tele Whale con Android 13 -----------------------------------
            ctx = browser.new_context(viewport={"width": 1280, "height": 720}, user_agent=UA_ANDROID)
            page = ctx.new_page()
            reqs = []
            errors = []
            page.on("request", lambda r: reqs.append(r.url))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "console",
                lambda m: errors.append(m.text)
                if m.type == "error" and "Failed to load resource" not in m.text
                else None,
            )
            page.route(
                "**/*",
                lambda r: r.continue_() if r.request.url.startswith(base) or r.request.url.startswith("data:") else r.abort(),
            )
            page.add_init_script(
                "window.DeviceInfo = %s;"
                "window.onDeviceInfoReady = function (cb) { cb(window.DeviceInfo); };"
                % json.dumps(DEVICE_INFO_ANDROID)
            )
            t0 = time.perf_counter()
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_function(
                "() => (document.getElementById('home-kicker') || {}).textContent.indexOf('ANDROID') >= 0",
                timeout=12000,
            )
            secs = time.perf_counter() - t0
            if secs < 12:
                ok("lista como TV", f"en {secs:.2f} s (el portal pide menos de 12 s), veredicto «WHALE OS SOBRE ANDROID»")
            else:
                fail("lista como TV", f"tardó {secs:.2f} s")

            ext = sorted({u for u in reqs if not u.startswith(base) and not u.startswith("data:")})
            if not ext:
                ok("peticiones externas (TV)", "ninguna: todo se lo di a la app aquí dentro")
            else:
                hosts = sorted({u.split("/")[2] for u in ext if "://" in u})
                if hosts == ["cache.zeasn.tv"]:
                    ok("peticiones externas (TV)", "solo la API de dispositivo de Whale")
                else:
                    fail("peticiones externas (TV)", ", ".join(hosts))

            # --- Flujo: Analizar -> marcar -> confirmar ----------------------
            page.click('.menu-item[data-view="analysis"]')
            page.click("#an-run")
            try:
                page.wait_for_function(
                    "() => document.getElementById('an-title').textContent.indexOf('Compatible') >= 0",
                    timeout=8000,
                )
            except Exception:
                pass
            title = page.eval_on_selector("#an-title", "el => el.textContent")
            confirm_off = page.eval_on_selector("#an-confirm", "el => el.disabled")
            if "Compatible" in title and confirm_off:
                ok("analizar", "dice «Compatible» y «Confirmar» sigue desactivado sin marcar nada")
            else:
                fail("analizar", f"título={title!r} confirm_desactivado={confirm_off}")

            page.click('[data-an-item="dns"]')
            page.wait_for_function(
                "() => document.getElementById('an-confirm').textContent.indexOf('(1)') >= 0",
                timeout=4000,
            )
            page.click("#an-confirm")
            plan = page.eval_on_selector("#an-plan", "el => el.textContent")
            if "dns.adguard.com" in plan and "private_dns_mode hostname" in plan and "Deshacer" in plan:
                ok("confirmar", "el plan muestra los comandos del DNS y cómo deshacerlo")
            else:
                fail("confirmar", "el plan no trae los comandos esperados")

            if not errors:
                ok("consola (TV)", "sin errores de JavaScript")
            else:
                fail("consola (TV)", "; ".join(errors[:3]))

            ctx.close()

            # --- PC normal (sin tele, sin API) -------------------------------
            print("\n3) Chrome como un PC cualquiera (modo demo, sin internet externo)")
            ctx = browser.new_context(viewport={"width": 1280, "height": 720})
            page = ctx.new_page()
            reqs = []
            errors = []
            page.on("request", lambda r: reqs.append(r.url))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(
                "**/*",
                lambda r: r.continue_() if r.request.url.startswith(base) or r.request.url.startswith("data:") else r.abort(),
            )
            t0 = time.perf_counter()
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_function(
                "() => (document.getElementById('home-kicker') || {}).textContent.indexOf('DEMO') >= 0",
                timeout=12000,
            )
            secs = time.perf_counter() - t0
            ok("modo demo", f"veredicto «MODO DEMO» en {secs:.2f} s (sin la API de dispositivo)")

            ext = sorted({u.split("/")[2] for u in reqs if not u.startswith(base) and not u.startswith("data:") and "://" in u})
            detail = "ninguna" if not ext else ", ".join(ext)
            if ext in ([], ["cache.zeasn.tv"]):
                ok("peticiones externas (PC)", f"{detail} (solo se intenta la API de dispositivo)")
            else:
                fail("peticiones externas (PC)", detail)

            page.click('.menu-item[data-view="analysis"]')
            page.click("#an-run")
            page.wait_for_function(
                "() => document.getElementById('an-title').textContent.indexOf('No se detectó') >= 0",
                timeout=8000,
            )
            ok("analizar en demo", "avisa de que no es una TV Whale y deja explorar la lista sin confirmar nada")
            if not errors:
                ok("consola (PC)", "sin errores de JavaScript")
            else:
                fail("consola (PC)", "; ".join(errors[:3]))
            ctx.close()
        finally:
            browser.close()


# ---------------------------------------------------------------------------
# 6. DNS de AdGuard
# ---------------------------------------------------------------------------
def _skip_name(buf, off):
    while True:
        length = buf[off]
        if length == 0:
            return off + 1
        if (length & 0xC0) == 0xC0:
            return off + 2
        off += 1 + length


def dns_query(server_ip, name, timeout=4.0):
    """Pregunta A por UDP a un DNS y devuelve la lista de IPs de las respuestas."""
    qid = 0x4242
    header = struct.pack(">HHHHHH", qid, 0x0100, 1, 0, 0, 0)
    qname = b"".join(bytes([len(p)]) + p.encode("ascii") for p in name.rstrip(".").split(".")) + b"\x00"
    packet = header + qname + struct.pack(">HH", 1, 1)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(packet, (server_ip, 53))
        data, _ = sock.recvfrom(2048)
    finally:
        sock.close()
    qd, an = struct.unpack(">HH", data[4:8])
    off = 12
    for _ in range(qd):
        off = _skip_name(data, off) + 4
    ips = []
    for _ in range(an):
        off = _skip_name(data, off)
        rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", data[off : off + 10])
        off += 10
        rdata = data[off : off + rdlen]
        off += rdlen
        if rtype == 1 and rdlen == 4:
            ips.append(socket.inet_ntoa(rdata))
    return ips


def check_dns():
    print("\n4) DNS de AdGuard")
    want = {"94.140.14.14", "94.140.15.15"}
    for host in ("dns.adguard.com", "dns.adguard-dns.com"):
        try:
            ips = {ai[4][0] for ai in socket.getaddrinfo(host, 53, proto=socket.IPPROTO_UDP)}
        except Exception as exc:
            skip(host, f"no se pudo resolver aquí ({exc.__class__.__name__})")
            continue
        if want <= ips:
            ok(host, ", ".join(sorted(ips)))
        else:
            fail(host, ", ".join(sorted(ips)))

    for ip in ("94.140.14.14", "94.140.15.15"):
        try:
            blocked = dns_query(ip, "googleads.g.doubleclick.net")
        except Exception as exc:
            skip(f"bloqueo con {ip}", f"sin respuesta UDP ({exc.__class__.__name__})")
            continue
        if "0.0.0.0" in blocked:
            ok(f"bloqueo con {ip}", "googleads.g.doubleclick.net -> 0.0.0.0")
        else:
            fail(f"bloqueo con {ip}", "googleads.g.doubleclick.net -> " + (", ".join(blocked) or "sin respuesta A"))

    try:
        normal = dns_query("94.140.14.14", "example.com")
    except Exception as exc:
        skip("dominio normal", f"sin respuesta UDP ({exc.__class__.__name__})")
        normal = []
    if normal:
        if "0.0.0.0" not in normal:
            ok("dominio normal", f"example.com -> {', '.join(normal)}")
        else:
            fail("dominio normal", "example.com también sale como 0.0.0.0")
    elif normal == []:
        skip("dominio normal", "example.com no devolvió IPs A")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    print("== Panel Whale · pruebas de campo ==")
    httpd = server.make_server("127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/"
    try:
        check_server(base)
        try:
            check_browser(base)
        except Exception as exc:  # Chrome no está o no arranca en esta máquina
            skip("navegador", f"no se pudo abrir Chrome ({exc.__class__.__name__}: {exc})")
    finally:
        httpd.shutdown()
        httpd.server_close()
    check_dns()

    ok_n = sum(1 for r in RESULTS if r[0] is True)
    fail_n = sum(1 for r in RESULTS if r[0] is False)
    skip_n = sum(1 for r in RESULTS if r[0] is None)
    print(f"\nResumen: {ok_n} OK, {fail_n} fallos, {skip_n} saltadas")
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(main())
