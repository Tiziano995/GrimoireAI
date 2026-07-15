# =============================================================================
# FRONTEND/PAGES/3_GIOCATORE.PY — Strumenti del Giocatore
# =============================================================================
# Due strumenti:
#   - Scheda Personaggio: selettori (razza/classe/livello/sottoclasse/
#     allineamento) → generazione → visualizzazione completa.
#   - Consulente Incantesimi: domande sugli incantesimi via RAG.
#
# I selettori sono popolati dai JSON tramite data/loader, già tradotti.
# =============================================================================

import _bootstrap  # noqa

from collections import defaultdict

import streamlit as st

from frontend.style import apply_theme
from frontend.common import init_session, render_sidebar
from frontend.i18n import t
from data import loader as L
from services.character_sheet import generate_character, level_up_character
from services.spell_advisor import explain_spells
from services.image_gen import generate_portrait, is_available as images_available
from services import storage

st.set_page_config(page_title="Giocatore — GrimoireAI", page_icon="⚔️", layout="wide")
apply_theme()

init_session()
lang, system = render_sidebar()
session_id = st.session_state["session_id"]

st.session_state.setdefault("player_sheet", None)
st.session_state.setdefault("player_spell_answer", None)
st.session_state.setdefault("player_char_id", None)      # id del salvataggio corrente
st.session_state.setdefault("player_portrait", None)     # byte del ritratto

st.title(t("player_title", lang))

tab_char, tab_spell = st.tabs([t("tab_character", lang), t("tab_spells", lang)])

