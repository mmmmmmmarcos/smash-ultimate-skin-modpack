#!/usr/bin/env python3
"""Regenera PERSONAJES.md y SKINS.md a partir de skins.json."""
import json, os, re
from modpack import slot_set

HERE = os.path.dirname(os.path.abspath(__file__))
ROSTER = ["Mario", "Donkey Kong", "Link", "Samus", "Dark Samus", "Yoshi", "Kirby", "Fox", "Pikachu", "Luigi", "Ness",
          "Captain Falcon", "Jigglypuff", "Peach", "Daisy", "Bowser", "Ice Climbers", "Sheik", "Zelda", "Dr. Mario",
          "Pichu", "Falco", "Marth", "Lucina", "Young Link", "Ganondorf", "Mewtwo", "Roy", "Chrom", "Mr. Game & Watch",
          "Meta Knight", "Pit", "Dark Pit", "Zero Suit Samus", "Wario", "Snake", "Ike", "Pokémon Trainer", "Diddy Kong",
          "Lucas", "Sonic", "King Dedede", "Olimar", "Lucario", "R.O.B.", "Toon Link", "Wolf", "Villager", "Mega Man",
          "Wii Fit Trainer", "Rosalina & Luma", "Little Mac", "Greninja", "Mii Brawler", "Mii Swordfighter", "Mii Gunner",
          "Palutena", "Pac-Man", "Robin", "Shulk", "Bowser Jr.", "Duck Hunt", "Ryu", "Ken", "Cloud", "Corrin",
          "Bayonetta", "Inkling", "Ridley", "Simon", "Richter", "King K. Rool", "Isabelle", "Incineroar",
          "Piranha Plant", "Joker", "Hero", "Banjo & Kazooie", "Terry", "Byleth", "Min Min", "Steve", "Sephiroth",
          "Pyra / Mythra", "Kazuya", "Sora"]


def tag(m):
    """Marca de las skins que cambian entre los presets del launcher."""
    if m.get("online_only"):
        return " *(solo en el preset online)*"
    if m.get("online") is False:
        return " *(no en el preset online)*"
    return ""


def main():
    d = json.load(open(os.path.join(HERE, "skins.json"), encoding="utf-8-sig"))
    by = {}
    for m in d["mods"]:
        by.setdefault(m["fighter"], []).append(m)
    unknown = [f for f in by if f not in ROSTER]
    assert not unknown, unknown

    def smap(f):
        s = {}
        for m in by.get(f, []):
            for x in sorted(slot_set(m["slots"])):
                s.setdefault(x, []).append(m)
        return s

    total = sum(1 for m in d["mods"] if not m.get("online_only"))
    done = [f for f in ROSTER if f in by]
    L = ["# Personajes y trajes del modpack", "",
         f"Qué hay en cada traje de cada personaje. {total} skins en {len(done)} de los {len(ROSTER)} personajes.", "",
         "- **c00** es el traje por defecto y **c01**-**c07** los otros siete colores.",
         "- **c08** en adelante son trajes nuevos que añade la skin, sin quitar ninguno original.",
         "- **— traje original —** significa que ese traje no está modificado: sale el del juego.",
         "- Cada skin enlaza a su página de GameBanana, con su autor.",
         "- El instalador crea dos presets en el launcher: **modpackskins** (todo el pack) y **online** (sin las skins",
         "  que no son seguras para jugar online, cambiadas por otras: las marcadas *(solo en el preset online)*).", "",
         "## Resumen", "", "| Personaje | Trajes con skin | Estado |", "|---|---|---|"]
    for f in ROSTER:
        sm = smap(f)
        b = sum(1 for k in range(8) if f"c{k:02d}" in sm)
        e = sum(1 for x in sm if int(x[1:]) >= 8)
        st = "Completo" if b == 8 else ("Sin modificar" if b == 0 and e == 0 else "A medias")
        anchor = re.sub(r"[^a-z0-9 -]", "", f.lower()).replace(" ", "-")
        L.append(f"| [{f}](#{anchor}) | {b}/8{f' + {e} extra' if e else ''} | {st} |")
    L.append("")
    for f in ROSTER:
        L += [f"## {f}", ""]
        if f not in by:
            L += ["Sin skins todavía: los 8 trajes son los originales.", ""]
            continue
        sm = smap(f)
        L += ["| Traje | Skin | Saga |", "|---|---|---|"]
        keys = [f"c{k:02d}" for k in range(8)] + sorted((x for x in sm if int(x[1:]) >= 8), key=lambda x: int(x[1:]))
        for x in keys:
            if x in sm:
                for m in sm[x]:
                    L.append(f"| {x} | [{m['title']}]({m['url']}){tag(m)} | {m.get('franchise', '')} |")
            else:
                L.append(f"| {x} | — traje original — | |")
        L.append("")
    open(os.path.join(HERE, "PERSONAJES.md"), "w", encoding="utf-8").write("\n".join(L))

    S = ["# Lista de skins", "",
         f"{total} skins de GameBanana, por personaje. Todo el mérito es de sus autores: cada nombre enlaza a la página del mod.", ""]
    for f in ROSTER:
        if f not in by:
            continue
        S += [f"## {f}", "", "| Traje | Skin | Saga |", "|---|---|---|"]
        for m in sorted(by[f], key=lambda x: x["slots"]):
            S.append(f"| {m['slots']} | [{m['title']}]({m['url']}){tag(m)} | {m.get('franchise', '')} |")
        S.append("")
    open(os.path.join(HERE, "SKINS.md"), "w", encoding="utf-8").write("\n".join(S))
    print(f"{total} skins, {len(done)} personajes con skins")


if __name__ == "__main__":
    main()
