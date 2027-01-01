"""Requêtes d'administration. Seuls les labels/types connus sont interpolés.
Toutes les données saisies sont transmises en paramètres Cypher.
"""
from uuid import uuid4

LABELS = {
    "Film": ("f", "titre"),
    "Personne": ("p", "nom"),
    "Genre": ("g", "nom"),
    "Utilisateur": ("u", "pseudo"),
}
RELATIONS = {
    "JOUE_DANS": ("Personne", "Film"),
    "REALISE": ("Personne", "Film"),
    "A_GENRE": ("Film", "Genre"),
    "NOTE": ("Utilisateur", "Film"),
    "A_VU": ("Utilisateur", "Film"),
}


def spec(label):
    if label not in LABELS:
        raise ValueError("Label non autorisé.")
    return LABELS[label]


def endpoints(relation):
    if relation not in RELATIONS:
        raise ValueError("Type de relation non autorisé.")
    return RELATIONS[relation]


def make_id(label):
    return f"{spec(label)[0]}_{uuid4().hex}"


def properties(label, name, year=None):
    _, key = spec(label)
    name = name.strip()
    if not name:
        raise ValueError("Le nom ou le titre ne peut pas être vide.")
    result = {key: name}
    if label == "Film":
        if not isinstance(year, int) or not 1888 <= year <= 2100:
            raise ValueError("Année attendue : entre 1888 et 2100.")
        result["annee"] = year
    return result


def list_nodes(label):
    _, key = spec(label)
    return f"""MATCH (n:{label})
OPTIONAL MATCH (n)-[r]-()
RETURN n.id AS id, n.{key} AS nom, n.annee AS annee,
       properties(n) AS proprietes, count(r) AS relations
ORDER BY nom, id"""


def create_node(label):
    spec(label)
    return f"""CREATE (n:{label} {{id:$id}})
SET n += $props
RETURN n.id AS id"""


def update_node(label):
    spec(label)
    return f"""MATCH (n:{label} {{id:$id}})
SET n += $props
RETURN n.id AS id"""


def delete_node(label):
    spec(label)
    return f"""MATCH (n:{label} {{id:$id}})
WITH n, n.id AS id
DETACH DELETE n
RETURN id"""


def list_relations(relation):
    src, dst = endpoints(relation)
    return f"""MATCH (a:{src})-[r:{relation}]->(b:{dst})
RETURN a.id AS source_id, coalesce(a.nom,a.pseudo) AS source,
       b.id AS cible_id, coalesce(b.titre,b.nom) AS cible,
       r.score AS score
ORDER BY source, cible, source_id, cible_id"""


def put_relation(relation):
    src, dst = endpoints(relation)
    query = f"""MATCH (a:{src} {{id:$source}}), (b:{dst} {{id:$cible}})
MERGE (a)-[r:{relation}]->(b)"""
    if relation == "NOTE":
        query += "\nSET r.score=$score\nMERGE (a)-[:A_VU]->(b)"
    return query + "\nRETURN count(r) AS total"


def delete_relation(relation):
    src, dst = endpoints(relation)
    query = f"""MATCH (a:{src} {{id:$source}})-[r:{relation}]->(b:{dst} {{id:$cible}})"""
    if relation == "A_VU":
        # Invariant : un film noté est aussi considéré comme vu.
        query += "\nWHERE NOT EXISTS { MATCH (a)-[:NOTE]->(b) }"
    return query + "\nWITH collect(r) AS liens\nFOREACH (lien IN liens | DELETE lien)\nRETURN size(liens) AS total"
