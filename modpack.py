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
    "wario": "Wario", "snake": "Snake", "ike": "Ike", "pzenigame": "Squirtle", "pfushigisou": "Ivysaur",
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
            name = re.sub(rf"(?i)(chara_\d+_{fighter}_){o}(\.)", rf"\g<1>{n}\2", parts[-1])
            name = re.sub(rf"(?i)(_{fighter}_c){o}(\.)", rf"\g<1>{n}\2", name)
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
    cfg = os.path.join(folder, "config.json")
    if os.path.exists(cfg):
        with open(cfg, encoding="utf-8-sig") as f:
            text = f.read()
        text = re.sub(rf"(?i)(/{fighter}/(?:[^\"]*/)?){old}(?=[/\"])", rf"\g<1>{new}", text)
        text = re.sub(rf"(?i)(_{fighter}_c){o}(\.)", rf"\g<1>{n}\2", text)
        text = re.sub(rf"(?i)(chara_\d+_{fighter}_){o}(\.)", rf"\g<1>{n}\2", text)
        with open(cfg, "w", encoding="utf-8") as f:
            f.write(text)
    return len(moves)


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
    if not gone:
        return
    state = tree.load()
    for n, st in state["mods"].items():
        if str(st.get("gamebanana")) in gone and st.get("enabled"):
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


def cmd_install(m, tree):
    data = load_list()
    say(f"== {data.get('pack', 'Modpack')}: {len(data['mods'])} skins ==")
    say("Cierra el juego antes de seguir. Las que ya tengas no se vuelven a bajar.\n")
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
            names, err = install_one(tree, e["gamebanana"], e["file_id"])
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
    apply_reslots(m, tree, data)
    retire(tree, data)
    report_conflicts(m, tree)
    say("\nAplicando los mods al juego (puede tardar unos minutos)...")
    m.apply(tree, log=say)
    say("\nListo. Abre el juego desde el launcher: las skins salen en sus slots al elegir personaje.")


def report_conflicts(m, tree):
    found = m.conflicts(tree)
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
    apply_reslots(m, tree, data)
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
