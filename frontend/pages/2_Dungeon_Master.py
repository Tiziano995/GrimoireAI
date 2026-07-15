# =============================================================================
# FRONTEND/PAGES/2_DUNGEON_MASTER.PY — Strumenti del Dungeon Master
# =============================================================================
# Due strumenti:
#   - Campagna: dal brief del DM genera una struttura narrativa completa.
#   - NPC: genera personaggi non giocanti con narrativa + blocco statistiche.
# =============================================================================

import _bootstrap  # noqa

import streamlit as st

from frontend.style import apply_theme
from frontend.common import init_session, render_sidebar
from frontend.i18n import t
from data import loader as L
from services.campaign import generate_campaign
from services.npc import generate_npc
from services.monster import generate_monster
from services.image_gen import generate_portrait, generate_map, is_available as images_available
from services import storage

st.set_page_config(page_title="Dungeon Master — GrimoireAI", page_icon="🧙", layout="wide")
apply_theme()

init_session()
lang, system = render_sidebar()
session_id = st.session_state["session_id"]

st.session_state.setdefault("dm_campaign", None)
st.session_state.setdefault("dm_campaign_id", None)
st.session_state.setdefault("dm_npc", None)
st.session_state.setdefault("dm_npc_portrait", None)
st.session_state.setdefault("dm_monster", None)
st.session_state.setdefault("dm_map", None)

st.title(t("dm_title", lang))

tab_camp, tab_npc, tab_monster, tab_map = st.tabs([
    t("tab_campaign", lang), t("tab_npc", lang),
    t("tab_monster", lang), t("tab_map", lang),
])


# ---------------------------------------------------------------------------
# Renderer del blocco statistiche NPC (gestisce dict flessibile)
# ---------------------------------------------------------------------------
def render_stat_block(stat: dict) -> None:
    """Mostra il stat_block dell'NPC distinguendo numeri, stringhe e liste."""
    scalars = {k: v for k, v in stat.items() if isinstance(v, (int, float))}
    strings = {k: v for k, v in stat.items() if isinstance(v, str)}
    lists = {k: v for k, v in stat.items() if isinstance(v, list)}
    dicts = {k: v for k, v in stat.items() if isinstance(v, dict)}

    if scalars:
        cols = st.columns(min(len(scalars), 6))
        for i, (k, v) in enumerate(scalars.items()):
            cols[i % len(cols)].metric(k.upper(), v)

    for k, v in strings.items():
        st.markdown(f"**{k.capitalize()}:** {v}")

    for k, items in lists.items():
        st.markdown(f"**{k.capitalize()}:**")
        for item in items:
            if isinstance(item, dict):
                title = item.get("name") or item.get("type") or ""
                rest = "  ·  ".join(f"*{ik}:* {iv}" for ik, iv in item.items() if ik != "name")
                st.markdown(f"- **{title}** — {rest}")
            else:
                st.markdown(f"- {item}")

    for k, sub in dicts.items():
        with st.expander(f"**{k.capitalize()}**"):
            for sk, sv in sub.items():
                st.markdown(f"**{sk}:** {sv}")


