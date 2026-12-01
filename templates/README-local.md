# UltimMC + Minecraft en `~/minecraft`

Instalación lista para jugar **sin sudo**. Todo (launcher, datos, juegos, logs, JDK portable) está dentro de `~/minecraft`. Hay **tres instancias vanilla** (`Minecraft 1.21.8`, `1.20.1`, `26.3`) y **cinco con mod loader** (`fabric-1.20.1`, `fabric-1.21.8`, `forge-1.20.1`, `quilt-1.20.1`, `neoforge-26.3`), todas verificadas en modo offline.

## Cómo jugar

- **Menú Aplicaciones → "Jugar Minecraft 1.21.8"**: abre el juego directamente en modo offline.
- **Menú Aplicaciones → "UltimMC"**: abre el launcher para gestionar instancias, cuentas, mods, etc.
- Desde terminal:
  - `~/minecraft/bin/jugar-minecraft` → iniciar Minecraft 1.21.8.
  - `~/minecraft/bin/jugar-instancia "<id>"` → iniciar cualquier instancia, vanilla o moddeada.
  - `~/minecraft/bin/ultimmc` → abrir el launcher.

En esta red el botón **Launch** normal falla porque intenta contactar con `meta.multimc.org`. Hay que lanzar siempre en modo offline con los accesos anteriores.

## Crear tu cuenta local (primer arranque)

El instalador no crea ninguna cuenta: cada persona elige su propio nombre.

1. Abre `~/minecraft/bin/ultimmc` (acceso “UltimMC”).
2. En la barra superior pulsa **Profiles** → **Manage Accounts** (*Gestionar cuentas*).
3. Pulsa **Add Local** (*Añadir local*) y escribe el nombre con el que quieres jugar.
4. Confirma con **OK** y cierra el launcher.

Ya puedes jugar con cualquiera de las instancias. Es una cuenta *Local*: sin contraseña, sin Microsoft y solo en solitario. Tu mundo e inventario quedan ligados a ese nombre, así que no lo cambies después si quieres conservar la partida. En esta instalación de prueba el nombre es `rvf1_k`.

## Qué hay instalado

| Ruta | Contenido |
|---|---|
| `~/minecraft/bin/ultimmc` | Script que arranca UltimMC con el glibc portable (no necesita sudo). |
| `~/minecraft/bin/jugar-minecraft` | Atajo generado por `install.sh` para Minecraft 1.21.8 en offline. |
| `~/minecraft/bin/jugar-instancia` | Generado por `install.sh`; lanza cualquier instancia con `--offline` (la copia instalada fija `MC_HOME`). |
| `~/minecraft/bin/add-instance.sh` | Crea una instancia vanilla sin sobrescribir `instance.cfg`/`mmc-pack.json`, siembra `requires` y detecta bytecode Java 25. |
| `~/minecraft/bin/add-modded-instance.sh` | Crea instancias Fabric/Forge/Quilt/NeoForge; añade loader y dependencias al pack. |
| `~/minecraft/bin/install-java.sh` | Descarga Temurin 25 desde `api.adoptium.net` a `$MC_HOME/java` (sin sudo). |
| `~/minecraft/bin/limpiar-assets` | Instalado por `install.sh`. Sin `--apply` solo simula; con `--apply` borra objetos huérfanos o exclusivos de una versión y su vista virtual. Nunca toca los índices. |
| `~/minecraft/bin/verificar-versiones` | Instalado por `install.sh`. Comprueba archivos y arranque; detecta fallos de los seeders y la falta de `DISPLAY`; `--check-only` omite el juego pero ejecuta los seeders. |
| `~/minecraft/bin/seed-game-files.py` | Descarga/verifica meta, `client.jar`, librerías, `mavenFiles`, componentes `requires`/`uid:version` e índice de assets. |
| `~/minecraft/bin/seed-assets.py` | Descarga/verifica los assets de esa versión (descarga directa o GitHub Actions; espera un run nuevo y exige `success`). |
| `~/minecraft/UltimMC/` | Launcher oficial (build de GitHub Actions); el loader está en `bin/`. La glibc portable está en `~/minecraft/glibc/`. |
| `~/minecraft/java/jdk-25.0.5.1+2/` | JDK 25 portable que usan `26.3` y `neoforge-26.3`. |
| `~/minecraft/icons/icon.png` | Icono base para instancias creadas con `add-instance.sh`. |
| `~/minecraft/data/` | Configuración, meta, librerías, assets e instancias del juego. |
| `~/minecraft/data/UltimMC-*.log` | Logs del launcher (rota por ejecución); `~/minecraft/logs/` está vacío. Los logs del juego están en `data/instances/<id>/.minecraft/logs/latest.log`. |
| `~/.local/share/applications/` | Enlaces a los dos `.desktop` (los originales están en `~/minecraft`). |

