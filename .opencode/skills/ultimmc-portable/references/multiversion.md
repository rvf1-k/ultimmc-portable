# Soporte multiversión y mod loaders

El mecanismo es genérico: cada versión se describe en un meta JSON con `mainJar`, `libraries`, `assetIndex` y, cuando aplica, `requires`. Los loaders añaden sus propios componentes con dependencias. La parametrización, `requires`, `mavenFiles`, `add-instance.sh`, `add-modded-instance.sh`, `install-java.sh`, `limpiar-assets`, `verificar-versiones`, `MC_VERSIONS` y los accesos generados están publicados en `main` (commits `764f500`, `90d9f1b` y el commit final de documentación y del verificador).

## Scripts del repo `ultimmc-portable`

| Script | Uso |
|---|---|
| `install.sh` | Instala launcher, glibc, `seed-*.py`, `add-instance.sh`, `add-modded-instance.sh`, `install-java.sh`, `limpiar-assets`, `verificar-versiones`, icono en `~/minecraft/icons/icon.png`, cfg y accesos. Acepta `MC_VERSIONS="1.20.1 26.3"` (separado por espacios) y genera `jugar-instancia` + `jugar-minecraft`. |
| `scripts/seed-game-files.py <version> [uid:version ...]` | `ensure_meta(uid, version)` desde GitHub, parcheo de `piston-data.mojang.com` a `launcher.mojang.com`, `client.jar`, librerías (`artifact`, classifiers, `mavenFiles` y formato legacy `name`+`url`), dependencias `requires` recursivas (resuelve versión desde `index.json` cuando no viene explícita, p. ej. intermediary de Fabric/Quilt), componentes extra e índice de assets, con SHA-1. `path_for()` prefiere `path`, luego coordenada Maven, conserva archivos sin `.jar` (ForgeWrapper-mmc6) y solo al final usa la URL. |
| `scripts/seed-assets.py <version>` | Lee el `assetIndex` del meta, descarga directa o vía GitHub Actions (run nuevo por `createdAt`, exige `success`) y verifica todos los objetos. |
| `scripts/fetch-assets.py` | Se ejecuta dentro del workflow; lee `index.json` (o `ASSET_INDEX`). **No** recibe `index_name`/`index_sha1`: esos son *inputs* del workflow usados por `curl` para generar `index.json`. |
| `.github/workflows/fetch-assets.yml` | Descarga `index.json` con los *inputs* y ejecuta `fetch-assets.py`; sube `assets-core` y `assets-sounds`. El *input* `mode` no es leído por el script (reservado). |
| `scripts/add-instance.sh <version> [nombre]` | Crea `instance.cfg` + `mmc-pack.json` **solo si no existen**, icono con fallback a `~/minecraft/icons/icon.png`, `JoinServerOnLaunch=false`, siembra la versión y, si el JAR tiene bytecode > 65, instala JDK 25 y fija `JavaPath`, `OverrideJava` y `OverrideJavaLocation`. |
| `scripts/add-modded-instance.sh <fabric\|forge\|quilt\|neoforge> <version> [nombre]` | Elige la versión del loader desde el índice de MultiMC en GitHub (Forge/NeoForge filtran por versión de Minecraft; Fabric/Quilt toman la release recomendada), llama a `add-instance.sh`, siembra loader y dependencias y actualiza `mmc-pack.json`: loader como `important` y dependencias como `dependencyOnly`. Nombre por defecto `<loader>-<version>`. |
| `scripts/install-java.sh [25]` | Descarga Temurin desde `api.adoptium.net` a `$MC_HOME/java` (sin sudo). Ya hay `jdk-25.0.5.1+2`. |
| `scripts/limpiar-assets.py` → `bin/limpiar-assets` | Instalado por `install.sh`. Sin `--apply` solo simula: modo huérfanos por defecto (0 objetos sobrantes) y `--version <v>` para los exclusivos de esa versión (1.20.1: 3384 objetos / 523,6 MB). `--apply` borra esos objetos y su vista `assets/virtual/<índice>`; nunca toca `indexes/`. |
| `scripts/verificar-versiones.sh` → `bin/verificar-versiones` | Instalado por `install.sh`. Lee IDs con `while read` (acepta espacios en `Minecraft 1.21.8`); por defecto comprueba las tres instancias vanilla. Comprueba el exit code de ambos seeders con `pipefail` (aunque usen `tail`): cualquier fallo cuenta como fallo y ya no da un “0 fallos” falso. Sin `--check-only` y sin `DISPLAY` es fallo explícito. `--check-only` **no arranca el juego, pero sí ejecuta los seeders** (pueden lanzar workflow); sin esa opción lanza/cierra cada juego, borra su `latest.log` y usa `pkill` sobre procesos Java. Su `MC_VERSIONS` va separado por `|`, distinto del formato de `install.sh`. |
| `bin/jugar-instancia <id>` | Generado por `install.sh` (la copia instalada fija `MC_HOME`); ejecuta `ultimmc --launch "<id>" --offline`. Sirve para vanilla y moddeadas. El source `scripts/jugar-instancia` respeta la variable de entorno. |
| `bin/jugar-minecraft` | Generado por `install.sh` como atajo a `Minecraft 1.21.8` mediante `jugar-instancia`. |

