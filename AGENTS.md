# Instrucciones del repositorio

Este repo instala UltimMC + Minecraft en `~/minecraft`, sin sudo. La guía de uso está en `README.md` y `templates/README-local.md`.

## Skill del proyecto

- La skill reutilizable está en `.opencode/skills/ultimmc-portable/` (ID `ultimmc-portable`).
- Es **solo del proyecto**: no copiarla a `~/.config/opencode/skills`, `~/.claude/skills` ni `~/.agents/skills`.
- Cargarla con la herramienta `skill` (`id: ultimmc-portable`) antes de trabajar en instalación, versiones, mod loaders, assets o red.
- Si cambias scripts o documentación, actualiza también `SKILL.md` y `references/` dentro de la skill, además de los dos README.

## Reglas de trabajo

- Sin sudo: todo (launcher, datos, juegos, logs y JDK 25 portable) vive bajo `~/minecraft`.
- Lanzar siempre en modo offline (`--offline`): `meta.multimc.org` está bloqueado.
- El instalador no crea cuentas; cada persona crea la suya tipo `Local`. No prometer skins ni servidores Microsoft.
- Soporte multiversión bajo demanda; `26.3` y `neoforge-26.3` requieren Java 25 (major 69).
- Tras cada cambio: verificar con `~/minecraft/bin/verificar-versiones`, lanzar un subagente auditor, corregir incongruencias y hacer commit/push como `rvf1-k`.
- Borrar los artefactos temporales de GitHub Actions cuando los assets ya estén descargados.
