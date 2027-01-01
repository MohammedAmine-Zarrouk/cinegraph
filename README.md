# CinéGraph 2.0 — Catalogue de films et administration Neo4j

Application pédagogique locale : Neo4j 5.26, Cypher, Python et Streamlit.
La base initiale contient 16 films, 46 personnes, 10 genres et 3 profils,
soit 75 nœuds et 123 relations. Casting partiel, genres simplifiés,
profils et notes fictifs. Aucun service externe ni clé API nécessaire.

## 1. Mise à jour d'une installation existante (recommandé)

**Ne relance pas seed.py : il remettrait les notes d'origine et recréerait
les éléments d'exemple supprimés.**

1. Arrêter Streamlit avec Ctrl+C dans PowerShell.
2. Décompresser le nouveau ZIP dans un autre dossier.
3. Copier dans l'ancien dossier CineGraph ces cinq fichiers, en remplaçant
   app.py et queries.py :
   - app.py
   - queries.py
   - admin.py
   - admin_queries.py
   - graph_view.py
4. Depuis l'ancien dossier CineGraph (celui du compose.yaml), lancer :

```powershell
docker compose up -d
python -m streamlit run app.py
```

L'application est accessible à http://localhost:8501.
La base et le volume Docker existants ne sont pas remplacés.
Si la commande python n'est pas reconnue, essayer py.

## 2. Première installation

Prérequis : Python 3.10+ et Docker Desktop démarré.
Ouvrir PowerShell dans le dossier qui contient compose.yaml.

```powershell
docker compose up -d
python -m pip install -r requirements.txt
python seed.py
python -m streamlit run app.py
```

Attendre que Neo4j soit prêt avant l'import. En cas d'échec de connexion,
attendre et réessayer seed.py. Le script d'initialisation est conçu pour une
base de démonstration dédiée.

- Streamlit : http://localhost:8501
- Neo4j Browser : http://localhost:7474
- Serveur Bolt : bolt://localhost:7687
- Utilisateur : neo4j ; mot de passe : cinegraph2026

Les variables NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD permettent d'utiliser
une autre configuration. L'application utilise la base neo4j.
Les identifiants par défaut sont destinés uniquement à la démonstration locale.
La page Administration n'a pas de contrôle d'accès : ne pas exposer
cette application sur Internet en l'état.

## 3. Fonctionnalités

- Catalogue : recherche par titre/genre, fiche détaillée, graphe du film,
  notation et historique.
- Collaborations : acteurs ayant joué dans les mêmes films.
- Recommandations : films non vus, classés selon le nombre de genres
  communs distincts avec les films notés 8/10 ou plus.
- Administration :
  - consulter, créer, modifier et supprimer Film, Personne, Genre, Utilisateur ;
  - consulter, créer et supprimer JOUE_DANS, REALISE, A_GENRE, NOTE, A_VU ;
  - modifier la propriété score d'une relation NOTE ;
  - confirmation explicite avant suppression de nœud ou de relation.

Un identifiant immuable est généré lors de l'ajout d'un nœud. Les relations
sont gérées via leurs extrémités et leur type. MERGE évite les doublons
lors des écritures séquentielles de l'application. Une note implique A_VU ;
supprimer une note conserve l'historique. Pour supprimer A_VU, supprimer
d'abord la note éventuelle. DETACH DELETE supprime les relations d'un nœud
en même temps que le nœud.

## 4. Organisation du projet

| Fichier | Rôle |
|---|---|
| app.py | UI du catalogue, des collaborations et recommandations ; accès à Neo4j |
| admin.py | UI d'administration CRUD |
| admin_queries.py | Requêtes CRUD et validation des propriétés ; labels/types en liste blanche |
| graph_view.py | Construction du code DOT de Graphviz, avec titres des films |
| queries.py | Requêtes Cypher métier |
| base.cypher | Contraintes, nœuds et relations de démonstration |
| seed.py | Exécute les instructions d'initialisation |
| data/ | CSV sources ; l'import utilise les données intégrées dans base.cypher |
| compose.yaml | Démarrage du conteneur Neo4j et volume persistant |
| tests/ | Tests unitaires sans connexion serveur |

## 5. Démonstration CRUD devant le jury (3 minutes)

1. Administration → Nœuds → Films → Ajouter : "Film de démonstration",
   année 2025. Valider.
2. Revenir au Catalogue et rechercher ce titre. Son graphe contient
   le film seul jusqu'à création de liens.
3. Administration → Relations → A_GENRE → Ajouter / modifier :
   sélectionner le film et le genre Science-fiction.
4. Dans Catalogue, ouvrir le film : la nouvelle relation apparaît.
5. Administration → Nœuds → Films → Modifier : changer le titre du film.
6. Noter le film (9/10) avec un profil de démonstration. Revenir
   aux recommandations. La note et l'historique sont stockés dans Neo4j.
7. Administration → Nœuds → Films → Supprimer : sélectionner uniquement
   le film de démonstration ; confirmer. Le film et ses liens disparaissent.

Les opérations peuvent également être vérifiées indépendamment dans Neo4j Browser :

```cypher
MATCH (f:Film)
RETURN f.id, f.titre, f.annee
ORDER BY f.titre;
```

```cypher
MATCH (a)-[r]->(b)
RETURN a,r,b
LIMIT 150;
```

## 6. Tests et limites

Depuis le dossier CineGraph :

```powershell
python -m unittest discover -s tests -v
```

Les tests unitaires couvrent la construction des requêtes d'administration,
les validations de saisie, les identifiants, la représentation DOT et
les effectifs du jeu de données initial. Ils ne remplacent pas un test en
conditions réelles sur Neo4j. L'exécution complète de cette version dans
Docker/Streamlit n'a pas été vérifiée dans l'environnement de création.

Pour arrêter : Ctrl+C dans Streamlit, puis docker compose down (sans -v).
Ne pas supprimer le volume Docker si tu souhaites conserver les données.
## Aperçu

### Catalogue & recherche
![Interface Catalogue CinéGraph](assets/catalogue.png)

### Graphe du film (Neo4j)
![Visualisation du graphe CinéGraph](assets/graphe.png)
