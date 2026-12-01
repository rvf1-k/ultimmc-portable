---
name: UltimMC portable
description: Instalar, mantener y ampliar una instalación portable de UltimMC + Minecraft en ~/minecraft sin sudo, con tres versiones vanilla y cinco instancias moddeadas verificadas, Java 25 portable para 26.x, limpieza/verificación de assets y descarga vía GitHub Actions cuando Mojang está bloqueado.
---

# UltimMC portable

Instalación de UltimMC + Minecraft que vive por completo en `~/minecraft`, sin sudo y preparada para redes con hosts de Mojang bloqueados. Repo de referencia: `https://github.com/rvf1-k/ultimmc-portable` (público).

Ubicación de esta skill: `.opencode/skills/ultimmc-portable/` dentro de ese repo (ámbito de proyecto). No se instala en `~/.config/opencode/skills`. Las reglas del repo están en `AGENTS.md`.

## Cuándo usarlo

- Instalar o reinstalar el launcher en otro ordenador con el mismo entorno (Ubuntu 22.04, GLIBC 2.35, Java 21; **Java 25 portable para 26.x**).
- Añadir versiones vanilla (`MC_VERSIONS` o `add-instance.sh`) o instancias con Fabric/Forge/Quilt/NeoForge (`add-modded-instance.sh`).
- Reparar assets, librerías, `requires` o meta cuando el launcher no arranca.
- Verificar arranques offline, limpiar assets huérfanos y explicar por qué falla el botón *Launch*.

## Flujo de trabajo

1. **Leer** `references/network.md` y `references/multiversion.md` antes de tocar nada.
2. **Inspeccionar estado** (solo lectura primero):
   - `~/minecraft/data/instances/` (instancias existentes).
   - `~/minecraft/data/accounts.json` (cuenta local; el usuario elige su nombre).
   - `~/minecraft/data/meta/` (meta de vanilla, loaders y dependencias).
   - `~/minecraft/data/assets/indexes/` (índices disponibles).
   - `df -h ~` antes de descargar assets nuevos.
3. **Instalar** si hace falta:
   ```bash
   git clone https://github.com/rvf1-k/ultimmc-portable.git
   cd ultimmc-portable
   bash install.sh
   ```
   Variables reales de `install.sh`: `MC_HOME`, `JAVA_PATH`, `MC_ASSETS_REPO`, `SKIP_ASSETS=1`, `MC_LAUNCH=1` y `MC_VERSIONS="1.20.1 26.3"` (versiones extra, separadas por espacios).
   `install.sh` instala `seed-game-files.py`, `seed-assets.py`, `add-instance.sh`, `add-modded-instance.sh`, `install-java.sh`, `limpiar-assets` y `verificar-versiones`, además del icono en `~/minecraft/icons/icon.png`; genera `jugar-instancia` y `jugar-minecraft` (atajo a `Minecraft 1.21.8`). La copia generada de `jugar-instancia` fija `MC_HOME` a la ruta de instalación.
4. **Cuenta local**: el instalador NO crea perfil. En la GUI: barra superior → **Profiles** → **Manage Accounts** → **Add Local** → nombre → **OK**.
5. **Lanzar siempre en offline en esta red**:
   - `~/minecraft/bin/jugar-instancia <id>` (sirve para vanilla y moddeadas).
   - `~/minecraft/bin/jugar-minecraft` (atajo a `Minecraft 1.21.8`).
   - Equivalente directo: `ultimmc --launch "<id>" --offline`.
   - El botón *Launch* normal falla porque `meta.multimc.org` está bloqueado y el launcher aborta antes de iniciar el juego.
6. **Añadir una versión vanilla**:
   ```bash
   ~/minecraft/bin/add-instance.sh <version> [nombre]
   ```
   Crea `instance.cfg`/`mmc-pack.json` solo si no existen, siembra meta/JAR/librerías/`requires`/índice de assets y descarga los objetos. Si el `client.jar` tiene bytecode > 65 (major 69 en 26.x), instala Temurin 25 con `install-java.sh` y fija `JavaPath`, `OverrideJava=true` y `OverrideJavaLocation=true` en la instancia.
