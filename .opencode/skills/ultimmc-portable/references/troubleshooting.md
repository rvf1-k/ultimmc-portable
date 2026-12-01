# Problemas vistos y soluciones

| Síntoma | Causa | Solución |
|---|---|---|
| `/lib/x86_64-linux-gnu/libm.so.6: version 'GLIBC_2.38' not found` | Binario compilado con glibc más nueva que Ubuntu 22.04. | Usar `~/minecraft/bin/ultimmc`, que invoca el loader portable de `~/minecraft/glibc`. |
| `Unable to access jarfile .../UltimMC/jars/JavaCheck.jar` | Loader copiado en la ruta equivocada. | El loader debe estar en `~/minecraft/UltimMC/bin/ld-linux-x86-64.so.2`. |
| `Error while parsing JSON response from InjectorEndpoint` | Falta `data/injectors/version.json`. | Descargar authlib-injector y dejar `download_url` apuntando al JAR local. |
| `NoSuchFileException: .../assets/objects/...` | Faltan objetos de assets; el host está bloqueado. | `seed-assets.py <version>` (usa workflow si hace falta). |
| `Instance update failed because: Component metadata update task failed...` | Botón *Launch* normal intenta `meta.multimc.org`, también en moddeadas. | Lanzar en offline: `--launch <id> --offline` o `jugar-instancia "<id>"`. |
| `No account selected for launch.` | No hay cuenta Local creada. | GUI → **Profiles** → **Manage Accounts** → **Add Local**. |
| `No assets index file "assets/indexes/legacy.json"` | Falta meta de la versión; el launcher no sabe qué índice usar. | `seed-game-files.py <version>` para crear el meta y descargar el índice correcto. |
| `Unrecognized user type: local`, error de propiedades de skin | Benigno con cuenta Local. | Ignorar; el menú carga igual. |
| `JoinServerOnLaunch=true` con dirección vacía | Instancia creada con servidor por defecto. | Poner `JoinServerOnLaunch=false` en `instance.cfg`. |
| Log del launcher | Antes `~/minecraft/logs/ultimmc.log`; ahora rota en `~/minecraft/data/UltimMC-*.log`. | Mirar el `UltimMC-*.log` con mtime más reciente. |
| `assets verificados: 194/3600` al sembrar 1.20.1 (histórico) | `seed-assets.py` elegía con `gh run list --limit 1` el run antiguo `46055494993` (índice 26) en vez del de 1.20.1. | Resuelto: `via_workflow()` espera un run con `createdAt` posterior al disparo y exige `success`. Hoy: 3600/3600 y 5149/5149. |
| `NoClassDefFoundError: org/lwjgl/system/MemoryUtil` al arrancar 1.20.1 | Faltaba el componente `org.lwjgl3` 3.3.1 declarado en `requires`. | `seed-game-files.py` siembra `requires` recursivamente; hay 67 librerías y `meta/org.lwjgl3/3.3.1.json`. Resuelto. |
| `UnsupportedClassVersionError` / bytecode major 69 en 26.3 o `neoforge-26.3` | Java 21 del sistema no ejecuta el JAR (major 69 = Java 25). | `add-instance.sh` instala Temurin 25 con `install-java.sh` y fija `JavaPath`, `OverrideJava=true`, `OverrideJavaLocation=true`. Resuelto. |
| `NoClassDefFoundError` de `net.fabricmc.intermediary` u otra dependencia al arrancar un loader | Falta alguna dependencia declarada en `requires` del loader. | `add-modded-instance.sh` siembra loader + dependencias; para una instancia existente, `seed-game-files.py <version> <uid>:<version>`. |
| Errores de authlib/Realms en `latest.log` | Hosts de autenticación/Realms bloqueados por la red. | Benigno si aparecen `Setting user: rvf1_k` y `Sound engine started`; ignorar para jugar offline. |

## Verificación rápida

```bash
~/minecraft/bin/verificar-versiones                 # tres vanilla; por defecto 0 fallos
MC_VERSIONS="fabric-1.20.1|forge-1.20.1|quilt-1.20.1|neoforge-26.3" \
  ~/minecraft/bin/verificar-versiones --check-only

grep -aE 'Setting user|Sound engine started|ERROR|Exception' \
  ~/minecraft/data/instances/<id>/.minecraft/logs/latest.log | tail -15
DISPLAY=:1 xdotool search --name '^Minecraft' getwindowname %@
```

`--check-only` omite el arranque del juego pero ejecuta los seeders (pueden lanzar workflow); sin esa opción el script borra `latest.log` y usa `pkill` sobre procesos Java. `MC_VERSIONS` en este script va separado por `|` (en `install.sh`, por espacios). Si el juego llegó al menú, deben aparecer `Setting user: <nombre>` y `Sound engine started`, y no hay `crash-reports/` nuevos.
