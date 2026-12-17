# Smash Ultimate Skin Modpack

Modpack de skins para [OpenSmash-Ultimate](https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate), el port nativo para PC de Super Smash Bros. Ultimate.

Este repositorio **no contiene ningún archivo del juego ni de los mods**. Solo trae:

- `skins.json`: la lista de skins, con el enlace de GameBanana de cada una, su personaje y su traje.
- `modpack.py`: el instalador. Usa el gestor de mods que trae OpenSmash para descargar cada skin desde GameBanana, activarla y aplicarla.
- `Instalar modpack.bat` y `Añadir skin.bat`: accesos directos para Windows.
- `generar_docs.py`: vuelve a generar `PERSONAJES.md` y `SKINS.md` a partir de `skins.json`.

Qué skin hay en cada traje de cada personaje (y cuáles siguen sin tocar): [PERSONAJES.md](PERSONAJES.md). La lista de skins por saga, en [SKINS.md](SKINS.md).

## Requisitos

- OpenSmash-Ultimate ya instalado y funcionando, con tu propia copia del juego.
- Conexión a internet (las skins se descargan de GameBanana).

## Instalar

1. Descarga este repositorio y pon la carpeta dentro de la de OpenSmash (por ejemplo `C:\Games\Opensmash\Modpack Skins\`).
2. Cierra el juego y haz doble clic en **Instalar modpack.bat**.
3. Abre el juego desde el launcher. Las skins salen en la pestaña MODS, cada una con su interruptor.

Si una descarga falla o se cuelga, el instalador la salta, sigue con las demás y al final dice cuáles reintentar. Al volver a ejecutarlo solo baja lo que falte.

## Arreglos automáticos

Después de descargar, el instalador ajusta algunas skins (una sola vez por skin, queda anotado en `mods\mods.json`):

- **Recortar trajes** (`strip` en `skins.json`): una skin que trae 8 trajes se queda solo con los que interesan. Así Queen (Makoto) sustituye a un traje de Sheik en vez de ocuparlos todos.
- **Mover de traje** (`reslot`): pasa la skin a un traje libre del personaje y corrige su parche de nombre.
- **Quitar sustituciones completas**: algunos mods traen la tabla de nombres entera (`msg_name.msbt`) o la base de datos de personajes entera (`ui_chara_db.prc`) de versiones antiguas del juego. Eso deja sin nombre los trajes alternativos de todos los luchadores, así que el instalador los quita y deja solo los parches pequeños.
- **Nombres propios** (`names`): a esas skins les pone su nombre en la selección de personaje con un parche que solo toca su traje.

## Añadir una skin

Haz doble clic en **Añadir skin.bat** y pega el enlace de GameBanana (`gamebanana.com/mods/...`). El script mira qué personaje y qué traje usa la skin antes de bajarla. Si choca con otra del pack y solo usa un traje, te ofrece moverla a uno libre.

## Cómo funcionan los trajes

`c00` es el traje por defecto y `c01`-`c07` los otros siete colores. Dentro de cada personaje, las skins están repartidas para no pisarse. Algunas vienen hechas para un traje ocupado: el instalador las mueve a uno libre renombrando sus archivos (campo `reslot` en `skins.json`). Las marcadas como `slots extra` (c08 en adelante) se añaden sin quitar ningún traje original.

## Créditos

Todas las skins son obra de sus autores en [GameBanana](https://gamebanana.com/games/6498). Este repositorio solo enlaza a ellas.
