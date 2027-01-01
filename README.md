![Panel Whale](capturas/banner.png)

# Panel Whale

Te cuento de dónde sale esto. Un día me preguntaste si se podía meter Android
en tu tele y quitar Whale OS. Lo miré y la respuesta honesta es que no: Whale
OS va firmado, Secure Boot y AVB rechazan cualquier firmware que no sea el
suyo y no hay ninguna ROM pública.

Así que hice lo que sí se puede: una app HTML5 para el portal de desarrolladores
de Whale que reúne en un solo sitio lo de optimizar la tele, quitar la
publicidad y poner el DNS de AdGuard. Y cuando la abriste en tu Sankey CLED
32SDL7, la API de dispositivo de Whale dijo que tu tele es la **variante Linux**
de Whale OS. Eso lo cambia todo: no lleva Android dentro, no hay «Acerca de»,
ni Opciones de desarrollador, ni ADB, ni DNS privado, y en Ajustes tampoco
aparecen interruptores de anuncios o recomendaciones. Por eso la app lee la API,
detecta tu variante y te enseña solo lo que sirve: AdGuard DNS en el router
(94.140.14.14 y 94.140.15.15), que cubre la tele y toda la casa.

Me puse, la hice paso a paso en un único `index.html` y te la dejo aquí. Si te
sirve, coge lo que quieras.

## 🧭 Qué hace

| Pantalla | Lo que hace |
| --- | --- |
| **Inicio** | Te dice en vivo si tu tele es Whale OS sobre Android (hay ADB y DNS privado), la variante Linux (no hay nada de eso y el DNS va en el router) o si estás en modo demo. Lee la API de dispositivo de Whale y el User-Agent. |
| **Analizar** | Pulsas **Analizar mi TV**, te dice si es compatible y te enseña la lista de cambios posibles con su riesgo. Tú marcas con OK solo lo que quieras y el botón **Confirmar y ver comandos** se activa cuando hay algo marcado: entonces sale el plan con los comandos exactos y cómo deshacer cada uno. La app no ejecuta nada. En la variante Linux la lista se queda en la opción del router. |
| **Optimizar** | 8 tareas seguras y reversibles: borrar apps que no usas, quitar banners y recomendaciones del escritorio, apagar anuncios personalizados, bajar animaciones y procesos en segundo plano, cable o 5 GHz, AdGuard DNS, quitar apps de promos o telemetría por ADB y reiniciar para comprobar. |
| **Anuncios** | 6 tareas contra la publicidad invasiva: anuncios personalizados, promos del inicio, reconocimiento de contenido (ACR), bloquear anuncios con AdGuard DNS, apagar paquetes de anuncios o telemetría por ADB y qué no se puede tocar sin root. |
| **DNS AdGuard** | Qué hace AdGuard DNS y tres formas de ponerlo: en la tele con `dns.adguard.com` (el alias actual es `dns.adguard-dns.com`), por ADB con `private_dns_mode hostname` y `private_dns_specifier dns.adguard.com`, o en el router con `94.140.14.14` y `94.140.15.15`. También las variantes Family y sin filtro, DoH y cómo comprobar con `nslookup`. Con el aviso de variante Linux delante, las opciones A y B se ocultan y queda la del router. |
| **Guía ADB** | 8 pasos para Whale OS con Android (Android 13): activar Opciones de desarrollador, Depuración de red en el 5555, encontrar la IP, conectar desde el PC, leer el equipo, localizar anuncios y telemetría y apagar o volver a encender con `pm disable-user` / `pm enable`. En la variante Linux se cambia por un aviso de que no aplica. |
| **Comandos** | 13 comandos ADB para copiar: conectar, comprobar, modelo, versión de Android, listar paquetes de Whale, buscar anuncios y telemetría, launcher actual, desactivar y reactivar paquetes, DNS privado y desconectar. En la variante Linux también se cambia por un aviso. |
| **Ajustes** | Texto grande, reloj en 12 o 24 h, restablecer ajustes y borrar el progreso. Todo se guarda en `localStorage`. |

## 🛠️ Cómo la hice, paso a paso

