# Smash Ultimate Skin Modpack

Modpack de skins para [OpenSmash-Ultimate](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate), el port nativo para PC de Super Smash Bros. Ultimate.

Este repositorio **no contiene ningún archivo del juego ni de los mods**. Solo trae:

- `skins.json`: la lista de skins, con el enlace de GameBanana de cada una, su personaje y su traje.
- `modpack.py`: el instalador. Usa el gestor de mods que trae OpenSmash para descargar cada skin desde GameBanana, activarla y aplicarla.
- `Instalar modpack.bat` y `Añadir skin.bat`: accesos directos para Windows.

Qué skin hay en cada traje de cada personaje (y cuáles siguen sin tocar): [PERSONAJES.md](PERSONAJES.md). La lista de skins por saga, en [SKINS.md](SKINS.md).

## Requisitos

- OpenSmash-Ultimate ya instalado y funcionando, con tu propia copia del juego.
- Conexión a internet (las skins se descargan de GameBanana).

## Instalar

1. Descarga este repositorio y pon la carpeta dentro de la de OpenSmash (por ejemplo `C:\Games\Opensmash\Modpack Skins\`).
2. Cierra el juego y haz doble clic en **Instalar modpack.bat**.
3. Abre el juego desde el launcher. Las skins salen en la pestaña MODS, cada una con su interruptor.

Si una descarga falla o se cuelga, el instalador la salta, sigue con las demás y al final dice cuáles reintentar. Al volver a ejecutarlo solo baja lo que falte.

## Añadir una skin

Haz doble clic en **Añadir skin.bat** y pega el enlace de GameBanana (`gamebanana.com/mods/...`). El script mira qué personaje y qué traje usa la skin antes de bajarla. Si choca con otra del pack y solo usa un traje, te ofrece moverla a uno libre.

## Cómo funcionan los trajes

`c00` es el traje por defecto y `c01`-`c07` los otros siete colores. Dentro de cada personaje, las skins están repartidas para no pisarse. Algunas vienen hechas para un traje ocupado: el instalador las mueve a uno libre renombrando sus archivos (campo `reslot` en `skins.json`). Las marcadas como `slots extra` (c08 en adelante) se añaden sin quitar ningún traje original.

## Créditos

Todas las skins son obra de sus autores en [GameBanana](https://gamebanana.com/games/6498). Este repositorio solo enlaza a ellas.
