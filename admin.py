"""Interface de gestion CRUD du catalogue."""
import streamlit as st
import admin_queries as aq

LABEL_NAMES = {"Film": "Films", "Personne": "Personnes", "Genre": "Genres", "Utilisateur": "Utilisateurs"}
REL_NAMES = {
    "JOUE_DANS": "JOUE_DANS — acteur → film",
    "REALISE": "REALISE — réalisateur → film",
    "A_GENRE": "A_GENRE — film → genre",
    "NOTE": "NOTE — utilisateur → film",
    "A_VU": "A_VU — utilisateur → film",
}


def node_name(row):
    year = f" ({row['annee']})" if row.get("annee") is not None else ""
    return f"{row['nom'] or 'Sans nom'}{year} · {row['id']}"


def select_node(rows, title, key):
    options = {r["id"]: r for r in rows}
    selected = st.selectbox(title, list(options), format_func=lambda i: node_name(options[i]), key=key)
    return options.get(selected)


def flash(message):
    st.session_state["flash"] = message
    st.rerun()


def write(run, query, message, count_key=None, empty_message=None, **params):
    try:
        result = run(query, **params)
        if not result or (count_key and not result[0].get(count_key)):
            st.warning(empty_message or "Aucune donnée modifiée. Vérifie que les éléments existent encore.")
            return
    except Exception as exc:
        st.error("L'opération a échoué. Les données n'ont pas été confirmées.")
        st.code(str(exc))
        return
    flash(message)


def fields(label, current=None):
    current = current or {}
    value = st.text_input("Titre du film" if label == "Film" else "Pseudo" if label == "Utilisateur" else "Nom",
                          value=current.get("nom") or "")
    year = None
    if label == "Film":
        year = st.number_input("Année de sortie", 1888, 2100, int(current.get("annee") or 2026), step=1)
    return value, year


def nodes_page(run):
    label = st.selectbox("Type de nœud", list(aq.LABELS), format_func=LABEL_NAMES.get, key="node_label")
    rows = run(aq.list_nodes(label))
    op = st.radio("Opération", ["Consulter", "Ajouter", "Modifier", "Supprimer"], horizontal=True, key="node_op")
    st.caption(f"{len(rows)} nœud(s) de type {label}")
    if op == "Consulter":
        if not rows:
            st.info("Aucun nœud de ce type.")
            return
        texte = st.text_input("Rechercher un nom ou un identifiant", key="node_filter").casefold()
        visible = [r for r in rows if texte in f"{r['nom']} {r['id']}".casefold()]
        table = [{"id": r["id"], "nom": r["nom"], **({"année": r["annee"]} if label == "Film" else {}), "relations": r["relations"]} for r in visible]
        st.dataframe(table, hide_index=True, use_container_width=True)
        if visible:
            selected = select_node(visible, "Consulter les propriétés", f"inspect_{label}")
            st.json(selected["proprietes"])
        return
    if op == "Ajouter":
        with st.form(f"new_{label}", clear_on_submit=True):
            name, year = fields(label)
            submit = st.form_submit_button("Créer le nœud", type="primary")
        if submit:
            try:
                props = aq.properties(label, name, year)
            except ValueError as exc:
                st.warning(str(exc))
                return
            write(run, aq.create_node(label), f"{label} créé : {name.strip()}", id=aq.make_id(label), props=props)
        return
    if not rows:
        st.info("Il faut d'abord créer un nœud de ce type.")
        return
    selected = select_node(rows, "Nœud à modifier" if op == "Modifier" else "Nœud à supprimer", f"target_{label}_{op}")
    if not selected:
        return
    if op == "Modifier":
        with st.form(f"edit_{label}_{selected['id']}"):
            name, year = fields(label, selected)
            submit = st.form_submit_button("Enregistrer les modifications", type="primary")
        if submit:
            try:
                props = aq.properties(label, name, year)
            except ValueError as exc:
                st.warning(str(exc))
                return
            write(run, aq.update_node(label), f"{label} modifié.", id=selected["id"], props=props)
    else:
        st.warning(f"La suppression de « {selected['nom']} » supprimera également ses {selected['relations']} relation(s). Elle est définitive.")
        with st.form(f"delete_{label}_{selected['id']}"):
            confirm = st.checkbox("Je confirme la suppression de ce nœud et de ses relations.")
            submit = st.form_submit_button("Supprimer définitivement")
        if submit:
            if not confirm:
                st.warning("Coche la case de confirmation.")
            else:
                write(run, aq.delete_node(label), f"{label} supprimé.", id=selected["id"])


