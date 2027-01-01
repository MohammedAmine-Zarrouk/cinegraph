"""CinéGraph — catalogue, collaborations, recommandations et CRUD."""
import os
import streamlit as st
from neo4j import GraphDatabase
import queries as q
import admin
from graph_view import graph_dot

st.set_page_config(page_title="CinéGraph", page_icon="🎬", layout="wide")


@st.cache_resource
def driver():
    return GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "cinegraph2026")),
    )


def run(query, **params):
    with driver().session(database="neo4j") as s:
        return s.run(query, **params).data()


def graphe(film):
    result = graph_dot(run(q.GRAPHE, film=film))
    if result:
        st.graphviz_chart(result)


def catalogue(user, genre_names):
    st.subheader("Explorer le catalogue")
    c1, c2 = st.columns([2, 1])
    with c1:
        texte = st.text_input("Rechercher un titre")
    with c2:
        genre = st.selectbox("Genre", ["Tous"] + [r["nom"] for r in genre_names])
    rows = run(q.CATALOGUE, texte=texte, genre="" if genre == "Tous" else genre)
    if not rows:
        st.info("Aucun film trouvé. Tu peux créer des films dans Administration.")
        return
    st.caption(f"{len(rows)} film(s)")
    st.dataframe([{k: v for k, v in r.items() if k != "id"} for r in rows],
                 hide_index=True, use_container_width=True)
    names = {r["id"]: f"{r['titre']} ({r['annee']})" for r in rows}
    film = st.selectbox("Choisir un film", list(names), format_func=names.get)
    details = run(q.DETAIL, film=film)
    if not details:
        st.warning("Ce film n'existe plus.")
        return
    f = details[0]
    st.header(f"{f['titre']} ({f['annee']})")
    st.write("**Réalisation :** " + (", ".join(f["realisateurs"]) or "Non renseignée"))
    st.write("**Distribution (extrait) :** " + (", ".join(f["acteurs"]) or "Non renseignée"))
    st.write("**Genres :** " + (", ".join(f["genres"]) or "Non renseignés"))
    st.subheader("Graphe du film")
    graphe(film)
    if not user:
        st.info("Crée un profil dans Administration pour noter les films.")
        return
    current = run("MATCH (:Utilisateur {id:$user})-[n:NOTE]->(:Film {id:$film}) RETURN n.score AS score", user=user, film=film)
    with st.form(f"note_{film}_{user}"):
        note = st.slider("Ma note / 10", 1, 10, int(current[0]["score"]) if current and current[0]["score"] is not None else 8)
        if st.form_submit_button("Marquer vu et noter", type="primary"):
            if run(q.NOTER, user=user, film=film, score=note):
                st.session_state["flash"] = "Note enregistrée dans Neo4j."
                st.rerun()
            else:
                st.warning("Le film ou le profil n'existe plus.")


def collaborations():
    st.subheader("Acteurs ayant joué ensemble")
    actors = run("MATCH (p:Personne)-[:JOUE_DANS]->(:Film) RETURN DISTINCT p.id AS id, p.nom AS nom ORDER BY nom")
    if not actors:
        st.info("Aucun acteur n'est encore lié à un film.")
        return
    names = {r["id"]: r["nom"] for r in actors}
    default = next((i for i, k in enumerate(names) if names[k] == "Leonardo DiCaprio"), 0)
    actor = st.selectbox("Acteur", list(names), index=default, format_func=names.get)
    rows = run(q.COACTEURS, acteur=actor)
    if not rows:
        st.info("Aucune collaboration trouvée.")
    else:
        st.dataframe(rows, hide_index=True, use_container_width=True)


def recommandations(user, users):
    st.subheader("Recommandations" + (" pour " + users[user] if user else ""))
    if not user:
        st.info("Crée un profil dans Administration pour recevoir des recommandations.")
        return
    st.write("Films non vus partageant des genres avec tes films notés au moins 8/10. Le score compte les genres communs distincts.")
    rows = run(q.RECOMMANDATIONS, user=user)
    if not rows:
        st.info("Aucun film correspondant à tes goûts. Note de nouveaux films ou enrichis le catalogue.")
    for r in rows:
        with st.container(border=True):
            a, b = st.columns([3, 1])
            a.markdown("**" + r["film"] + "**")
            b.metric("Genres communs", r["score"])
            st.write("Genres : " + ", ".join(r["genres"]))
            st.caption("Parce que tu as aimé : " + ", ".join(r["sources"]))


def main():
    st.title("🎬 CinéGraph")
    st.caption("Catalogue de films · Neo4j + Cypher")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    try:
        driver().verify_connectivity()
        stats = run("MATCH (f:Film) RETURN count(f) AS n")[0]["n"]
        personnes = run("MATCH (p:Personne) RETURN count(p) AS n")[0]["n"]
        relations = run("MATCH ()-[r]->() RETURN count(r) AS n")[0]["n"]
        utilisateurs = run("MATCH (u:Utilisateur) RETURN u.id AS id,u.pseudo AS pseudo ORDER BY u.pseudo")
        genre_names = run("MATCH (g:Genre) RETURN g.nom AS nom ORDER BY g.nom")
    except Exception as e:
        st.error("Impossible de lire Neo4j. Vérifie Docker, les identifiants et la base.")
        st.code(str(e))
        st.stop()
    a, b, c, d = st.columns(4)
    a.metric("Films", stats)
    b.metric("Personnes", personnes)
    c.metric("Genres", len(genre_names))
    d.metric("Relations", relations)
    users = {r["id"]: r["pseudo"] for r in utilisateurs}
    user = st.sidebar.selectbox("Profil de démonstration", list(users), format_func=users.get) if users else None
    page = st.sidebar.radio("Navigation", ["Catalogue", "Collaborations", "Recommandations", "Administration"])
    if not stats:
        st.info("Base sans film : crée ton premier film dans Administration ou utilise seed.py pour les données de démonstration.")
    try:
        if page == "Catalogue":
            catalogue(user, genre_names)
        elif page == "Collaborations":
            collaborations()
        elif page == "Recommandations":
            recommandations(user, users)
        else:
            admin.render(run)
    except Exception as exc:
        st.error("Une opération dans Neo4j a échoué.")
        st.code(str(exc))


if __name__ == "__main__":
    main()