## Detalles de la configuración

- **Cuenta:** `Local` (offline) con el nombre que elijas al abrir el launcher por primera vez. No usa Microsoft/Mojang, no pide contraseña y sirve para jugar en solitario. El autenticador local es `authlib-injector 1.2.8`, guardado en `~/minecraft/data/injectors/`.
- **Memoria:** mínimo 1024 MB, máximo 4096 MB.
- **Java:** `/usr/bin/java` (OpenJDK 21) para 1.20.1 y 1.21.8; **`~/minecraft/java/jdk-25.0.5.1+2/bin/java` (25) es obligatorio para `26.3` y `neoforge-26.3`**, con `OverrideJava=true` y `OverrideJavaLocation=true` en su `instance.cfg`. El bytecode de 26.x es major 69: Java 21 del sistema no sirve. `add-instance.sh` detecta el major y lo configura automáticamente, también cuando se crea una instancia moddeada sobre 26.x.
- **Idioma del launcher:** la plantilla trae `es_ES`, pero en esta instalación `data/ultimmc.cfg` tiene `Language=en_US`. El juego se ejecuta con `-Duser.language=en`.

## Añadir instancias

```bash
# Vanilla
~/minecraft/bin/add-instance.sh 1.20.1
~/minecraft/bin/add-instance.sh 26.3

# Mod loaders (nombre por defecto <loader>-<version>)
~/minecraft/bin/add-modded-instance.sh fabric 1.20.1
~/minecraft/bin/add-modded-instance.sh forge 1.20.1
~/minecraft/bin/add-modded-instance.sh quilt 1.20.1
~/minecraft/bin/add-modded-instance.sh neoforge 26.3

~/minecraft/bin/jugar-instancia "Minecraft 1.21.8"
~/minecraft/bin/jugar-instancia neoforge-26.3
```

## Instancias verificadas

Todas arrancan en offline: en sus `latest.log` aparecen `Setting user: rvf1_k` y `Sound engine started`, con 0 intentos a `meta.multimc.org`. Los archivos se verificaron por SHA-1.

| Instancia | Minecraft | Componente principal | Java | Assets |
|---|---|---|---|---|
| `Minecraft 1.21.8` | 1.21.8 | vanilla (113 librerías) | 21 | 4273/4273, índice `26` |
| `1.20.1` | 1.20.1 | vanilla (67, `org.lwjgl3` 3.3.1) | 21 | 3600/3600, índice `5` |
| `26.3` | 26.3 | vanilla (114 librerías) | **25** | 5149/5149, índice `34` |
| `fabric-1.20.1` | 1.20.1 | Fabric Loader 0.20.1 + intermediary | 21 | índice `5` |
| `fabric-1.21.8` | 1.21.8 | Fabric Loader 0.20.1 + intermediary | 21 | índice `26` |
| `forge-1.20.1` | 1.20.1 | Forge 47.4.28 | 21 | índice `5` |
| `quilt-1.20.1` | 1.20.1 | Quilt Loader 0.30.2 + intermediary | 21 | índice `5` |
| `neoforge-26.3` | 26.3 | NeoForge 26.3.0.0-beta | **25** | índice `34` |

## Verificación y limpieza

```bash
# Vanilla (por defecto, 0 fallos)
~/minecraft/bin/verificar-versiones

# Otras instancias: '|' como separador
MC_VERSIONS="fabric-1.20.1|forge-1.20.1|quilt-1.20.1|neoforge-26.3" \
  ~/minecraft/bin/verificar-versiones --check-only

# Simulación: 0 huérfanos; 1.20.1 tiene 3384 objetos exclusivos (523,6 MB)
~/minecraft/bin/limpiar-assets
~/minecraft/bin/limpiar-assets --version 1.20.1
~/minecraft/bin/limpiar-assets --apply
```

