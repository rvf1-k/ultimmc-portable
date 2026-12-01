# Red: hosts y flujo de assets

## Hosts

Bloqueados en el centro educativo:

- `archive.org` (descarga oficial del sitio de UltimMC).
- `nightly.link`.
- `meta.multimc.org` (actualización de meta del launcher).
- `authserver.mojang.com` y `sessionserver.mojang.com`.
- `resources.download.minecraft.net` (objetos de assets).
- `piston-data.mojang.com` (JAR del cliente).

Permitidos / usados:

- `raw.githubusercontent.com` → meta de MultiMC (`MultiMC/meta-multimc`), incluidos índices de loaders.
- `piston-meta.mojang.com` → índices de assets.
- `launcher.mojang.com` → JAR del cliente (sustituye a `piston-data.mojang.com`).
- `libraries.minecraft.net` → librerías.
- GitHub Actions → descarga de assets y artefactos.
- `api.adoptium.net` → usado por `install-java.sh` para el JDK 25 portable de 26.x.
- `maven.fabricmc.net`, `maven.quiltmc.org` → loader y intermediary de Fabric/Quilt.
- `maven.minecraftforge.net`, `files.multimc.org` → Forge y ForgeWrapper.
- `maven.neoforged.net` → NeoForge.
- `authlib-injector.yushi.moe` → usado por `install.sh` para el JAR del autenticador local; no figura en la lista de hosts permitidos del contexto de red. Una vez descargado, queda en `data/injectors/` y no se necesita de nuevo.

## Consecuencias

1. El launcher oficial se tomó del artifact de `UltimMC/Launcher` en GitHub Actions, no del ZIP oficial.
2. El binario pide `GLIBC_2.38`; el sistema tiene 2.35. Se usa glibc portable en `~/minecraft/glibc` y el loader `ld-linux-x86-64.so.2` en `~/minecraft/UltimMC/bin`.
3. El botón *Launch* normal siempre intenta actualizar meta desde `meta.multimc.org` y falla, también en instancias moddeadas. Hay que lanzar en offline (`--offline`), que lee solo archivos locales.
4. La cuenta es `Local` (authlib-injector): sin Microsoft, sin contraseña y solo solitario. No funcionan skins Microsoft ni servidores con `online-mode=true`.
5. `seed-game-files.py` siembra los maven de loaders y sus dependencias; por eso las cinco instancias moddeadas arrancan sin consultar `meta.multimc.org`.

## Assets

Cada versión declara en su meta un `assetIndex` con `id` y `sha1`. El índice se guarda en `data/assets/indexes/<id>.json` y mapea nombres lógicos a hashes SHA-1. Los objetos se guardan en:

```
~/minecraft/data/assets/objects/<primeros 2 hex del hash>/<hash completo>
```

El launcher ejecuta `ReconstructAssets` y crea una vista en `data/assets/virtual/<id>` para que el juego acceda por nombre lógico. `limpiar-assets` puede borrar esas vistas con `--apply`, pero nunca los índices.

Cuando `resources.download.minecraft.net` está bloqueado, `seed-assets.py` lanza el workflow `fetch-assets.yml` con `index_name=<id>` e `index_sha1=<sha1>`. El workflow descarga los objetos en un runner de GitHub, los sube como `assets-core` y `assets-sounds`, y `gh run download` los trae al equipo. Siempre se verifican todos los SHA-1 antes de darlos por buenos. Si la red permite el host, la descarga es directa y no hace falta `gh`.

El bug histórico era elegir con `gh run list --limit 1` un run antiguo: el run `46055494993` (1.21.8) se copió en lugar del de 1.20.1. Ya está corregido en `via_workflow()`: espera un run con `createdAt` posterior al disparo y exige `conclusion == success`. Los runs correctos fueron `46465431207` (1.20.1) y `46466128133` (26.3); el resultado local es 3600/3600 y 5149/5149. No era un fallo del workflow.

Estado real de `data/assets/indexes/`: `26` (1.21.8, 4273/4273), `5` (1.20.1, 3600/3600) y `34` (26.3, 5149/5149), todos verificados por SHA-1. Existen `data/meta/net.minecraft/26.3.json`, `data/meta/org.lwjgl3/3.3.1.json` y los meta de los cinco loaders/dependencias instalados; el de `org.lwjgl3` evita consultas a `meta.multimc.org` en 1.20.1.