1. **La idea que no salía.** Lo primero que me preguntaste fue si se podía
   quitar Whale OS y poner Android. Lo comprobé y no: el firmware va firmado y
   no hay forma pública de flashearlo. Te lo dije tal cual en vez de darte
   falsas esperanzas.
2. **El plan B.** Con Android hay dos puertas que sí existen: el DNS privado
   de Android y ADB por red. Con esas dos se pueden quitar anuncios, apagar
   telemetría y optimizar el sistema sin root. Lo junté todo en una app para el
   portal de Whale.
3. **La variante Linux.** Cuando la app leyó tu Sankey de verdad, la API de
   dispositivo dijo que es Whale OS sin Android. Ahí no hay Opciones de
   desarrollador, ni ADB, ni DNS privado; y tu menú de Ajustes no trae
   interruptores de anuncios ni de recomendaciones. Así que la app se adapta a
   lo que responde la tele: en la variante Linux esconde la Guía ADB, los
   Comandos y las opciones A y B del DNS, y deja solo el DNS en el router con
   su aviso.
4. **Un solo archivo.** Todo vive en `index.html`: HTML, CSS y JavaScript
   juntos, sin librerías ni nada que descargar. El único recurso externo es la
   API de dispositivo de Whale (`cache.zeasn.tv`), y si no responde la app
   sigue funcionando en modo demo.
5. **Que se maneje con el mando.** Flechas para moverte, OK para marcar,
   Atrás para volver. El foco es un marco amarillo que se ve de lejos, el texto
   se lee desde el sofá y la salida usa `SmartTvA_API.exit()` si existe o
   `window.close()` si no.
6. **Nada sin confirmar.** La pantalla **Analizar** es la que más pensé. La
   lista de cambios no viene marcada de fábrica: tú eliges, el botón de
   confirmar está apagado hasta que marcas algo y, cuando confirmas, solo
   aparece un plan de texto con los comandos para pegar tú en el PC. Así no
   hay forma de que la app toque la tele por su cuenta.
7. **Modo demo para el PC.** Si la abro en el ordenador, lo dice claro y deja
   explorar la lista sin inventarse datos. Los nombres de paquetes son ejemplos
   hasta leerlos en la tele real.
8. **Pruebas y capturas.** Monté 14 pruebas automáticas en Chrome con
   Playwright (`test_panel.py`) y un script que saca capturas de las 8
   pantallas en modo tele y modo demo (`capturas.py`).
9. **Pruebas de campo.** Para no fiarme solo de las pruebas automáticas hice
   `pruebas_campo.py`: abre la app como si fuera la tele y como un PC, mide
   tiempos, cuenta las peticiones externas y pregunta de verdad al DNS de
   AdGuard.

## 📸 Capturas

| Inicio | Analizar |
| --- | --- |
| ![Inicio en la tele](capturas/tv-home.png) | ![Analizar en la tele](capturas/tv-analysis.png) |
| **Anuncios** | **DNS AdGuard** |
| ![Anuncios](capturas/tv-ads.png) | ![DNS AdGuard](capturas/tv-dns.png) |

En `capturas/` están las 16 (8 pantallas en modo tele y las mismas 8 en modo
demo) y el `banner.html` de donde sale la imagen de arriba.

## 📁 Qué hay en el repo

| Archivo | Para qué sirve |
| --- | --- |
| `index.html` | La app entera en un archivo. Es lo único que hay que subir al portal. |
| `server.py` | Servidor local para probar antes de publicar (`text/html; charset=UTF-8`). |
| `test_panel.py` | 14 pruebas en Chrome: MIME, veredicto Android, Linux y demo, análisis con confirmación manual, las 4 teclas, OK, Atrás, salida, guía, comandos, tareas, ajustes y que nada se desborde a 960×540, 1280×720 y 1920×1080. |
| `pruebas_campo.py` | Comprobaciones sueltas: cabeceras, peso, tiempo de carga, peticiones externas, flujo de Analizar y el DNS de AdGuard. |
| `capturas.py` | Genera las capturas de las 8 pantallas y el banner en `capturas/`. |
| `capturas/` | Las capturas (tele y demo), el `banner.html` y el banner. |

## ▶️ Probar en local