# ===========================================================================
# TAB 1 — CAMPAGNA
# ===========================================================================
with tab_camp:
    # --- Le mie Campagne (carica / elimina) ---
    saved_camps = storage.list_campaigns()
    with st.expander(f"{t('my_campaigns', lang)} ({len(saved_camps)})", expanded=False):
        if not saved_camps:
            st.caption(t("no_saves", lang))
        else:
            camp_opts = {f"{c['name']} — {c['subtitle']} ({c['saved_at']})": c["id"] for c in saved_camps}
            camp_label = st.selectbox(t("load", lang), list(camp_opts.keys()), key="camp_load_sel")
            camp_id = camp_opts[camp_label]
            lcc1, lcc2 = st.columns(2)
            with lcc1:
                if st.button(t("load", lang), key="camp_load_btn"):
                    st.session_state["dm_campaign"] = storage.load_campaign(camp_id)
                    st.session_state["dm_campaign_id"] = camp_id
                    st.session_state["dm_map"] = storage.load_image("campaigns", camp_id)
                    st.rerun()
            with lcc2:
                if st.button(t("delete", lang), key="camp_del_btn"):
                    storage.delete_campaign(camp_id)
                    st.rerun()

    brief = st.text_area(t("campaign_brief", lang), height=110, key="camp_brief")

    # Parametri del gruppo (per bilanciare i mostri) e struttura
    pc1, pc2, pc3, pc4 = st.columns(4)
    with pc1:
        num = st.slider(t("num_sessions", lang), 1, 6, 3, key="camp_num")
    with pc2:
        num_players = st.number_input(t("num_players", lang), 1, 8, 4, key="camp_players")
    with pc3:
        party_level = st.number_input(t("party_level", lang), 1, 20, 3, key="camp_partylvl")
    with pc4:
        num_monsters = st.number_input(t("num_monsters", lang), 0, 10, 4, key="camp_nmonsters")

    if st.button(t("generate_campaign", lang), type="primary", disabled=not brief):
        with st.spinner(t("loading", lang)):
            try:
                st.session_state["dm_campaign"] = generate_campaign(
                    brief=brief, num_sessions=int(num),
                    num_players=int(num_players), party_level=int(party_level),
                    num_monsters=int(num_monsters),
                    session_id=session_id, language=lang,
                    unit_system=st.session_state["unit_system"],
                )
                st.session_state["dm_campaign_id"] = None  # nuova, non salvata
                st.session_state["dm_map"] = None
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

    c = st.session_state["dm_campaign"]
    if c:
        st.markdown("---")
        st.markdown('<div class="parchment-card">', unsafe_allow_html=True)
        st.markdown(f"## 📜 {c.title}")
        st.markdown(f"**{t('setting', lang)}:** {c.setting}")
        st.markdown(f"**{t('plot_hook', lang)}:** {c.plot_hook}")

        cc1, cc2 = st.columns(2)
        with cc1:
            if c.factions:
                st.markdown(f"**{t('factions', lang)}:**")
                for f in c.factions:
                    st.markdown(f"- {f}")
        with cc2:
            st.markdown(f"**{t('villain', lang)}:** {c.villain}")

        if c.twists:
            st.markdown(f"**{t('twists', lang)}:**")
            for tw in c.twists:
                st.markdown(f"- 🎭 {tw}")
        st.markdown('</div>', unsafe_allow_html=True)

        if c.sessions:
            st.markdown(f"### {t('sessions', lang)}")
            for i, sess in enumerate(c.sessions, 1):
                with st.expander(f"{i}. {sess.title}"):
                    st.markdown(sess.summary)
                    if sess.scenes:
                        for sc in sess.scenes:
                            st.markdown(f"- 🎬 {sc}")
                    if sess.encounters:
                        for en in sess.encounters:
                            st.markdown(f"- ⚔️ {en}")

        # Bestiario della campagna (mostri bilanciati)
        if c.monsters:
            st.markdown(f"### 🐉 {t('bestiary', lang)}")
            for m in c.monsters:
                cr = f" · CR {m.challenge_rating}" if m.challenge_rating else ""
                with st.expander(f"**{m.name}** — {m.type}{cr}"):
                    st.markdown(m.description)
                    if m.tactics:
                        st.markdown(f"**{t('tactics', lang)}:** {m.tactics}")
                    if m.stat_block:
                        render_stat_block(m.stat_block)

        # Salva la campagna
        st.markdown("---")
        if st.button(t("save", lang), type="primary", key="camp_save"):
            cid = storage.save_campaign(c, item_id=st.session_state["dm_campaign_id"])
            st.session_state["dm_campaign_id"] = cid
            if st.session_state["dm_map"]:
                storage.save_image("campaigns", cid, st.session_state["dm_map"])
            st.success(t("saved_ok", lang))