# ===========================================================================
# TAB 1 — SCHEDA PERSONAGGIO
# ===========================================================================
with tab_char:
    # --- I miei Personaggi (caricamento / level-up / eliminazione) ---
    saved = storage.list_characters()
    with st.expander(f"{t('my_characters', lang)} ({len(saved)})", expanded=False):
        if not saved:
            st.caption(t("no_saves", lang))
        else:
            options = {f"{c['name']} — {c['subtitle']} ({c['saved_at']})": c["id"] for c in saved}
            chosen_label = st.selectbox(t("load", lang), list(options.keys()), key="pc_load_sel")
            chosen_id = options[chosen_label]
            lc1, lc2, lc3 = st.columns(3)
            with lc1:
                if st.button(t("load", lang), key="pc_load_btn"):
                    st.session_state["player_sheet"] = storage.load_character(chosen_id)
                    st.session_state["player_char_id"] = chosen_id
                    st.session_state["player_portrait"] = storage.load_image("characters", chosen_id)
                    st.rerun()
            with lc2:
                lvl_target = st.number_input(t("new_level", lang), 2, 20, key="pc_levelup_target")
            with lc3:
                if st.button(t("level_up", lang), key="pc_levelup_btn"):
                    with st.spinner(t("loading", lang)):
                        try:
                            current = storage.load_character(chosen_id)
                            evolved = level_up_character(
                                current, int(lvl_target), session_id=session_id,
                                language=lang, unit_system=st.session_state["unit_system"],
                            )
                            st.session_state["player_sheet"] = evolved
                            st.session_state["player_char_id"] = chosen_id  # stesso PG
                            storage.save_character(evolved, item_id=chosen_id)
                            st.success(f"{evolved.name} → Lv {evolved.level}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"{t('error', lang)}: {e}")
            if st.button(t("delete", lang), key="pc_delete_btn"):
                storage.delete_character(chosen_id)
                st.rerun()

    # --- Selettori principali ---
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        races = L.get_race_names(lang) + [t("custom_option", lang)]
        race_choice = st.selectbox(t("race", lang), races, key="pc_race")
        if race_choice == t("custom_option", lang):
            race = st.text_input(f"{t('race', lang)} ✏️", key="pc_race_custom")
        else:
            race = race_choice

    with col2:
        classes = L.get_class_names(lang) + [t("custom_option", lang)]
        class_choice = st.selectbox(t("class", lang), classes, key="pc_class")
        if class_choice == t("custom_option", lang):
            char_class = st.text_input(f"{t('class', lang)} ✏️", key="pc_class_custom")
        else:
            char_class = class_choice

    with col3:
        level = st.number_input(t("level", lang), min_value=1, max_value=20, value=1, key="pc_level")

    # --- Sottoclasse (solo se la classe ne ha e il livello è sufficiente) ---
    subclasses = L.get_subclasses(char_class) if char_class else []
    sub_min_level = L.subclass_level(char_class) if char_class else 99
    if subclasses and level >= sub_min_level:
        sub_options = [t("none_option", lang)] + subclasses + [t("custom_option", lang)]
        sub_choice = st.selectbox(t("subclass", lang), sub_options, key="pc_sub")
        if sub_choice == t("custom_option", lang):
            subclass = st.text_input(f"{t('subclass', lang)} ✏️", key="pc_sub_custom")
        elif sub_choice == t("none_option", lang):
            subclass = ""
        else:
            subclass = sub_choice
    else:
        subclass = ""

    # --- Allineamento (con descrizione) ---
    alignments = L.get_alignments(lang)
    align_labels = [t("none_option", lang)] + [a["name"] for a in alignments]
    align_choice = st.selectbox(t("alignment", lang), align_labels, key="pc_align")
    if align_choice != t("none_option", lang):
        desc = next((a["description"] for a in alignments if a["name"] == align_choice), "")
        st.caption(desc)
        alignment = align_choice
    else:
        alignment = ""

    # --- Note libere ---
    brief = st.text_area(f"{t('notes', lang)} {t('optional', lang)}", height=80, key="pc_brief")

    # --- Generazione ---
    can_gen = bool(race and char_class)
    if st.button(t("generate_character", lang), type="primary", disabled=not can_gen):
        with st.spinner(t("loading", lang)):
            try:
                sheet = generate_character(
                    race=race, char_class=char_class, level=int(level),
                    subclass=subclass, alignment=alignment, brief=brief,
                    session_id=session_id, language=lang,
                    unit_system=st.session_state["unit_system"],
                )
                st.session_state["player_sheet"] = sheet
                st.session_state["player_char_id"] = None     # PG nuovo, non ancora salvato
                st.session_state["player_portrait"] = None
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

    # -----------------------------------------------------------------------
    # VISUALIZZAZIONE SCHEDA
    # -----------------------------------------------------------------------
    s = st.session_state["player_sheet"]
    if s:
        st.markdown("---")
        # Ritratto, se generato
        if st.session_state["player_portrait"]:
            st.image(st.session_state["player_portrait"], width=280, caption=s.name)

        st.markdown('<div class="parchment-card">', unsafe_allow_html=True)

        sub_str = f" · {s.subclass}" if s.subclass else ""
        align_str = f" · {s.alignment}" if s.alignment else ""
        st.markdown(f"## ⚔️ {s.name}")
        st.markdown(f"**{s.race} · {s.character_class}{sub_str} · {t('level', lang)} {s.level} · {s.background}{align_str}**")

        # Caratteristiche
        st.markdown(f"### {t('abilities', lang)}")
        ab = s.abilities
        names = ["FOR", "DES", "COS", "INT", "SAG", "CAR"]
        vals = [ab.strength, ab.dexterity, ab.constitution, ab.intelligence, ab.wisdom, ab.charisma]
        cols = st.columns(6)
        for col, name, val in zip(cols, names, vals):
            mod = (val - 10) // 2
            sign = "+" if mod >= 0 else ""
            col.metric(name, val, f"{sign}{mod}")

        # Capacità di classe
        if s.class_features:
            st.markdown(f"### 🏹 {t('class_features', lang)}")
            for feat in s.class_features:
                with st.expander(f"**{feat.name}**"):
                    st.markdown(feat.description)

        # Tratti razziali
        if s.racial_traits:
            st.markdown(f"### 🧬 {t('racial_traits', lang)} — {s.race}")
            for tr in s.racial_traits:
                with st.expander(f"**{tr.name}**"):
                    st.markdown(tr.description)

        # Competenze e abilità
        cc1, cc2 = st.columns(2)
        with cc1:
            if s.proficiencies:
                st.markdown(f"**{t('proficiencies', lang)}:**")
                st.markdown("  ·  ".join(f"`{p}`" for p in s.proficiencies))
        with cc2:
            if s.skills:
                st.markdown(f"**{t('skills', lang)}:**")
                st.markdown("  ·  ".join(f"`{sk}`" for sk in s.skills))

        # Equipaggiamento
        if s.equipment:
            st.markdown(f"**{t('equipment', lang)}:**")
            st.markdown("  ·  ".join(f"`{it}`" for it in s.equipment))

        # Incantesimi raggruppati per livello
        if s.spells:
            st.markdown(f"### ✨ {t('spells', lang)}")
            by_level = defaultdict(list)
            for sp in s.spells:
                by_level[sp.level].append(sp)
            for lvl in sorted(by_level):
                group = by_level[lvl]
                label = (f"🌟 {t('cantrips', lang)} ({len(group)})" if lvl == 0
                         else f"📖 {t('level', lang)} {lvl} ({len(group)})")
                with st.expander(label, expanded=(lvl == 0)):
                    for sp in group:
                        st.markdown(f"#### {sp.name}")
                        meta = [x for x in [sp.school, sp.casting_time, sp.spell_range, sp.duration] if x]
                        if meta:
                            st.caption("  ·  ".join(meta))
                        if sp.components:
                            st.caption(f"Componenti: {sp.components}")
                        st.markdown(sp.description)

        # Storia
        if s.backstory:
            st.markdown(f"### 📜 {t('backstory', lang)}")
            st.markdown(f"_{s.backstory}_")

        st.markdown('</div>', unsafe_allow_html=True)

        # -------------------------------------------------------------------
        # AZIONI: Salva · Ritratto · PDF
        # -------------------------------------------------------------------
        st.markdown("---")
        ac1, ac2, ac3 = st.columns(3)

        # Salva (nuovo o aggiorna l'esistente)
        with ac1:
            if st.button(t("save", lang), type="primary", key="pc_save"):
                cid = storage.save_character(s, item_id=st.session_state["player_char_id"])
                st.session_state["player_char_id"] = cid
                if st.session_state["player_portrait"]:
                    storage.save_image("characters", cid, st.session_state["player_portrait"])
                st.success(t("saved_ok", lang))

        # Ritratto (richiede chiave OpenAI)
        with ac2:
            if images_available():
                if st.button(t("generate_portrait", lang), key="pc_portrait"):
                    with st.spinner(t("loading", lang)):
                        try:
                            desc = f"{s.race} {s.character_class}, {s.name}, {s.alignment}"
                            img = generate_portrait(desc)
                            st.session_state["player_portrait"] = img
                            if st.session_state["player_char_id"]:
                                storage.save_image("characters", st.session_state["player_char_id"], img)
                            st.rerun()
                        except Exception as e:
                            st.error(f"{t('error', lang)}: {e}")
            else:
                st.caption(t("openai_required", lang))

        # Export PDF
        with ac3:
            if st.button(t("export_pdf", lang), key="pc_pdf"):
                try:
                    from services.pdf_export import character_to_pdf
                    pdf_bytes = character_to_pdf(s)
                    st.download_button(
                        "⬇️ PDF", data=pdf_bytes,
                        file_name=f"{s.name}.pdf", mime="application/pdf",
                    )
                except Exception as e:
                    st.error(f"{t('error', lang)}: {e}")

# ===========================================================================
# TAB 2 — CONSULENTE INCANTESIMI
# ===========================================================================
with tab_spell:
    st.markdown(f"### {t('tab_spells', lang)}")
    question = st.text_input(t("spell_question", lang), key="spell_q")
    if st.button(t("consult", lang), type="primary", disabled=not question):
        with st.spinner(t("loading", lang)):
            try:
                st.session_state["player_spell_answer"] = explain_spells(session_id, question, lang)
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

    ans = st.session_state["player_spell_answer"]
    if ans:
        st.markdown('<div class="parchment-card">', unsafe_allow_html=True)
        st.markdown(ans["answer"])
        st.markdown('</div>', unsafe_allow_html=True)
        if ans.get("context"):
            with st.expander(t("sources", lang)):
                for i, doc in enumerate(ans["context"], 1):
                    manual = doc.metadata.get("manual", "?")
                    page = doc.metadata.get("page", "?")
                    st.markdown(f"**{i}** — {manual}, p. {page}")
                    st.text(doc.page_content[:250] + "...")