```powershell
python server.py                         # http://127.0.0.1:8080/
python server.py --bind 0.0.0.0          # abrir desde la tele en la misma red
python -m unittest test_panel -v         # pruebas en Chrome (hace falta playwright y Chrome)
python pruebas_campo.py                  # pruebas de campo
python capturas.py                       # capturas y banner
```

Con el mando o el teclado: flechas para moverte, **OK/Enter** para activar o
marcar, **Atrás** (Escape, Backspace o el botón del mando) para volver y
**CH+/CH−** o los números 1–8 para saltar de paso en la guía.

## 🚀 Publicar en el portal de Whale

1. Crea tu cuenta en [developer.whaletv.com](https://developer.whaletv.com/partnerportal/)
   (el alta de socio es gratis).
2. Sube `index.html` a un servidor HTTPS que lo sirva como
   `text/html; charset=UTF-8`. Este repo ya lo sirve en GitHub Pages:
   <https://gameshl504.github.io/panel-whale/>.
3. En el portal, registra la app con el punto de entrada (`index.html`), la URL
   y los países donde quieras que salga.

Lo que depende del código ya está puesto:

- `lang="es"`, UTF-8 y un solo archivo sin librerías externas.
- Navegación con las cuatro flechas y OK/Enter.
- Atrás vuelve a la pantalla anterior y, en Inicio, pregunta antes de salir;
  la salida usa `SmartTvA_API.exit()` si existe y, si no, `window.close()`.
- Reloj y fecha, sin `alert()` ni `confirm()` del navegador.
- El estado (texto grande, formato de hora y tareas hechas) vive en
  `localStorage`; nada sale a servidores míos.
- El único recurso externo es la API de dispositivo de Whale; si falla, la app
  sigue en modo demo.

## 📡 Poner AdGuard DNS en el router

Es lo único que sirve en tu Sankey con Whale OS Linux, y cubre la tele y toda
la casa. Lo que hice y lo que aprendí en tu router (un ONT tipo `RTK_GW` con
página `Boa`):

1. Entra en `http://192.168.1.1` con el usuario y la contraseña del router.
2. Busca la sección de DNS. En tu router las opciones eran `HGWproxy`,
   `static` y `fromISP`: elegí `static` y puse de primario `94.140.14.14` y de
   secundario `94.140.15.15` (y de IPv6 `2a10:50c0::ad1:ff` y
   `2a10:50c0::ad2:ff`). Apliqué y reinicié el router.
3. En estos routers el DNS del DHCP se comprueba en el registro del PC después
   de renovar la concesión (`ipconfig /renew "Wi-Fi"`): `DhcpNameServer` pasó a
   ser `94.140.14.14 94.140.15.15`. Por eso consultar directamente al router
   (`nslookup googleads.g.doubleclick.net 192.168.1.1`) sigue devolviendo la IP
   real de Google: el router resuelve con el DNS de la operadora, pero a los
   aparatos les reparte AdGuard.
4. En la tele hay que hacer que renueve: **Ajustes → Red → Wi-Fi → desconectar
   y volver a conectar**, o apagarla y encenderla. Si no, sigue con la concesión
   antigua.
5. En el PC, si el DNS está puesto a mano (el tuyo usa 8.8.8.8 y Cloudflare
   IPv6), no se beneficia del router y `nslookup` sin servidor no vale como
   prueba; por eso las pruebas se hacen contra `94.140.14.14` o mirando lo que
   reparte el DHCP.

Si algún día hay que dar marcha atrás, se vuelve a poner `HGWproxy` (o el modo
que traía) en esa misma página y se aplica.

## 🧪 Lo que comprobé de verdad

Esto es lo que salió en las últimas pasadas, con números:

| Comprobación | Resultado |
| --- | --- |
| Cabeceras del servidor | `200`, `text/html; charset=UTF-8`, `X-Content-Type-Options: nosniff` |
| Peso | 101 853 bytes de HTML UTF-8 válido (99,5 KB) |
| Carga como tele | 1,1 s en la última pasada (el portal pide menos de 12 s) |
| Carga como PC | 0,9 s, veredicto «MODO DEMO» |
| Peticiones externas | ninguna cuando la API de dispositivo ya está; en el PC solo se intenta `cache.zeasn.tv` |
| Analizar en la tele | dice «Compatible», «Confirmar» sigue apagado sin marcar nada y el plan muestra los comandos del DNS y cómo deshacerlo |
| Analizar en el PC | avisa de que no es una TV Whale y deja explorar la lista |
| Consola | 0 errores de JavaScript |
| DNS de AdGuard | `dns.adguard.com` y `dns.adguard-dns.com` dan 94.140.14.14 y 94.140.15.15 |
| Bloqueo de anuncios | `googleads.g.doubleclick.net` → 0.0.0.0 con los dos DNS; también un subdominio inventado, que sin AdGuard da «no existe» |
| Dominio normal | `example.com` → 104.20.23.154 y 172.66.147.243 |
| Router del usuario | con `static` y los dos DNS de AdGuard, el DHCP pasa a repartir `94.140.14.14` y `94.140.15.15` (comprobado en la concesión del PC tras `ipconfig /renew`) |
| `pruebas_campo.py` | 17 OK, 0 fallos, 0 saltadas |
| `test_panel.py` | 14 de 14 en Chrome (incluida la variante Linux sin desbordes) |
| Tu Sankey CLED 32SDL7 | la app da «VARIANTE LINUX»: Whale OS sin Android dentro |

## ⚠️ ¿Se puede dañar o estropear la tele?

Lo resumo:

| Cambio | Cómo afecta a la tele | Riesgo | Cómo se deshace |
| --- | --- | --- | --- |
| DNS privado en AdGuard (solo Whale OS con Android) | Bloquea anuncios y rastreadores en todas las apps. Si AdGuard no responde, algunas apps no cargan | Bajo | Ajustes → Red → DNS privado → Desactivado, o `settings put global private_dns_mode off` |
| Quitar anuncios personalizados y recomendaciones (si tu firmware lo trae) | Menos anuncios en el menú | Bajo | Se vuelve a activar en ese mismo menú |
| Quitar animaciones | La tele responde un poco más rápida | Bajo | Poner las animaciones otra vez en 1.0 |
| Apagar paquetes con `pm disable-user` | El paquete queda apagado, no borrado. Si eliges uno importante (launcher, sistema) la interfaz puede no arrancar bien | Medio | `pm enable <paquete>` o restablecer de fábrica |
| AdGuard DNS en el router | Protege todos los aparatos de casa. No toca la tele | Bajo | Quitar el DNS en el router. Es lo único que sirve en tu Sankey con Whale OS Linux |

En tu Sankey con Whale OS sobre Linux, el único cambio posible es el DNS en el
router: no hay ADB ni DNS privado ni interruptores de privacidad. Para eso no
hace falta ni adb en el PC.

- **Con lo que hace la app, no se daña nada**: solo lee la API de dispositivo y
  el User-Agent, no escribe en la tele ni ejecuta comandos.
- **Los cambios que propone son reversibles**: no se borra nada, no se toca el
  arranque, el sistema ni el recovery, y no hay root.
- **Lo que conviene no hacer**: desactivar paquetes del launcher, del sistema o
  del actualizador; usar `pm uninstall` en apps del sistema; cambiar el DNS a
  uno que no conozcas; dejar la Depuración por red encendida cuando termines.
- **Si algo sale mal**: `pm enable <paquete>` devuelve el paquete a su sitio y
  un restablecimiento de fábrica recupera el firmware firmado original.

## 🚫 Lo que no se puede hacer

- En tu Sankey con Whale OS Linux: no hay Opciones de desarrollador, ni ADB
  por red, ni DNS privado, y Ajustes no trae interruptores de anuncios o
  recomendaciones. Queda AdGuard DNS en el router.
- Quitar Whale OS y poner Android. El firmware va firmado y Secure Boot y AVB
  rechazan cualquier cosa que no sea la de Whale; además no hay ROM pública.
- Quitar sin root los huecos de publicidad metidos en el propio firmware. Con
  AdGuard DNS se quedan vacíos, pero siguen ahí.
- Si algún día quieres Android de verdad en esa tele, lo más fiable es un stick
  o caja Android TV por HDMI: Android real, con Play Store y Widevine, sin
  tocar la tele.