def relations_page(run):
    relation = st.selectbox("Type de relation", list(aq.RELATIONS), format_func=REL_NAMES.get, key="rel_type")
    src, dst = aq.endpoints(relation)
    rows = run(aq.list_relations(relation))
    op = st.radio("Opération", ["Consulter", "Ajouter / modifier", "Supprimer"], horizontal=True, key="rel_op")
    st.caption(f"{len(rows)} relation(s) de type {relation}")
    if op == "Consulter":
        if rows:
            st.dataframe(rows, hide_index=True, use_container_width=True)
        else:
            st.info("Aucune relation de ce type.")
        return
    if op == "Ajouter / modifier":
        sources, targets = run(aq.list_nodes(src)), run(aq.list_nodes(dst))
        if not sources or not targets:
            st.info(f"Il faut au moins un nœud {src} et un nœud {dst}.")
            return
        left, right = st.columns(2)
        with left:
            a = select_node(sources, f"Départ ({src})", f"start_{relation}")
        with right:
            b = select_node(targets, f"Arrivée ({dst})", f"end_{relation}")
        if not a or not b:
            return
        st.code(f"({src})-[:{relation}]->({dst})", language="cypher")
        existing = next((r for r in rows if r["source_id"] == a["id"] and r["cible_id"] == b["id"]), None)
        if existing:
            st.info("Cette relation existe déjà. MERGE évite de créer un doublon.")
        with st.form(f"new_rel_{relation}_{a['id']}_{b['id']}"):
            params = {"source": a["id"], "cible": b["id"]}
            if relation == "NOTE":
                params["score"] = st.slider("Score / 10", 1, 10, int(existing["score"]) if existing and existing["score"] is not None else 8)
                st.caption("Noter un film le marque également comme vu.")
            submit = st.form_submit_button("Enregistrer la relation", type="primary")
        if submit:
            write(run, aq.put_relation(relation), f"Relation {relation} enregistrée.", count_key="total", **params)
        return
    if not rows:
        st.info("Aucune relation à supprimer.")
        return
    options = {(r["source_id"], r["cible_id"]): r for r in rows}
    pair = st.selectbox("Relation à supprimer", list(options),
                        format_func=lambda item: f"{options[item]['source']} [{item[0]}] → {options[item]['cible']} [{item[1]}]",
                        key=f"remove_rel_{relation}")
    if pair is None:
        return
    if relation == "A_VU":
        st.info("Une relation A_VU ne peut pas être supprimée tant qu'une NOTE existe pour ce couple.")
    elif relation == "NOTE":
        st.info("Supprimer la note conserve l'historique A_VU.")
    with st.form(f"delete_rel_{relation}_{pair[0]}_{pair[1]}"):
        confirm = st.checkbox("Je confirme la suppression de cette relation.")
        submit = st.form_submit_button("Supprimer la relation")
    if submit:
        if not confirm:
            st.warning("Coche la case de confirmation.")
        else:
            write(run, aq.delete_relation(relation), f"Relation {relation} supprimée.", count_key="total",
                  empty_message="Suppression impossible : relation absente ou film encore noté.", source=pair[0], cible=pair[1])


def render(run):
    st.subheader("Administration du graphe")
    st.caption("Gérer les données directement dans Neo4j. Usage local de démonstration, sans authentification.")
    section = st.radio("Gérer", ["Nœuds", "Relations"], horizontal=True, key="admin_section")
    try:
        if section == "Nœuds":
            nodes_page(run)
        else:
            relations_page(run)
    except Exception as exc:
        st.error("Impossible de récupérer les données d'administration.")
        st.code(str(exc))