# ===========================================================================
# TAB 2 — NPC
# ===========================================================================
with tab_npc:
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        races = [t("none_option", lang)] + L.get_race_names(lang) + [t("custom_option", lang)]
        r_choice = st.selectbox(t("race", lang), races, key="npc_race")
        if r_choice == t("custom_option", lang):
            npc_race = st.text_input(f"{t('race', lang)} ✏️", key="npc_race_custom")
        elif r_choice == t("none_option", lang):
            npc_race = ""
        else:
            npc_race = r_choice
    with col2:
        classes = [t("none_option", lang)] + L.get_class_names(lang) + [t("custom_option", lang)]
        c_choice = st.selectbox(t("class", lang), classes, key="npc_class")
        if c_choice == t("custom_option", lang):
            npc_class = st.text_input(f"{t('class', lang)} ✏️", key="npc_class_custom")
        elif c_choice == t("none_option", lang):
            npc_class = ""
        else:
            npc_class = c_choice
    with col3:
        npc_level = st.number_input(f"{t('level', lang)}/CR", min_value=0, max_value=30, value=0, key="npc_level")

    # Allineamento
    alignments = L.get_alignments(lang)
    a_labels = [t("none_option", lang)] + [a["name"] for a in alignments]
    a_choice = st.selectbox(t("alignment", lang), a_labels, key="npc_align")
    npc_align = "" if a_choice == t("none_option", lang) else a_choice

    npc_brief = st.text_area(t("npc_brief", lang), height=90, key="npc_brief")

    if st.button(t("generate_npc", lang), type="primary", disabled=not npc_brief):
        with st.spinner(t("loading", lang)):
            try:
                st.session_state["dm_npc"] = generate_npc(
                    brief=npc_brief, race=npc_race, npc_class=npc_class,
                    level=int(npc_level) if npc_level else None,
                    alignment=npc_align, session_id=session_id, language=lang,
                    unit_system=st.session_state["unit_system"],
                )
                st.session_state["dm_npc_portrait"] = None
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

    n = st.session_state["dm_npc"]
    if n:
        st.markdown("---")
        if st.session_state["dm_npc_portrait"]:
            st.image(st.session_state["dm_npc_portrait"], width=260, caption=n.name)
        st.markdown('<div class="parchment-card">', unsafe_allow_html=True)
        st.markdown(f"## {n.name}")
        st.markdown(f"**{n.race} · {n.role}**")
        st.markdown(f"**{t('appearance', lang)}:** {n.appearance}")
        st.markdown(f"**{t('personality', lang)}:** {n.personality}")
        st.markdown(f"**{t('motivation', lang)}:** {n.motivation}")
        st.markdown(f"**{t('secret', lang)}:** {n.secret}")
        st.markdown('</div>', unsafe_allow_html=True)

        if n.stat_block:
            st.markdown(f"### 📊 {t('stat_block', lang)}")
            render_stat_block(n.stat_block)

        # Ritratto dell'NPC
        if images_available():
            if st.button(t("generate_portrait", lang), key="npc_portrait_btn"):
                with st.spinner(t("loading", lang)):
                    try:
                        desc = f"{n.race} {n.role}, {n.appearance[:120]}"
                        st.session_state["dm_npc_portrait"] = generate_portrait(desc)
                        st.rerun()
                    except Exception as e:
                        st.error(f"{t('error', lang)}: {e}")
        else:
            st.caption(t("openai_required", lang))


# ===========================================================================
# TAB 3 — MOSTRI
# ===========================================================================
with tab_monster:
    mc1, mc2 = st.columns([3, 1])
    with mc1:
        mon_brief = st.text_area(t("monster_brief", lang), height=90, key="mon_brief")
    with mc2:
        mon_cr = st.text_input(t("challenge_rating", lang), key="mon_cr", placeholder="es. 1/2, 5")
        mon_type = st.text_input(t("creature_type", lang), key="mon_type")

    if st.button(t("generate_monster", lang), type="primary", disabled=not mon_brief):
        with st.spinner(t("loading", lang)):
            try:
                st.session_state["dm_monster"] = generate_monster(
                    brief=mon_brief, challenge_rating=mon_cr, creature_type=mon_type,
                    session_id=session_id, language=lang,
                    unit_system=st.session_state["unit_system"],
                )
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

    m = st.session_state["dm_monster"]
    if m:
        st.markdown("---")
        st.markdown('<div class="parchment-card">', unsafe_allow_html=True)
        cr = f" · CR {m.challenge_rating}" if m.challenge_rating else ""
        st.markdown(f"## 🐉 {m.name}")
        st.markdown(f"**{m.type} · {m.size}{cr} · {m.alignment}**")
        st.markdown(m.description)
        if m.tactics:
            st.markdown(f"**{t('tactics', lang)}:** {m.tactics}")
        st.markdown('</div>', unsafe_allow_html=True)
        if m.stat_block:
            st.markdown(f"### 📊 {t('stat_block', lang)}")
            render_stat_block(m.stat_block)


# ===========================================================================
# TAB 4 — MAPPA
# ===========================================================================
with tab_map:
    if not images_available():
        st.warning(t("openai_required", lang))
    map_desc = st.text_area(t("map_description", lang), height=90, key="map_desc",
                            placeholder="es. Un villaggio costiero con porto, taverna e faro su una scogliera")
    if st.button(t("generate_map", lang), type="primary",
                 disabled=not (map_desc and images_available())):
        with st.spinner(t("loading", lang)):
            try:
                st.session_state["dm_map"] = generate_map(map_desc)
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

    if st.session_state["dm_map"]:
        st.image(st.session_state["dm_map"], caption=t("tab_map", lang), use_container_width=True)
