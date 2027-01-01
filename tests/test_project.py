"""Tests unitaires sans serveur Neo4j : python -m unittest discover -s tests -v."""
import csv
from pathlib import Path
import unittest
import admin_queries as aq
import graph_view as gv
import queries

ROOT = Path(__file__).resolve().parents[1]


class AdminTests(unittest.TestCase):
    def test_whitelist(self):
        for builder in (aq.list_nodes, aq.create_node, aq.update_node, aq.delete_node):
            with self.assertRaises(ValueError):
                builder("Film) DETACH DELETE n")
        for builder in (aq.list_relations, aq.put_relation, aq.delete_relation):
            with self.assertRaises(ValueError):
                builder("R] DELETE n")

    def test_properties(self):
        self.assertEqual(aq.properties("Film", '  Film "test"  ', 2024), {"titre": 'Film "test"', "annee": 2024})
        self.assertEqual(aq.properties("Utilisateur", " Alex "), {"pseudo": "Alex"})
        for args in (("Film", "", 2024), ("Film", "Test", 1800), ("Genre", "   ")):
            with self.assertRaises(ValueError):
                aq.properties(*args)

    def test_identifiers(self):
        for label, (prefix, _) in aq.LABELS.items():
            first, second = aq.make_id(label), aq.make_id(label)
            self.assertTrue(first.startswith(prefix + "_"))
            self.assertNotEqual(first, second)

    def test_all_node_queries(self):
        for label in aq.LABELS:
            self.assertIn(":" + label, aq.list_nodes(label))
            self.assertIn("$props", aq.create_node(label))
            self.assertIn("$id", aq.update_node(label))
            self.assertIn("DETACH DELETE n", aq.delete_node(label))

    def test_relation_invariants(self):
        for rel, (a, b) in aq.RELATIONS.items():
            self.assertIn(":" + a, aq.put_relation(rel))
            self.assertIn(":" + b, aq.put_relation(rel))
            self.assertIn("MERGE (a)-[r:" + rel + "]->(b)", aq.put_relation(rel))
            self.assertIn("DELETE lien", aq.delete_relation(rel))
        self.assertIn("SET r.score=$score", aq.put_relation("NOTE"))
        self.assertIn("MERGE (a)-[:A_VU]->(b)", aq.put_relation("NOTE"))
        self.assertIn("NOT EXISTS", aq.delete_relation("A_VU"))
        self.assertNotIn("A_VU", aq.delete_relation("NOTE"))


class GraphTests(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(gv.graph_dot([]))

    def test_isolated_film(self):
        graph = gv.graph_dot([{"film_id": "f1", "film": "Seul", "voisin_id": None}])
        self.assertIn('"Film:f1" [label="Seul"', graph)
        self.assertNotIn("->", graph)

    def test_directions_and_score(self):
        data = [
            {"film_id": "f1", "film": "Film test", "voisin_id": "p1", "voisin": "Jean", "label": "Personne", "relation": "JOUE_DANS", "note": None, "part_du_film": False},
            {"film_id": "f1", "film": "Film test", "voisin_id": "p1", "voisin": "Jean", "label": "Personne", "relation": "REALISE", "note": None, "part_du_film": False},
            {"film_id": "f1", "film": "Film test", "voisin_id": "g1", "voisin": "Drame", "label": "Genre", "relation": "A_GENRE", "note": None, "part_du_film": True},
            {"film_id": "f1", "film": "Film test", "voisin_id": "u1", "voisin": "Alex", "label": "Utilisateur", "relation": "NOTE", "note": 9, "part_du_film": False},
        ]
        dot = gv.graph_dot(data)
        self.assertEqual(dot.count('"Personne:p1" [label='), 1)
        self.assertIn('"Personne:p1" -> "Film:f1"', dot)
        self.assertIn('"Film:f1" -> "Genre:g1"', dot)
        self.assertIn('NOTE (9/10)', dot)
        self.assertIn("OPTIONAL MATCH", queries.GRAPHE)


class DataTests(unittest.TestCase):
    def read(self, file):
        with (ROOT / "data" / file).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_original_fixture(self):
        films, people, genres, users = [self.read(name) for name in ("films.csv", "personnes.csv", "genres.csv", "utilisateurs.csv")]
        self.assertEqual(sum(map(len, (films, people, genres, users))), 75)
        total = sum(len(self.read(name)) for name in ("casting.csv", "realisations.csv", "film_genres.csv")) + 2 * len(self.read("notes.csv"))
        self.assertEqual(total, 123)


if __name__ == "__main__":
    unittest.main()
