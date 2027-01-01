# Panel Whale

App HTML5 para el portal de desarrolladores de Whale TV. Sirve en un televisor
Whale OS (probada para un Sankey CLED 32SDL7 con Whale OS 10) para:

- **Diagnosticar** si el televisor lleva Android por dentro: lee la API de
  dispositivo de Whale (`DeviceInfo`, de `cache.zeasn.tv`) y el User-Agent, y
  dicta un veredicto (compatible con ADB, variante Linux o modo demo).
- **Explicar, paso a paso**, cómo activar las Opciones de desarrollador y la
  depuración de red (ADB en el puerto 5555) para instalar apps y quitar bloat
  sin root.
- **Reunir los comandos ADB** útiles y copiables, y dejar claro qué **no** se
  puede hacer (reemplazar Whale OS por Android: Secure Boot + AVB + firmware
  firmado).

## Estructura

| Archivo | Para qué sirve |
| --- | --- |
| `index.html` | La app completa: HTML, CSS y JavaScript en un solo archivo. Es lo único que hay que subir al portal. |
| `server.py` | Servidor local para probar antes de publicar (`text/html; charset=UTF-8`). |
| `test_panel.py` | Pruebas en Chrome con Playwright: MIME, 4 teclas, OK, Atrás, salida, pasos, comandos, ajustes y desbordes a 960×540, 1280×720 y 1920×1080. |
| `capturas.py` | Genera capturas de las cinco pantallas en `capturas/`. |
| `capturas/` | Capturas de referencia (TV con Android y modo demo). |

## Probar en local

```powershell
python server.py                         # http://127.0.0.1:8080/
python server.py --bind 0.0.0.0          # abrir desde la TV en la misma red
python -m unittest test_panel -v         # pruebas en Chrome (requiere playwright y Chrome instalado)
python capturas.py                       # capturas en capturas/
```

Mando/teclado: flechas para moverse, **OK/Enter** para activar, **Atrás**
(Escape, Backspace o la tecla Atrás del mando) para volver o cerrar, **CH+/CH−**
o los números 1–8 para saltar de paso en la guía.

## Publicar en Whale TV

1. Crea tu cuenta en [developer.whaletv.com](https://developer.whaletv.com/partnerportal/)
   (el alta de socio es gratuita; la publicación de apps la revisa Whale).
2. Sube `index.html` a un servidor HTTPS con `Content-Type: text/html; charset=UTF-8`
   (por ejemplo GitHub Pages o Cloudflare Pages). La app es un único archivo
   estático y no necesita backend.
3. En el portal, registra la app indicando el punto de entrada (`index.html`),
   la URL y los países de distribución, y sigue la checklist de
   *Requirements* (arranque < 12 s, navegación con 4 teclas, Atrás, salida con
   `window.close()` o `SmartTvA_API.exit()`, no bloquear el foco).

La app ya cumple las partes que dependen del código:

- `lang="es"`, UTF-8, un único `index.html` sin librerías externas.
- Navegación espacial con flechas y activación con OK/Enter.
- Atrás: vuelve a la pantalla anterior y, en Inicio, pide confirmación antes
  de salir; la salida usa `SmartTvA_API.exit()` si existe y, si no,
  `window.close()`.
- Reloj y fecha; no se usan `alert()` ni `confirm()` nativos.
- Todo el estado (tamaño de letra y formato de hora) vive en `localStorage`;
  nada se envía a servidores propios.
- El único recurso externo es la API de dispositivo de Whale; si falla, la app
  sigue funcionando en modo demo.

## Qué es cierto y qué no

- Whale OS no tiene un modo desarrollador público ni una forma de flashear otra
  ROM. **No existe** una app que sustituya Whale OS por Android.
- Los Sankey Whale OS 10 (familia de la que forma parte el CLED 32SDL7) usan
  Android 13 con el launcher de Whale bloqueado; ahí sí se pueden activar, si el
  firmware lo permite, las Opciones de desarrollador de Android y ADB por red.
- Lo más fiable siempre es conectar un box o stick Android TV por HDMI: Android
  real, con Play Store y Widevine, sin tocar la televisión.
