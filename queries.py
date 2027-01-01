CATALOGUE = '''MATCH (f:Film)
WHERE toLower(f.titre) CONTAINS toLower($texte)
  AND ($genre = '' OR EXISTS { MATCH (f)-[:A_GENRE]->(:Genre {nom:$genre}) })
OPTIONAL MATCH (f)<-[n:NOTE]-(:Utilisateur)
RETURN f.id AS id, f.titre AS titre, f.annee AS annee,
       round(avg(n.score), 1) AS moyenne
ORDER BY f.titre'''
DETAIL = '''MATCH (f:Film {id:$film})
OPTIONAL MATCH (a:Personne)-[:JOUE_DANS]->(f)
WITH f, collect(DISTINCT a.nom) AS acteurs
OPTIONAL MATCH (r:Personne)-[:REALISE]->(f)
WITH f, acteurs, collect(DISTINCT r.nom) AS realisateurs
OPTIONAL MATCH (f)-[:A_GENRE]->(g:Genre)
RETURN f.titre AS titre, f.annee AS annee, acteurs, realisateurs,
       collect(DISTINCT g.nom) AS genres'''
COACTEURS = '''MATCH (a:Personne {id:$acteur})-[:JOUE_DANS]->(f:Film)
      <-[:JOUE_DANS]-(b:Personne)
WHERE a <> b
WITH b, count(DISTINCT f) AS films_communs,
     collect(DISTINCT f.titre) AS titres
RETURN b.nom AS acteur, films_communs, titres
ORDER BY films_communs DESC, acteur'''
RECOMMANDATIONS = '''MATCH (u:Utilisateur {id:$user})-[n:NOTE]->(f:Film)
      -[:A_GENRE]->(g:Genre)<-[:A_GENRE]-(c:Film)
WHERE n.score >= 8 AND NOT EXISTS { MATCH (u)-[:A_VU]->(c) }
WITH c, collect(DISTINCT g.nom) AS genres,
     collect(DISTINCT f.titre) AS sources, count(DISTINCT g) AS score
RETURN c.id AS id, c.titre AS film, genres, sources, score
ORDER BY score DESC, film LIMIT 10'''
NOTER = '''MATCH (u:Utilisateur {id:$user}), (f:Film {id:$film})
MERGE (u)-[n:NOTE]->(f) SET n.score=$score
MERGE (u)-[:A_VU]->(f)
RETURN n.score AS score'''
GRAPHE = '''MATCH (f:Film {id:$film})
OPTIONAL MATCH (f)-[r:JOUE_DANS|REALISE|A_GENRE|NOTE|A_VU]-(n)
RETURN f.id AS film_id, f.titre AS film, n.id AS voisin_id,
       coalesce(n.nom,n.pseudo,n.titre) AS voisin, labels(n)[0] AS label,
       type(r) AS relation, startNode(r) = f AS part_du_film,
       r.score AS note'''
