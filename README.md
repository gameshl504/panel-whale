# Panel Whale

App HTML5 para el portal de desarrolladores de Whale TV. Está pensada para un
televisor Whale OS (probada para un Sankey CLED 32SDL7 con Whale OS 10) y su
objetivo es **optimizar el televisor**, **quitar la publicidad invasiva** y
**configurar el DNS de AdGuard (`dns.adguard.com`)**.

Se publica como un único `index.html` estático, sin cuentas y sin estadísticas.

## Qué hace la app

| Pantalla | Contenido |
| --- | --- |
| **Inicio** | Veredicto en vivo: lee la API de dispositivo de Whale (`DeviceInfo`, de `cache.zeasn.tv`) y el User-Agent y dice si el televisor es Whale OS sobre Android (hay ADB y DNS privado), la variante Linux (el DNS va en el router) o si estás en modo demo. |
| **Analizar** | El botón **Analizar mi TV** lee la tele y dice si es compatible. Después muestra la lista de cambios posibles (con su riesgo) para que marques con OK solo lo que quieras quitar; el botón **Confirmar y ver comandos** solo se activa con tu selección y genera el plan con los comandos exactos y cómo deshacer cada cambio. La app no ejecuta nada por su cuenta. |
| **Optimizar** | 8 tareas seguras y reversibles que se marcan con OK: borrar apps que no usas, quitar banners y recomendaciones del escritorio, apagar anuncios personalizados, bajar animaciones y procesos en segundo plano, usar cable o 5 GHz, poner AdGuard DNS, quitar apps de promos/telemetría por ADB y reiniciar para comprobar. |
| **Anuncios** | 6 tareas para la publicidad invasiva: anuncios personalizados, promos del inicio, reconocimiento de contenido (ACR), bloquear anuncios con AdGuard DNS, desactivar paquetes de anuncios o telemetría por ADB y qué **no** se puede quitar sin root. |
| **DNS AdGuard** | Qué hace AdGuard DNS y tres formas de ponerlo: A) DNS privado en la tele con `dns.adguard.com` (alias actual `dns.adguard-dns.com`); B) por ADB con `settings put global private_dns_mode hostname` y `private_dns_specifier dns.adguard.com`; C) en el router con `94.140.14.14` y `94.140.15.15`. Incluye variantes Family/Sin filtro, DoH y cómo comprobar con `nslookup`. |
| **Guía ADB** | 8 pasos para Whale OS 10 (Android 13): activar Opciones de desarrollador, Depuración de red en el 5555, localizar la IP, conectar desde el PC, leer el equipo, localizar anuncios y telemetría y desactivar/reactivar con `pm disable-user` / `pm enable`. |
| **Comandos** | 13 comandos ADB copiables: conectar, comprobar, modelo, versión de Android, listar paquetes de Whale, buscar anuncios/telemetría, launcher actual, desactivar y reactivar paquetes, DNS privado (modo, `dns.adguard.com` y comprobación) y desconectar. |
| **Ajustes** | Texto grande, reloj 12/24 h, restablecer ajustes y borrar el progreso de las tareas. Todo vive en `localStorage`. |

## Estructura

| Archivo | Para qué sirve |
| --- | --- |
| `index.html` | La app completa: HTML, CSS y JavaScript en un solo archivo. Es lo único que hay que subir al portal. |
| `server.py` | Servidor local para probar antes de publicar (`text/html; charset=UTF-8`). |
| `test_panel.py` | 14 pruebas en Chrome con Playwright: MIME, veredicto Android/Linux/demo, análisis con confirmación manual, 4 teclas, OK, Atrás, salida, guía, comandos, tareas, ajustes, desbordes a 960×540, 1280×720 y 1920×1080. |
| `capturas.py` | Genera capturas de las ocho pantallas en `capturas/`. |
| `capturas/` | Capturas de referencia (TV con Android y modo demo). |

## Probar en local

```powershell
python server.py                         # http://127.0.0.1:8080/
python server.py --bind 0.0.0.0          # abrir desde la TV en la misma red
python -m unittest test_panel -v         # pruebas en Chrome (requiere playwright y Chrome instalado)
python capturas.py                       # capturas en capturas/
```

Mando/teclado: flechas para moverse, **OK/Enter** para activar o marcar una
tarea, **Atrás** (Escape, Backspace o la tecla Atrás del mando) para volver o
cerrar, **CH+/CH−** o los números 1–8 para saltar de paso en la guía.

## Publicar en Whale TV

1. Crea tu cuenta en [developer.whaletv.com](https://developer.whaletv.com/partnerportal/)
   (el alta de socio es gratuita; la publicación de apps la revisa Whale).
2. Sube `index.html` a un servidor HTTPS con `Content-Type: text/html; charset=UTF-8`.
   Este repositorio lo sirve en GitHub Pages:
   <https://gameshl504.github.io/panel-whale/>.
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
- Todo el estado (tamaño de letra, formato de hora y tareas hechas) vive en
  `localStorage`; nada se envía a servidores propios.
- El único recurso externo es la API de dispositivo de Whale; si falla, la app
  sigue funcionando en modo demo.

## Qué es cierto y qué no

### ¿Se puede dañar o corromper la tele?

- **Con lo que hace la app, no**: la app solo lee la API de dispositivo y el
  User-Agent; no escribe nada en la tele ni ejecuta comandos. Los comandos que
  muestra los pegas tú en el PC con ADB, después de confirmar.
- **Los cambios de la lista son reversibles**: el DNS privado se apaga con
  `settings put global private_dns_mode off`; las animaciones vuelven a 1.0; los
  paquetes desactivados con `pm disable-user` **no se borran** y vuelven con
  `pm enable`. No se toca el arranque, el sistema ni el recovery.
- **Qué evitar**: no desactives paquetes del launcher, del sistema ni del
  actualizador; no uses `pm uninstall` en apps del sistema; no cambies el DNS a
  un servidor que no conozcas; desactiva la Depuración por red cuando termines.
- **Si algo sale mal**: con `pm enable <paquete>` vuelve el paquete; si el
  televisor no arranca (solo pasaría tocando el sistema, algo que la app no
  propone), un restablecimiento de fábrica recupera el firmware firmado.
- **Lo que sigue sin ser posible**: reemplazar Whale OS por Android (Secure
  Boot y AVB rechazan firmware sin firmar y no hay ROM pública).

- Whale OS no tiene un modo desarrollador público ni una forma de flashear otra
  ROM. **No existe** una app que sustituya Whale OS por Android.
- Los Sankey Whale OS 10 (familia de la que forma parte el CLED 32SDL7) usan
  Android 13 con el launcher de Whale bloqueado; ahí sí se pueden activar, si el
  firmware lo permite, las Opciones de desarrollador de Android y ADB por red.
- AdGuard DNS bloquea dominios de anuncios y rastreo antes de que la tele se
  conecte: útil contra la publicidad en red, pero no reescribe el launcher. Los
  huecos publicitarios integrados en el firmware siguen ahí (vacíos) sin root.
- Lo más fiable siempre es conectar un box o stick Android TV por HDMI: Android
  real, con Play Store y Widevine, sin tocar la televisión.
