#!/usr/bin/env python3
"""Modpack de skins para OpenSmash-Ultimate.

Usa el gestor de mods que trae OpenSmash (tools/mods.py) para descargar las skins de GameBanana,
activarlas y aplicarlas. La lista del pack está en skins.json, junto a este archivo.

  modpack.py install                 instala/actualiza todo lo de skins.json y lo aplica
  modpack.py add <enlace o id>       añade una skin nueva de GameBanana al pack (avisa si choca de slot)
  modpack.py list                    las skins del pack, por personaje
  modpack.py remove <nombre o id>    quita una skin del pack y de OpenSmash
  (todos aceptan --tree <carpeta de OpenSmash>; si no, la busca sola)
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.join(HERE, "skins.json")

# Nombre interno del juego -> nombre que ve la gente
FIGHTERS = {
    "mario": "Mario", "donkey": "Donkey Kong", "link": "Link", "samus": "Samus", "samusd": "Dark Samus",
    "yoshi": "Yoshi", "kirby": "Kirby", "fox": "Fox", "pikachu": "Pikachu", "luigi": "Luigi", "ness": "Ness",
    "captain": "Captain Falcon", "purin": "Jigglypuff", "peach": "Peach", "daisy": "Daisy", "koopa": "Bowser",
    "popo": "Ice Climbers", "nana": "Ice Climbers", "sheik": "Sheik", "zelda": "Zelda", "mariod": "Dr. Mario",
    "pichu": "Pichu", "falco": "Falco", "marth": "Marth", "lucina": "Lucina", "younglink": "Young Link",
    "ganon": "Ganondorf", "mewtwo": "Mewtwo", "roy": "Roy", "chrom": "Chrom", "gamewatch": "Mr. Game & Watch",
    "metaknight": "Meta Knight", "pit": "Pit", "pitb": "Dark Pit", "szerosuit": "Zero Suit Samus",
    "wario": "Wario", "snake": "Snake", "ike": "Ike", "pzenigame": "Squirtle", "pfushigisou": "Ivysaur", "ptrainer": "Pokémon Trainer",
    "plizardon": "Charizard", "diddy": "Diddy Kong", "lucas": "Lucas", "sonic": "Sonic", "dedede": "King Dedede",
    "pikmin": "Olimar", "lucario": "Lucario", "robot": "R.O.B.", "toonlink": "Toon Link", "wolf": "Wolf",
    "murabito": "Villager", "rockman": "Mega Man", "wiifit": "Wii Fit Trainer", "rosetta": "Rosalina & Luma",
    "littlemac": "Little Mac", "gekkouga": "Greninja", "miifighter": "Mii Brawler",
    "miiswordsman": "Mii Swordfighter", "miigunner": "Mii Gunner", "palutena": "Palutena", "pacman": "Pac-Man",
    "reflet": "Robin", "shulk": "Shulk", "koopajr": "Bowser Jr.", "duckhunt": "Duck Hunt", "ryu": "Ryu",
    "ken": "Ken", "cloud": "Cloud", "kamui": "Corrin", "bayonetta": "Bayonetta", "inkling": "Inkling",
    "ridley": "Ridley", "simon": "Simon", "richter": "Richter", "krool": "King K. Rool", "shizue": "Isabelle",
    "gaogaen": "Incineroar", "packun": "Piranha Plant", "jack": "Joker", "brave": "Hero", "buddy": "Banjo & Kazooie",
    "dolly": "Terry", "master": "Byleth", "tantan": "Min Min", "pickel": "Steve", "edge": "Sephiroth",
    "eflame": "Pyra / Mythra", "elight": "Pyra / Mythra", "demon": "Kazuya", "trail": "Sora",
}
SKIP_OTHER = {"kirby"}   # (muchas skins traen también el sombrero de Kirby copiando al personaje)


def say(text=""):
    print(text, flush=True)


def find_tree(arg):
    for c in [arg, os.path.dirname(HERE), HERE, r"C:\Games\Opensmash", r"C:\Games\OpenSmash"]:
        if c and os.path.isfile(os.path.join(c, "tools", "mods.py")):
            return os.path.abspath(c)
    sys.exit("No encuentro OpenSmash. Pon la carpeta del modpack dentro de la de OpenSmash o usa --tree <carpeta>.")


def load_list():
    with open(LIST, encoding="utf-8-sig") as f:
        return json.load(f)


def save_list(data):
    tmp = LIST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, LIST)


def flat(tree, pre=""):
    out = []
    items = enumerate(tree) if isinstance(tree, list) else (tree or {}).items()
    for k, v in items:
        k = str(k)
        if isinstance(v, str):
            out.append(pre + v)
        else:
            out += flat(v, pre + k + "/")
    return out


def slots_of(m, file_id):
    """(fighter interno, ['c01', ...], extra) de un archivo de GameBanana, leyendo la lista de su archivo."""
    data, _ = m.gamebanana_get(f"/File/{int(file_id)}")
    paths = [p.lower() for p in flat(data.get("_aArchiveFileTree"))]
    found = {}
    for p in paths:
        g = re.search(r"fighter/([a-z_]+)/model/[^/]+/c(\d\d)", p) or re.search(r"chara_\d_([a-z_]+)_(\d\d)\.", p)
        if g:
            found.setdefault(g.group(1), set()).add("c" + g.group(2))
    main = [f for f in found if f not in SKIP_OTHER] or list(found)
    fighter = max(main, key=lambda f: len(found[f])) if main else None
    slots = sorted(found.get(fighter, ()))
    return fighter, slots, any(int(s[1:]) >= 8 for s in slots)


def slot_set(text):
    """'c01,c02' -> {'c01','c02'}; 'c08-c15 (slots extra)' -> c08..c15."""
    out = set()
    for a, b in re.findall(r"c(\d\d)(?:-c(\d\d))?", text or ""):
        for n in range(int(a), int(b or a) + 1):
            out.add(f"c{n:02d}")
    return out


def mod_id(text):
    m = re.search(r"gamebanana\.com/(?:mods|skins)/(\d+)", text) or re.fullmatch(r"\s*(\d+)\s*", text)
    if not m:
        sys.exit(f"No entiendo '{text}'. Pega el enlace de la skin (https://gamebanana.com/mods/123456) o su número.")
    if "/skins/" in text:
        sys.exit("Ese enlace es del formato antiguo (/skins/). Abre la página y copia el enlace nuevo que empieza por gamebanana.com/mods/.")
    return int(m.group(1))


INTERNAL = {}
for _k, _v in FIGHTERS.items():
    INTERNAL.setdefault(_v, _k)


def _alias(fighter):
    """Nombres con que un luchador aparece en las rutas: Pyra/Mythra son tres (eflame, elight y element, con
    retratos _first/_only) y los Ice Climbers dos (popo, nana; retratos ice_climber)."""
    if fighter in ("eflame", "elight", "element"):
        return r"(?:eflame|elight|element)(?:_first|_only)?"
    if fighter in ("popo", "nana", "ice_climber"):
        return r"(?:popo|nana|ice_climber)"
    return re.escape(fighter)


def reslot_folder(folder, fighter, old, new):
    """Pasa una skin del traje `old` (c01) al `new` (c04) renombrando sus archivos: carpetas cXX, la UI
    (chara_N_<fighter>_XX) y los archivos de voz/efectos (_cXX.). Devuelve cuántos archivos ha movido."""
    o, n = old[1:], new[1:]
    moves = []
    for dp, _dirs, files in os.walk(folder):
        for f in files:
            rel = os.path.relpath(os.path.join(dp, f), folder).replace("\\", "/")
            parts = rel.split("/")
            parts = [new if p.lower() == old else p for p in parts[:-1]] + [parts[-1]]
            al = _alias(fighter)
            name = re.sub(rf"(?i)(chara_\d+_{al}_){o}(\.)", rf"\g<1>{n}\2", parts[-1])
            name = re.sub(rf"(?i)(_{al}_c){o}(\.)", rf"\g<1>{n}\2", name)
            new_rel = "/".join(parts[:-1] + [name])
            if new_rel != rel:
                moves.append((rel, new_rel))
    targets = {b.lower() for _a, b in moves}
    for dp, _dirs, files in os.walk(folder):   # (que la skin no traiga ya archivos en el traje de destino)
        for f in files:
            rel = os.path.relpath(os.path.join(dp, f), folder).replace("\\", "/")
            if rel.lower() in targets and rel not in {a for a, _b in moves}:
                raise SystemExit(f"La skin ya tiene archivos en {new}: no la muevo.")
    for a, b in moves:
        dst = os.path.join(folder, *b.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.replace(os.path.join(folder, *a.split("/")), dst)
    for dp, dirs, files in os.walk(folder, topdown=False):   # (carpetas que quedan vacías)
        if not dirs and not files and dp != folder:
            try:
                os.rmdir(dp)
            except OSError:
                pass
    fix_name_patches(folder, old, new)
    cfg = os.path.join(folder, "config.json")
    if os.path.exists(cfg):
        with open(cfg, encoding="utf-8-sig") as f:
            text = f.read()
        al = _alias(fighter)
        text = re.sub(rf"(?i)(/{al}/(?:[^\"]*/)?){old}(?=[/\"])", rf"\g<1>{new}", text)
        text = re.sub(rf"(?i)(_{al}_c){o}(\.)", rf"\g<1>{n}\2", text)
        text = re.sub(rf"(?i)(chara_\d+_{al}_){o}(\.)", rf"\g<1>{n}\2", text)
        with open(cfg, "w", encoding="utf-8") as f:
            f.write(text)
    return len(moves)


# Índice de cada luchador en la base de datos de personajes del juego (ui_chara_db): lo usan los parches
# de nombres. Sacado de los parches de mods instalados que apuntan a cada uno.
DB_INDEX = {"zelda": 19, "pitb": 33, "younglink": 25, "chrom": 29, "pacman": 58, "samus": 4, "fox": 8, "luigi": 10, "ness": 11, "koopa": 16, "sheik": 18, "ganon": 26,
            "metaknight": 31, "ike": 37, "wolf": 50, "ryu": 63, "cloud": 65, "krool": 71, "gaogaen": 74,
            "jack": 106, "master": 110, "pickel": 112, "edge": 113, "trail": 120}
NAME_BASE = 20   # (índices de nombre propios del pack: 20 + traje, lejos de los del juego y de otros mods)


def _db_files(folder):
    d = os.path.join(folder, "ui", "param", "database")
    return [os.path.join(d, f) for f in (os.listdir(d) if os.path.isdir(d) else [])
            if f.lower().startswith("ui_chara_db")]


def _is_binary(path):
    with open(path, "rb") as f:
        return not f.read(64).lstrip(b"\xef\xbb\xbf \r\n\t").startswith(b"<")


def fix_name_patches(folder, old, new):
    """Al mover una skin de traje: su parche de nombre (ui_chara_db.prcxml) apuntaba al traje viejo.
    El de texto se corrige (n01_index -> n04_index); uno binario no se puede editar y se quita
    (la skin sale con el nombre normal del luchador)."""
    o, n = old[1:], new[1:]
    for f in _db_files(folder):
        if _is_binary(f):
            os.remove(f)
            continue
        with open(f, encoding="utf-8-sig") as fh:
            text = fh.read()
        text2 = re.sub(rf'hash="n{o}_index"', f'hash="n{n}_index"', text)
        if text2 != text:
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(text2)


def sanitize_folder(folder):
    """Quita las sustituciones COMPLETAS de archivos que comparte todo el juego: la tabla de nombres
    (msg_name*.msbt) y la base de datos de personajes (ui_chara_db.prc, o un binario con nombre .prcxml).
    Vienen de versiones antiguas y, al sustituirlas enteras, dejan sin nombre los trajes de otros
    luchadores. Los parches pequeños (.xmsbt, .prcxml de texto, .prcx) se combinan y se quedan.
    Devuelve los archivos quitados."""
    gone = []
    msg = os.path.join(folder, "ui", "message")
    for f in (os.listdir(msg) if os.path.isdir(msg) else []):
        p = os.path.join(msg, f)
        if re.fullmatch(r"(?i)msg_name(\+[a-z_]+)?\.msbt", f) and os.path.getsize(p) > 100_000:
            os.remove(p)
            gone.append(f)
    for p in _db_files(folder):
        f = os.path.basename(p).lower()
        if (f == "ui_chara_db.prc" and os.path.getsize(p) > 20_000) or (f.endswith(".prcxml") and _is_binary(p)):
            os.remove(p)
            gone.append(os.path.basename(p))
    return gone


def strip_slots(folder, fighter, slots, paths=()):
    """Deja una skin de varios trajes solo con los que interesan: borra los archivos de `slots`
    (carpetas cXX, retratos chara_N_<luchador>_XX, voces _cXX) y las rutas de `paths`."""
    import shutil
    nums = {s[1:] for s in slots}
    for rel in paths:
        p = os.path.join(folder, *rel.split("/"))
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)
    # Pyra/Mythra son tres carpetas (eflame, elight y element, la de Rex) y sus retratos llevan _first/_only.
    alt = _alias(fighter)
    k = 0
    for dp, dirs, files in os.walk(folder, topdown=True):
        for d in list(dirs):
            if re.fullmatch(r"(?i)c\d\d", d) and d[1:] in nums and re.search(rf"/{alt.replace('(?:_first|_only)?', '')}/", dp.replace("\\", "/").lower() + "/"):
                shutil.rmtree(os.path.join(dp, d))
                dirs.remove(d)
                k += 1
        for f in files:
            m_ = re.search(rf"(?i)(?:chara_\d+_{alt}_|_{alt}_c)(\d\d)\.", f)
            if m_ and m_.group(1) in nums:
                os.remove(os.path.join(dp, f))
                k += 1
    return k


def prune_config(folder, slots):
    """Quita del config.json de ARCropolis las rutas de los trajes recortados: si sigue nombrando archivos que ya no
    están (p. ej. "new-dir-files" de c00 a c07 en una skin que se ha quedado con uno), el mod da error al aplicarse.
    Acepta las comas sueltas que traen algunos mods. Devuelve cuántas entradas ha quitado."""
    path = os.path.join(folder, "config.json")
    if not slots or not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    cfg = None
    # Algunos mods traen comas sueltas o les falta la llave final (el de la lata Monster de Young Link, las dos cosas).
    loose = re.sub(r",\s*([}\]])", r"\1", text)
    for t in (text, loose, loose.rstrip() + "}"):
        try:
            cfg = json.loads(t)
            break
        except ValueError:
            pass
    if cfg is None:
        return 0
    fixed = t is not text
    pat = re.compile(r"(?i)/c(%s)(?:/|$)" % "|".join(s[1:] for s in slots))
    gone = [0]

    def walk(v, keys=True):
        if isinstance(v, dict):
            out = {}
            for k, x in v.items():
                # En share-to-* la clave es el archivo original (puede ser de c00 aunque c00 se haya quitado):
                # solo se filtran sus destinos, y se quita la clave si se queda sin ninguno.
                share = keys and k.lower().startswith("share-to")
                if keys and not share and pat.search(k) and v is not cfg:
                    gone[0] += 1
                    continue
                y = walk(x, not share)
                if not keys and isinstance(x, list) and x and not y:
                    gone[0] += 1
                    continue
                out[k] = y
            return out
        if isinstance(v, list):
            keep = [walk(x) for x in v if not (isinstance(x, str) and pat.search(x))]
            gone[0] += len(v) - len(keep)
            return keep
        return v
    cfg = walk(cfg)
    if gone[0] or fixed:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    return gone[0] or int(fixed)


def write_names(folder, fighter, names):
    """Nombre propio para los trajes de una skin, como lo hacen los mods bien hechos: un parche de
    texto de la base de datos (nXX_index) y las etiquetas en msg_name.xmsbt. `names`: {"c01": "Queen"}."""
    idx = DB_INDEX.get(fighter)
    if idx is None:
        return False
    db = os.path.join(folder, "ui", "param", "database")
    os.makedirs(db, exist_ok=True)
    for f in _db_files(folder):
        os.remove(f)
    rows = "".join(f'    <hash40 index="{i}">dummy</hash40>\n' for i in range(idx))
    body = "".join(f'      <byte hash="n{s[1:]}_index">{NAME_BASE + int(s[1:])}</byte>\n' for s in sorted(names))
    with open(os.path.join(db, "ui_chara_db.prcxml"), "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="utf-8"?>\n<struct>\n  <list hash="db_root">\n' + rows +
                 f'    <struct index="{idx}">\n{body}    </struct>\n  </list>\n</struct>\n')
    msg = os.path.join(folder, "ui", "message")
    os.makedirs(msg, exist_ok=True)
    for f in os.listdir(msg):
        if re.fullmatch(r"(?i)msg_name.*\.x?msbt", f):
            os.remove(os.path.join(msg, f))
    ent = ""
    for s, name in sorted(names.items()):
        i = NAME_BASE + int(s[1:])
        esc = name.replace("&", "&amp;").replace("<", "&lt;")
        ent += (f'  <entry label="nam_chr1_{i:02d}_{fighter}">\n    <text>{esc}</text>\n  </entry>\n'
                f'  <entry label="nam_chr2_{i:02d}_{fighter}">\n    <text>{esc.upper()}</text>\n  </entry>\n')
    with open(os.path.join(msg, "msg_name.xmsbt"), "w", encoding="utf-16") as fh:
        fh.write('<?xml version="1.0" encoding="utf-16"?>\n<xmsbt>\n' + ent + "</xmsbt>\n")
    return True


FIX_VERSION = "2"   # (súbelo si cambian estos arreglos, para que se repitan en lo ya instalado)


VANILLA_PARTS = ("model.numatb", "model.nusktb", "model.nuhlpb", "model.xmb", "model.numshexb")


_ARC = []


def open_arc(tree, cfg=None):
    """El data.arc del juego, abierto con el lector de OpenSmash (tools/arc.py), o None si no se puede."""
    if not _ARC:
        try:
            sys.path.insert(0, os.path.join(tree.root, "tools"))
            import arc as arc_mod
            _ARC.append(arc_mod.Arc(cfg or os.path.join(tree.root, "dump", "modules", "romfs.cfg")))
        except Exception as x:   # (sin el juego preparado o sin las librerías: se deja para la próxima vez)
            say(f"No he podido abrir los archivos del juego ({x}).")
            _ARC.append(None)
    return _ARC[0]


def fill_from_vanilla(tree, folder, fighter, old, new):
    """Una skin que solo trae malla y texturas usa el resto del modelo (materiales, esqueleto...) del traje
    original del juego. Al moverla de traje cogería los del nuevo, que en muchos luchadores es otro modelo
    (Giorno de c03 a c06 en Joker: solo se veían los ojos). Copia esos archivos del traje de origen sacándolos
    del data.arc. Devuelve cuántos ha puesto, o None si no ha podido leer el juego."""
    k = 0
    for dp, _dirs, files in os.walk(folder):
        rel = os.path.relpath(dp, folder).replace("\\", "/")
        m_ = re.fullmatch(r"(?i)(fighter/[^/]+/model/[^/]+/)" + new, rel)
        if not m_ or "model.numdlb" not in [f.lower() for f in files]:
            continue
        have = {f.lower() for f in files}
        src = m_.group(1).lower() + old + "/"

        def put(name):
            arc = open_arc(tree)
            if arc is None:
                return None
            data = arc.get(src + name)
            if data:
                with open(os.path.join(dp, name), "wb") as f:
                    f.write(data)
                have.add(name)
                return 1
            return 0
        for name in VANILLA_PARTS:
            if name not in have:
                r = put(name)
                if r is None:
                    return None
                k += r
        # Y las texturas que nombran los materiales y la skin no trae: las del traje original (en el nuevo
        # pueden no estar, o ser de otro color; con Giorno el cuerpo salía negro).
        mats = [f for f in os.listdir(dp) if f.lower().endswith(".numatb")]
        for mat in mats:
            with open(os.path.join(dp, mat), "rb") as f:
                raw = f.read()
            for t in sorted(set(re.findall(rb"[A-Za-z0-9_]+_(?:col|nor|prm|emi|gao|bake|ink|spec)[A-Za-z0-9_]*", raw))):
                name = t.decode().lower() + ".nutexb"
                if name not in have:
                    r = put(name)
                    if r is None:
                        return None
                    k += r
    return k


def repair_configs(folder):
    """Arregla los config.json de ARCropolis que no son JSON válido (comas sueltas, falta la llave final): si no,
    ARCropolis se salta el archivo entero. Devuelve cuántos ha arreglado."""
    k = 0
    for dp, _dirs, files in os.walk(folder):
        if "config.json" not in files:
            continue
        path = os.path.join(dp, "config.json")
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
        try:
            json.loads(text)
            continue
        except ValueError:
            pass
        loose = re.sub(r",\s*([}\]])", r"\1", text)
        for t in (loose, loose.rstrip() + "}"):
            try:
                cfg = json.loads(t)
            except ValueError:
                continue
            with open(path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
            k += 1
            break
    return k


def prune_new_dir_files(folder, dry=False):
    """En "new-dir-files" del config.json, un traje normal (c00-c07) ya existe en el juego: listar ahí archivos que
    la skin no trae hace que ARCropolis los busque en ella y el traje se quede como el original (Mighty Peach en
    c03 nombraba los de c00 y GCN Striker Peach no se veía). Quita esos archivos. Devuelve cuántos."""
    path = os.path.join(folder, "config.json")
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8-sig") as f:
        try:
            cfg = json.load(f)
        except ValueError:
            return 0
    k = 0
    for key in [x for x in cfg if x.lower().replace("_", "-") == "new-dir-files"]:
        dirs = cfg[key]
        if not isinstance(dirs, dict):
            continue
        for d in list(dirs):
            m_ = re.fullmatch(r"(?i)fighter/([^/]+)/(c0[0-7])", d)
            if not m_ or not isinstance(dirs[d], list):
                continue
            model = os.path.join(folder, "fighter", m_.group(1), "model")
            if os.path.isdir(model) and any(os.path.isdir(os.path.join(model, p, m_.group(2))) for p in os.listdir(model)):
                continue   # (un traje que sí es de la skin: no se toca)
            # (solo modelos de otros trajes; los efectos de un traje los usa el plugin One Slot Effects)
            keep = [p for p in dirs[d] if not re.match(r"(?i)fighter/[^/]+/model/", p)
                    or os.path.exists(os.path.join(folder, *p.split("/")))]
            k += len(dirs[d]) - len(keep)
            if keep:
                dirs[d] = keep
            else:
                del dirs[d]
    if k and not dry:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    return k


def apply_fixes(m, tree, data):
    """Arreglos de después de instalar, una vez por skin (quedan anotados en mods.json):
    recortar trajes ("strip"), mover de traje ("reslot"), quitar sustituciones completas que rompen los
    nombres, corregir el parche de nombre de las ya movidas y poner nombres propios ("names")."""
    state = tree.load()
    for e in data["mods"]:
        fighter = INTERNAL.get(e.get("fighter"), "")
        for n, st in state["mods"].items():
            if str(st.get("gamebanana")) != str(e.get("gamebanana")):
                continue
            if e.get("file_id") and st.get("file_id") and str(st["file_id"]) != str(e["file_id"]):
                continue
            folder = os.path.join(tree.mods, n)
            if not os.path.isdir(folder):
                continue
            # (solo rutas: p. ej. efectos o música globales; con trajes y rutas, cambiar las rutas lo repite)
            want = ({"slots": e["strip"], "paths": e["strip_paths"]} if e.get("strip") and e.get("strip_paths")
                    else e.get("strip") or e.get("strip_paths"))
            if want and st.get("modpack_strip") != want:
                k = strip_slots(folder, fighter, e.get("strip", ()), e.get("strip_paths", ()))
                st["modpack_strip"] = want
                if e.get("strip"):
                    say(f"{e['title']}: quitados los trajes {', '.join(e['strip'])} ({k} archivos).")
                else:
                    say(f"{e['title']}: quitados los archivos que cambiaban a todos los trajes.")
            if e.get("strip") and st.get("modpack_cfgstrip") != e["strip"]:
                if prune_config(folder, e["strip"]):
                    say(f"{e['title']}: quitadas de su config.json las rutas de los trajes recortados.")
                st["modpack_cfgstrip"] = e["strip"]
            spec = e.get("reslot")
            if spec and st.get("modpack_reslot") != spec:
                old, new = spec.split(">")
                k = reslot_folder(folder, fighter, old, new)
                st["modpack_reslot"] = spec
                st["modpack_namefix"] = spec
                say(f"{e['title']}: movida de {old} a {new} ({k} archivos).")
            if spec and e.get("vanilla", True) and st.get("modpack_vanilla") != spec + "+tex":   # (también las movidas antes de que esto existiera)
                old, new = spec.split(">")
                k = fill_from_vanilla(tree, folder, fighter, old, new)
                if k is not None:
                    st["modpack_vanilla"] = spec + "+tex"
                if k:
                    say(f"{e['title']}: puestos {k} archivos del modelo original de {old} (materiales, esqueleto).")
            if spec and st.get("modpack_namefix") != spec:   # (movidas antes de que esto existiera)
                old, new = spec.split(">")
                fix_name_patches(folder, old, new)
                st["modpack_namefix"] = spec
            if not st.get("modpack_cfgok"):
                if repair_configs(folder):
                    say(f"{e['title']}: arreglado su config.json (no era JSON válido).")
                st["modpack_cfgok"] = True
            if not st.get("modpack_newdir"):
                k = prune_new_dir_files(folder)
                if k:
                    say(f"{e['title']}: quitados de su config.json {k} archivos que no trae (dejaban otro traje como el original).")
                st["modpack_newdir"] = True
            if st.get("modpack_fix") != FIX_VERSION:
                gone = sanitize_folder(folder)
                if gone:
                    say(f"{e['title']}: quitado {', '.join(gone)} (sustituía la tabla entera y dejaba sin nombre otros trajes).")
                if e.get("names") and write_names(folder, fighter, e["names"]):
                    say(f"{e['title']}: nombre en el juego -> " + ", ".join(f"{k} {v}" for k, v in e["names"].items()))
                st["modpack_fix"] = FIX_VERSION
    tree.save(state)


def apply_reslots(m, tree, data):
    """Las skins del pack con "reslot" ("c01>c04"): se mueven una vez (queda anotado en mods.json)."""
    state = tree.load()
    for e in data["mods"]:
        spec = e.get("reslot")
        if not spec:
            continue
        old, new = spec.split(">")
        fighter = INTERNAL.get(e.get("fighter"), "")
        for n, st in state["mods"].items():
            if str(st.get("gamebanana")) == str(e.get("gamebanana")) and st.get("modpack_reslot") != spec:
                k = reslot_folder(os.path.join(tree.mods, n), fighter, old, new)
                st["modpack_reslot"] = spec
                say(f"{e['title']}: movida de {old} a {new} ({k} archivos).")
    tree.save(state)


def retire(tree, data):
    """Apaga las skins que salieron del pack (lista "retired" de skins.json) si siguen instaladas."""
    gone = {str(x) for x in data.get("retired", [])}
    gone_files = {str(x) for x in data.get("retired_files", [])}
    if not gone and not gone_files:
        return
    state = tree.load()
    for n, st in state["mods"].items():
        if (str(st.get("gamebanana")) in gone or str(st.get("file_id")) in gone_files) and st.get("enabled"):
            st["enabled"] = False
            say(f"Apagada (ya no está en el pack): {n}")
    tree.save(state)


TIMEOUT = 600        # (segundos máximos por skin: descargar y descomprimir)
STALL = 120          # (segundos sin avanzar la descarga: se da por colgada)


def install_one(tree, mid, fid):
    """Instala una skin con el gestor de OpenSmash en un proceso aparte (mods.py gamebanana --json), para
    poder mostrar el progreso y cortarlo si se cuelga. Devuelve (nombres instalados, error o None)."""
    import subprocess
    import threading
    import time
    cmd = [sys.executable, os.path.join(tree.root, "tools", "mods.py"), "gamebanana", str(mid), "--file", str(fid),
           "--tree", tree.root, "--json"]
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace")
    last = [time.time()]
    prog = [0.0]
    lines = []

    def reader():
        for line in p.stdout:
            last[0] = time.time()
            lines.append(line.strip())
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if "progress" in msg:
                prog[0] = msg["progress"]
                print(f"\r   descargando... {int(msg['progress'] * 100):3d}%", end="", flush=True)
    t = threading.Thread(target=reader, daemon=True)
    t.start()
    start = time.time()
    while p.poll() is None:
        time.sleep(1)
        now = time.time()
        stalled = prog[0] < 0.999 and now - last[0] > STALL   # (descomprimir no escribe nada: ahí solo cuenta TIMEOUT)
        if now - start > TIMEOUT or stalled:
            p.kill()
            print()
            return [], "se ha colgado (sin avanzar), la salto"
    t.join(5)
    print("\r" + " " * 40 + "\r", end="")
    err = names = None
    for line in lines:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if "error" in msg:
            err = msg["error"]
        if str(msg.get("log", "")).startswith("installed: "):
            names = msg["log"][len("installed: "):].split(", ")
    if p.returncode or err or not names:
        return [], err or (lines[-1] if lines else f"código {p.returncode}")
    return names, None


PRESET_FULL, PRESET_ONLINE = "modpackskins", "online"


def write_presets(tree, data):
    """Los presets del launcher (config/launch_presets.json, botón de jugar con mods): "modpackskins" con todo el
    pack y "online" sin las skins que no son seguras online ("online": false) y con sus sustitutas ("online_only":
    true, que el instalador deja apagadas). Se rehacen en cada instalación; los demás presets no se tocan."""
    path = os.path.join(tree.root, "config", "launch_presets.json")
    blank = {"schema": 1, "default": None, "last": None, "applied": None, "base": None, "presets": []}
    try:
        with open(path, encoding="utf-8-sig") as f:
            cfg = json.load(f)
    except FileNotFoundError:
        cfg = blank
    except (OSError, ValueError):
        say("No he podido leer los presets del launcher (config/launch_presets.json): no los toco.")
        return
    if cfg.get("schema") != 1 or not isinstance(cfg.get("presets"), list):
        say("Los presets del launcher son de otra versión: no los toco.")
        return
    state = tree.load()
    order = state.get("order") or list(state["mods"])

    def folders(e):
        same = [n for n, st in state["mods"].items() if str(st.get("gamebanana")) == str(e.get("gamebanana")) and
                str(st.get("file_id", "")) == str(e.get("file_id", ""))]
        return [e["name"]] if e["name"] in same and len(same) > 1 else same

    full, online = set(), set()
    for e in data["mods"]:
        f = folders(e)
        if e.get("enabled", True) and not e.get("online_only"):
            full.update(f)
        if (e.get("enabled", True) or e.get("online_only")) and e.get("online", True) is not False:
            online.update(f)
    used = {p.get("id") for p in cfg["presets"]}
    for name, want in ((PRESET_FULL, full), (PRESET_ONLINE, online)):
        p = next((p for p in cfg["presets"] if p.get("name") == name), None)
        if p is None:
            i = 1
            while f"p{i}" in used:
                i += 1
            p = {"id": f"p{i}", "name": name}
            used.add(p["id"])
            cfg["presets"].append(p)
        p["mods"] = [n for n in order if n in want]
        p["code_patches"] = None   # (los pone el juego cuando un mod los necesita)
    ids = {p["id"] for p in cfg["presets"]}
    if cfg.get("default") not in ids:
        cfg["default"] = next(p["id"] for p in cfg["presets"] if p["name"] == PRESET_FULL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    say(f"Presets del launcher: \"{PRESET_FULL}\" ({len(full)} mods) y \"{PRESET_ONLINE}\" ({len(online)} mods).")


def cmd_install(m, tree):
    data = load_list()
    say(f"== {data.get('pack', 'Modpack')}: {len(data['mods'])} skins ==")
    say("Cierra el juego antes de seguir. Las que ya tengas no se vuelven a bajar.\n")
    import shutil
    if os.name == "nt" and not (shutil.which("7z") or any(os.path.exists(os.path.join(os.environ.get(v, ""), "7-Zip", "7z.exe"))
                                                         for v in ("ProgramFiles", "ProgramFiles(x86)"))):
        say("AVISO: no encuentro 7-Zip. Muchas skins vienen en .rar o .7z y sin él fallan al descomprimir.\n"
            "       Instálalo (gratis) desde https://www.7-zip.org y vuelve a abrir el instalador.\n")
    got = {"installed": [], "already": [], "missing": []}
    failed = []
    order = []
    todo = data["mods"]
    for i, e in enumerate(todo, 1):
        state = tree.load()
        same = [n for n, st in state["mods"].items() if str(st.get("gamebanana")) == str(e.get("gamebanana")) and
                str(st.get("file_id", "")) == str(e.get("file_id", ""))]
        have = e["name"] if e["name"] in state["mods"] else (same[0] if same else None)
        if have:
            got["already"].append(have)
            names = [have]
        else:
            say(f"[{i}/{len(todo)}] {e['title']} ({e.get('fighter', '')})")
            names, err = install_with_retry(tree, e)
            if err:
                say(f"   FALLO: {err}")
                failed.append(e["title"])
                continue
            got["installed"] += names
        state = tree.load()
        # (una skin que trae varias versiones en el mismo archivo: si "name" es una de ellas, solo esa
        # queda encendida y las demás apagadas, para que no se pisen en el mismo slot)
        variants = [n for n, st in state["mods"].items() if str(st.get("gamebanana")) == str(e.get("gamebanana")) and
                    str(st.get("file_id", "")) == str(e.get("file_id", ""))]
        if e["name"] in variants and len(variants) > 1:
            for n in variants:
                state["mods"][n]["enabled"] = n == e["name"] and bool(e.get("enabled", True))
            names = [e["name"]]
        else:
            for n in names:
                if n in state["mods"]:
                    state["mods"][n]["enabled"] = bool(e.get("enabled", True))
        tree.save(state)
        order += [n for n in names if n not in order]
    state = tree.load()
    state["order"] = order + [n for n in state["order"] if n not in order]
    tree.save(state)
    say(f"\n{len(got['installed'])} instaladas, {len(got['already'])} ya estaban, {len(failed)} fallidas.")
    if failed:
        say("No se han podido instalar (vuelve a ejecutar el instalador para reintentarlas): " + ", ".join(failed))
    apply_fixes(m, tree, data)
    retire(tree, data)
    report_conflicts(m, tree)
    write_presets(tree, data)
    say("\nAplicando los mods al juego (puede tardar unos minutos)...")
    m.apply(tree, log=say)
    say("\nListo. Abre el juego desde el launcher: las skins salen en sus slots al elegir personaje.")


def install_with_retry(tree, e):
    """install_one con reintentos. Si GameBanana corta por ir muy rápido, devuelve una página vacía o de
    error en vez de JSON (JSONDecodeError, 429): se espera un rato y se vuelve a probar. Una descarga
    incompleta (checksum) se repite enseguida."""
    import time
    waits = [60, 180]
    for attempt in range(len(waits) + 1):
        names, err = install_one(tree, e["gamebanana"], e["file_id"])
        if not err or attempt == len(waits):
            break
        text = str(err)
        if re.search(r"JSONDecodeError|Expecting value|429|Too Many|rate|temporar|timed? ?out|Connection", text, re.I):
            wait = waits[attempt]
            say(f"   GameBanana no responde bien ({text[:60]}): espero {wait} s y lo reintento...")
            time.sleep(wait)
        elif re.search(r"checksum|did not download whole", text, re.I):
            say("   La descarga llegó incompleta: lo reintento.")
            time.sleep(5)
        else:
            break
    time.sleep(1)   # (un respiro entre descargas para que GameBanana no nos bloquee)
    return names, err


MERGED = (".xmsbt", ".prcxml", ".prcx")   # (parches pequeños que ARCropolis combina: no se pisan)


def report_conflicts(m, tree):
    on = {n for n, st in tree.load()["mods"].items() if st.get("enabled", True)}
    found = []
    for c in m.conflicts(tree):   # (las apagadas, como las sustitutas del preset online, no pisan nada)
        mods_on = [n for n in c["mods"] if n in on]
        if len(mods_on) > 1 and not str(c["path"]).lower().endswith(MERGED):
            found.append(dict(c, mods=mods_on))
    if not found:
        say("Sin choques: ninguna skin pisa a otra.")
        return
    pairs = {}
    for c in found:
        pairs.setdefault(tuple(c["mods"]), []).append(c["path"])
    say(f"\nAVISO: {len(found)} archivos los cambian dos o más mods (gana el último del orden):")
    for mods_, paths in pairs.items():
        say(f"  - {' / '.join(mods_)}: {len(paths)} archivos (p. ej. {paths[0]})")


def cmd_add(m, tree, ref, file_id=None, saga=None, franchise=None):
    mid = mod_id(ref)
    prof, _ = m.gamebanana_get(f"/Mod/{mid}/ProfilePage")
    title = prof.get("_sName") or str(mid)
    files = [f for f in (prof.get("_aFiles") or []) if f]
    if not files:
        sys.exit(f"'{title}' no tiene archivos para descargar.")
    data = load_list()
    if any(str(e.get("gamebanana")) == str(mid) for e in data["mods"]):
        sys.exit(f"'{title}' ya está en el pack.")
    if file_id is None:
        if len(files) > 1:
            say(f"'{title}' tiene {len(files)} versiones:")
            for i, f in enumerate(files, 1):
                fi, sl, _x = slots_of(m, f["_idRow"])
                say(f"  {i}. {f['_sFile']}  ({', '.join(sl) or 'slots ?'})")
            pick = input("¿Cuál quieres? (número, Enter = 1): ").strip() or "1"
            f = files[int(pick) - 1]
        else:
            f = files[0]
    else:
        f = next((x for x in files if str(x["_idRow"]) == str(file_id)), None) or sys.exit(f"No hay archivo {file_id}")
    if f.get("_sAvResult") not in (None, "", "clean"):
        sys.exit(f"El antivirus de GameBanana marca {f['_sFile']} como '{f['_sAvResult']}'. No lo instalo.")
    internal, slots, extra = slots_of(m, f["_idRow"])
    fighter = FIGHTERS.get(internal, internal or "?")
    say(f"\n{title}  ->  {fighter}  {', '.join(slots) or '(slots no detectados)'}{'  [slots extra]' if extra else ''}")

    clash = []
    for e in data["mods"]:
        if e.get("fighter") == fighter:
            both = slot_set(e.get("slots")) & set(slots)
            if both:
                clash.append(f"{e['title']} ({', '.join(sorted(both))})")
    reslot = None
    if clash:
        say("¡Ojo! Choca con skins que ya tienes en el pack: " + "; ".join(clash))
        taken = set()
        for e in data["mods"]:
            if e.get("fighter") == fighter:
                taken |= slot_set(e.get("slots"))
        free = [f"c{k:02d}" for k in (1, 2, 3, 4, 5, 6, 7, 0) if f"c{k:02d}" not in taken]   # (c00, el traje por defecto, el último)
        if len(slots) == 1 and not extra and free and internal in FIGHTERS:
            say(f"Trajes libres de {fighter}: {', '.join(free)}")
            ans = input(f"¿La muevo a otro traje? (escribe uno, Enter = {free[0]}, n = no moverla): ").strip().lower()
            if ans != "n":
                target = ans or free[0]
                if target not in free:
                    sys.exit(f"{target} no está libre. Cancelado: no he cambiado nada.")
                reslot = f"{slots[0]}>{target}"
        if not reslot:
            say("Si sigues, la nueva tapará a esas en esos slots.")
            if input("¿Instalar igualmente? (s/N): ").strip().lower() not in ("s", "si", "sí", "y"):
                sys.exit("Cancelado: no he cambiado nada.")
    if saga is None:
        saga = "propia" if input("¿Es de la saga del personaje? (s/N): ").strip().lower() in ("s", "si", "sí", "y") else "crossover"

    say("Descargando de GameBanana...")
    names = m.gamebanana_install(tree, mid, f["_idRow"])
    state = tree.load()
    for n in names:
        state["mods"][n]["enabled"] = True
    tree.save(state)
    for n in names:
        entry = {"name": n, "enabled": True, "title": title, "gamebanana": mid, "file_id": f["_idRow"],
                 "fighter": fighter, "saga": saga, "franchise": franchise or "",
                 "slots": (reslot.split(">")[1] if reslot else ",".join(slots)) + (" (slots extra)" if extra else ""),
                 "url": f"https://gamebanana.com/mods/{mid}"}
        if reslot:
            entry["reslot"] = reslot
        data["mods"].append(entry)
    save_list(data)
    apply_fixes(m, tree, data)
    say(f"Añadida al pack ({os.path.basename(LIST)}).")
    report_conflicts(m, tree)
    say("\nAplicando los mods al juego...")
    m.apply(tree, log=say)
    say("Listo.")


def cmd_list():
    data = load_list()
    by = {}
    for e in data["mods"]:
        by.setdefault(e.get("fighter", "?"), []).append(e)
    for fighter in sorted(by):
        say(f"\n{fighter}")
        for e in by[fighter]:
            say(f"  {e.get('slots', ''):<22} {e['title']}  [{e.get('saga', '')}{': ' + e['franchise'] if e.get('franchise') else ''}]")
    say(f"\n{len(data['mods'])} skins en total.")


def cmd_remove(m, tree, ref):
    data = load_list()
    keep, gone = [], []
    for e in data["mods"]:
        (gone if ref.lower() in (e["name"].lower(), e["title"].lower(), str(e.get("gamebanana"))) else keep).append(e)
    if not gone:
        sys.exit(f"No hay ninguna skin '{ref}' en el pack (mira: modpack.py list).")
    state = tree.load()
    ids = {str(e.get("gamebanana")) for e in gone}
    for n, st in state["mods"].items():
        if n in {e["name"] for e in gone} or str(st.get("gamebanana")) in ids:
            m.remove_folder(os.path.join(tree.mods, n))
    tree.save(tree.load())
    data["mods"] = keep
    save_list(data)
    say("Quitada: " + ", ".join(e["title"] for e in gone))
    m.apply(tree, log=say)


def main():
    ap = argparse.ArgumentParser(description="Modpack de skins para OpenSmash-Ultimate")
    ap.add_argument("command", choices=["install", "add", "list", "remove"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--tree")
    ap.add_argument("--file", help="id del archivo concreto de GameBanana (si la skin tiene varios)")
    ap.add_argument("--saga", choices=["propia", "crossover"])
    ap.add_argument("--franchise", help="de qué saga viene la skin")
    a = ap.parse_args()
    if a.command == "list":
        return cmd_list()
    tree_dir = find_tree(a.tree)
    sys.path.insert(0, os.path.join(tree_dir, "tools"))
    import mods as m   # el gestor de mods de OpenSmash
    tree = m.Tree(tree_dir)
    try:
        if a.command == "install":
            cmd_install(m, tree)
        elif a.command == "add":
            ref = " ".join(a.args) or input("Pega el enlace de GameBanana de la skin: ")
            cmd_add(m, tree, ref, a.file, a.saga, a.franchise)
        elif a.command == "remove":
            cmd_remove(m, tree, " ".join(a.args) or input("¿Qué skin quito? (nombre o número de GameBanana): "))
    except m.Error as e:
        sys.exit(f"Error: {e}")
    except OSError as e:
        sys.exit(f"Error de red o de archivos: {e}")


if __name__ == "__main__":
    main()
