"""Conversion des résultats Neo4j en graphe DOT."""
import json

def dotquote(s):
    return json.dumps(str(s), ensure_ascii=False)


def graph_dot(data):
    if not data:
        return None
    colors = {"Personne": "#B9D8FF", "Genre": "#FCE0A0", "Utilisateur": "#E3CBFF"}
    film = data[0]
    film_key = "Film:" + str(film["film_id"])
    lines = [
        "digraph G {",
        'graph [bgcolor="transparent", rankdir=LR];',
        'node [shape=box, style="rounded,filled", fontname="Arial"];',
        f'{dotquote(film_key)} [label={dotquote(film["film"])}, fillcolor="#B5EBD4"];',
    ]
    added = set()
    for r in data:
        if r["voisin_id"] is None:
            continue
        key = f'{r["label"]}:{r["voisin_id"]}'
        if key not in added:
            lines.append(f'{dotquote(key)} [label={dotquote(r["voisin"])}, fillcolor="{colors.get(r["label"], "#EEEEEE")}"];')
            added.add(key)
        label = r["relation"] + (f' ({r["note"]}/10)' if r["note"] is not None else "")
        start, end = (film_key, key) if r["part_du_film"] else (key, film_key)
        lines.append(f'{dotquote(start)} -> {dotquote(end)} [label={dotquote(label)}, fontsize=10];')
    return "\n".join(lines + ["}"])