## Comandos

```bash
# Vanilla
~/minecraft/bin/add-instance.sh 1.20.1
~/minecraft/bin/add-instance.sh 26.3        # instala JDK 25 si hace falta
~/minecraft/bin/jugar-instancia "Minecraft 1.21.8"
~/minecraft/bin/jugar-instancia 1.20.1
~/minecraft/bin/jugar-instancia 26.3

# Mod loaders
~/minecraft/bin/add-modded-instance.sh fabric 1.20.1
~/minecraft/bin/add-modded-instance.sh fabric 1.21.8
~/minecraft/bin/add-modded-instance.sh forge 1.20.1
~/minecraft/bin/add-modded-instance.sh quilt 1.20.1
~/minecraft/bin/add-modded-instance.sh neoforge 26.3
~/minecraft/bin/jugar-instancia neoforge-26.3

# Instalación completa en una sola pasada
MC_VERSIONS="1.20.1 26.3" bash install.sh
```

Si la instancia ya existe (por ejemplo, creada desde la GUI):

```bash
~/minecraft/bin/seed-game-files.py <version>            # añade uid:version si hace falta
~/minecraft/bin/seed-assets.py <version>
~/minecraft/bin/jugar-instancia "<id>"
```

## Instancias verificadas

Todas arrancan offline con `Setting user: rvf1_k`, `Sound engine started` y 0 intentos a `meta.multimc.org`.

| Instancia | Minecraft | Componente principal | Java | Assets |
|---|---|---|---|---|
| `Minecraft 1.21.8` | 1.21.8 | vanilla (113 librerías) | `/usr/bin/java` (21) | 4273/4273, índice `26` |
| `1.20.1` | 1.20.1 | vanilla (67 librerías, `org.lwjgl3` 3.3.1) | `/usr/bin/java` (21) | 3600/3600, índice `5` |
| `26.3` | 26.3 | vanilla (114 librerías) | `~/minecraft/java/jdk-25.0.5.1+2/bin/java` (25) | 5149/5149, índice `34` |
| `fabric-1.20.1` | 1.20.1 | Fabric Loader 0.20.1 + intermediary | 21 | índice `5` |
| `fabric-1.21.8` | 1.21.8 | Fabric Loader 0.20.1 + intermediary | 21 | índice `26` |
| `forge-1.20.1` | 1.20.1 | Forge 47.4.28 | 21 | índice `5` |
| `quilt-1.20.1` | 1.20.1 | Quilt Loader 0.30.2 + intermediary | 21 | índice `5` |
| `neoforge-26.3` | 26.3 | NeoForge 26.3.0.0-beta | **25** | índice `34` |

`1.20.1` necesitaba `org.lwjgl3` 3.3.1 declarado en `requires`; sin él fallaba con `NoClassDefFoundError: org/lwjgl/system/MemoryUtil`. `26.3` y cualquier loader sobre 26.x son bytecode major 69: Java 21 del sistema no sirve; `add-instance.sh` detecta el major y fija el JDK portable. `_LAUNCHER_TEMP` es una carpeta vacía creada por el launcher.

## Consideraciones

- `data/meta/net.minecraft/index.json` contiene cientos de versiones; sembrar bajo demanda. Cada índice tiene 3000–5000 objetos (cientos de MB).
- Versiones muy antiguas usan índice `legacy`, ruta virtual `assets/virtual/legacy` y pueden necesitar Java 8/17 y librerías nativas con `classifiers`.
- Forge, Fabric, Quilt y NeoForge ya están cubiertos: no son solo componentes teóricos; hay cinco instancias moddeadas verificadas.
- Siempre lanzar en offline en esta red: el botón *Launch* normal aborta por `meta.multimc.org`.
- El nombre de jugador lo elige cada persona en la GUI; nunca se escribe un nombre fijo en los scripts.