`--check-only` omite el arranque del juego, pero ejecuta los seeders (pueden lanzar workflow); sin esa opción el verificador lanza/cierra cada juego, borra su `latest.log` y usa `pkill` sobre procesos Java. Un fallo de cualquier seeder cuenta como fallo (con `pipefail`, aunque se use `tail`), y sin `--check-only` la ausencia de `DISPLAY` también es fallo explícito: ya no da un “0 fallos” falso. Las 8 instancias se comprueban con `MC_VERSIONS='Minecraft 1.21.8|1.20.1|26.3|fabric-1.20.1|fabric-1.21.8|forge-1.20.1|quilt-1.20.1|neoforge-26.3' DISPLAY=:0 ~/minecraft/bin/verificar-versiones` → `Resultado: 0 fallos`. `MC_VERSIONS` en este script va separado por `|`, mientras que en `install.sh` va separado por espacios.

## Limitaciones de la red de este centro

El proxy bloquea `archive.org`, `authserver.mojang.com`, `sessionserver.mojang.com`, `meta.multimc.org`, `resources.download.minecraft.net` y `piston-data.mojang.com`. Por eso:

- El launcher se obtuvo del artifact oficial de GitHub Actions (`UltimMC/Launcher`).
- Los archivos del juego se descargaron desde hosts permitidos (`raw.githubusercontent.com`, `piston-meta.mojang.com`, `launcher.mojang.com`, `libraries.minecraft.net`, GitHub), los maven de loaders (`maven.fabricmc.net`, `maven.quiltmc.org`, `maven.minecraftforge.net`, `files.multimc.org`, `maven.neoforged.net`) y el JDK 25 desde `api.adoptium.net`.
- Solo se puede jugar **offline / en solitario**. No funcionarán servidores con `online-mode=true`, skins de Microsoft ni el login con cuenta Microsoft/Mojang.
- Los errores de authlib/Realms en `latest.log` son benignos si el juego llega al menú.

## Mods y mundos

Sustituye `<id>` por cualquiera de las instancias de la tabla:

- Mods: `~/minecraft/data/instances/<id>/.minecraft/mods/`
- Mundos: `~/minecraft/data/instances/<id>/.minecraft/saves/`
- Resource packs: `~/minecraft/data/instances/<id>/.minecraft/resourcepacks/`

## Si algo falla

1. Abre una terminal y ejecuta `~/minecraft/bin/ultimmc` para ver errores.
2. Revisa el `~/minecraft/data/UltimMC-*.log` más reciente (ya no se usa `~/minecraft/logs/ultimmc.log`) y `~/minecraft/data/instances/<id>/.minecraft/logs/latest.log`.
3. Si faltan JAR, librerías, `requires`, `mavenFiles` o el asset index: `~/minecraft/bin/seed-game-files.py <version> [uid:version]`.
4. Si faltan assets: `~/minecraft/bin/seed-assets.py <version>`.
5. Si 1.20.1 dice `NoClassDefFoundError: org/lwjgl/system/MemoryUtil`, falta `org.lwjgl3`; el seeder ya lo siembra desde `requires`.
6. Si 26.3 o `neoforge-26.3` dice que el bytecode es major 69, usa `~/minecraft/bin/install-java.sh 25` y comprueba `JavaPath` en `instance.cfg`.
7. Si falta una dependencia del loader, usa `~/minecraft/bin/add-modded-instance.sh <loader> <version>` o siembra el componente con `uid:version`.
8. Para comprobar sin arrancar juegos: `~/minecraft/bin/verificar-versiones --check-only`.

## Repositorio de instalación

Todo se instaló desde `https://github.com/rvf1-k/ultimmc-portable`. El repo incluye `install.sh`, el launcher, el glibc portable, los scripts de versión/mod loaders y el workflow `fetch-assets.yml`. Código y documentación están publicados en `main` (commits `764f500`, `90d9f1b` y el commit final de documentación y del verificador). Para mantener el repo, `AGENTS.md` define las reglas y la skill del proyecto está en `.opencode/skills/ultimmc-portable/` (ID `ultimmc-portable`): es específica del repo y no se instala globalmente. Para reinstalar en otro ordenador:

```bash
git clone https://github.com/rvf1-k/ultimmc-portable.git
cd ultimmc-portable
MC_VERSIONS="1.20.1 26.3" bash install.sh
~/minecraft/bin/add-modded-instance.sh neoforge 26.3
```

Si la red permite el host de assets, `seed-assets.py` los baja directamente; si no, usa `gh` (`gh auth login`) con el repo indicado en `~/minecraft/data/assets-repo`. Si haces fork, cambia ese archivo por `tu-usuario/ultimmc-portable` o reinstala con `MC_ASSETS_REPO=tu-usuario/ultimmc-portable`.