7. **Añadir un mod loader** (la instancia se llama `<loader>-<version>` si no se da nombre):
   ```bash
   ~/minecraft/bin/add-modded-instance.sh fabric 1.20.1
   ~/minecraft/bin/add-modded-instance.sh forge 1.20.1
   ~/minecraft/bin/add-modded-instance.sh quilt 1.20.1
   ~/minecraft/bin/add-modded-instance.sh neoforge 26.3
   ~/minecraft/bin/jugar-instancia fabric-1.20.1
   ```
   Elige la versión del loader desde el índice de MultiMC en GitHub, reutiliza `add-instance.sh` (con lo cual también resuelve Java 25 si hace falta), siembra el loader y sus dependencias con `seed-game-files.py <version> uid:version`, y escribe el loader como componente `important` y sus dependencias como `dependencyOnly` en `mmc-pack.json`.
8. **Estado verificado en este equipo**: vanilla `Minecraft 1.21.8` (4273/4273, Java 21), `1.20.1` (3600/3600, Java 21) y `26.3` (5149/5149, Java 25); moddeadas `fabric-1.20.1`, `fabric-1.21.8`, `forge-1.20.1`, `quilt-1.20.1` y `neoforge-26.3`. Todas arrancan offline con `Setting user: rvf1_k`, `Sound engine started` y 0 intentos a `meta.multimc.org`. Ver la tabla completa en `references/multiversion.md`.
9. **Verificar**: revisar `Setting user:`, `Sound engine started` y ausencia de crash en `~/minecraft/data/instances/<id>/.minecraft/logs/latest.log`. Script rápido: `~/minecraft/bin/verificar-versiones` (por defecto comprueba las tres vanilla: 0 fallos). Ahora comprueba explícitamente el código de salida de `seed-game-files.py` y `seed-assets.py` (con `pipefail`, aunque use `tail`): si falla cualquiera, lo cuenta como fallo y ya no puede terminar en “0 fallos”. Sin `--check-only` y sin `DISPLAY` también es fallo explícito (“sin DISPLAY, no se puede verificar el arranque”). `--check-only` omite **solo el arranque del juego**, pero ejecuta los seeders (pueden lanzar workflow); sin esa opción lanza/cierra cada juego, borra su `latest.log` y usa `pkill` sobre procesos Java. Verificado con las **8 instancias** usando `MC_VERSIONS='Minecraft 1.21.8|1.20.1|26.3|fabric-1.20.1|fabric-1.21.8|forge-1.20.1|quilt-1.20.1|neoforge-26.3' DISPLAY=:0 ~/minecraft/bin/verificar-versiones` → `Resultado: 0 fallos`. El separador de `MC_VERSIONS` aquí es `|`, distinto de `install.sh`.
10. **Limpiar assets**: `~/minecraft/bin/limpiar-assets` solo simula (0 huérfanos con las tres versiones); `~/minecraft/bin/limpiar-assets --version 1.20.1` simula borrar los 3384 objetos exclusivos (~523,6 MB). `--apply` borra de verdad, incluida la vista `assets/virtual/<índice>`, nunca los índices.
11. **Si se cambia el repo**, actualizar `README.md`, `templates/README-local.md` y `~/minecraft/README.md`. Código y documentación están publicados en `main` (commits `764f500`, `90d9f1b` y el commit final que incluye la corrección de `verificar-versiones.sh`). El auditor no hace commit, push ni lanza workflows. Los artefactos temporales de GitHub se borran tras descargar los assets (la lista actual está vacía).

## Reglas importantes

- Nunca codificar un nombre de usuario en el instalador: cada persona crea su cuenta Local.
- El glibc portable va en `~/minecraft/glibc` y el loader en `~/minecraft/UltimMC/bin`; obligatorio porque el binario pide `GLIBC_2.38`.
- Los assets se guardan por hash en `data/assets/objects/<2 primeros hex>/<hash>` y se verifican por SHA-1 contra el índice.
- **Java 25 es un requisito, no una sugerencia**, para Minecraft 26.x y para cualquier mod loader instalado sobre 26.x (bytecode major 69). Java 21 del sistema solo sirve para 1.20.1 y 1.21.8. El JDK portable está en `~/minecraft/java/jdk-25.0.5.1+2`.
- Todas las instancias tienen `JoinServerOnLaunch=false` y dirección vacía.
- No prometer servidores online: los hosts de autenticación están bloqueados; solo modo offline/solitario. Los errores de authlib/Realms son benignos si el juego llega al menú.

## Referencias

- `references/network.md` — hosts bloqueados/permitidos (incluidos los maven de loaders) y por qué se usa GitHub Actions.
- `references/multiversion.md` — scripts, tabla de instancias verificadas y flujo vanilla/moddeado.
- `references/troubleshooting.md` — errores vistos y solución.
