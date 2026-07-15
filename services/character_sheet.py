# =============================================================================
# SERVICES/CHARACTER_SHEET.PY — Generazione della scheda personaggio
# =============================================================================
# Qui si incontrano i tre pilastri del progetto:
#   1. JSON (data/loader) → la STRUTTURA esatta: quante feature, quanti
#      incantesimi, di che livello, quali slot. Garantisce la correttezza
#      meccanica (il problema numero uno della versione precedente).
#   2. RAG (rag/vectorstore) → il CONTENUTO dai manuali: le descrizioni vere
#      degli incantesimi e delle capacità, prese dai libri dell'utente/SRD.
#   3. structured → la generazione validata contro lo schema Pydantic.
#
# Divisione dei ruoli (la decisione chiave): i JSON comandano su quantità e
# progressione; i manuali comandano sui contenuti. Così non si contraddicono.
# =============================================================================

from data import loader as L
from rag.vectorstore import search
from schemas.character_sheet import CharacterSheet
from services.structured import generate_structured
from services.units import unit_instruction, convert_text


def _build_spell_instruction(class_name: str, level: int) -> str:
    """
    Costruisce l'istruzione PRECISA sugli incantesimi usando i dati JSON.
    Restituisce stringa vuota se la classe non è incantatrice.
    """
    sc = L.get_spellcasting_summary(class_name, level)
    if sc is None:
        return "INCANTESIMI: questa classe NON è incantatrice. Il campo 'spells' deve essere una lista vuota []."

    cantrips = sc["cantrips_known"]
    max_lvl = sc["max_spell_level"]

    # --- Warlock: Pact Magic, sistema separato ---
    if sc["type"] == "pact" and sc["pact"]:
        pact = sc["pact"]
        return (
            f"INCANTESIMI — Warlock livello {level} (Pact Magic): "
            f"genera ESATTAMENTE {cantrips} trucchetti (level=0) e "
            f"ESATTAMENTE {sc['spells_known']} incantesimi conosciuti. "
            f"Slot: {pact['slots']} tutti di livello {pact['slot_level']} "
            f"(si recuperano con riposo breve). "
            f"NON superare il livello {max_lvl}. Includi incantesimi di livelli "
            f"diversi fino a {max_lvl}."
        )

    # --- Incantatori che PREPARANO (Cleric, Druid, Wizard, Paladin) ---
    if sc["prepares"]:
        slots_desc = ", ".join(f"{n}×liv{i+1}" for i, n in enumerate(sc["slots"]) if n > 0)
        cantrip_part = f"{cantrips} trucchetti (level=0) e " if cantrips else ""
        return (
            f"INCANTESIMI — {class_name} livello {level} (prepara incantesimi): "
            f"genera {cantrip_part}un numero adeguato di incantesimi preparati "
            f"(formula: {sc['prepare_formula']}), distribuiti tra i livelli 1 e {max_lvl}. "
            f"Slot disponibili: {slots_desc}. "
            f"Includi OBBLIGATORIAMENTE almeno 1 incantesimo di livello {max_lvl} "
            f"e diversi di livello basso. NON superare il livello {max_lvl}."
        )

    # --- Incantatori a incantesimi CONOSCIUTI (Bard, Sorcerer, Ranger) ---
    known = sc["spells_known"]
    slots_desc = ", ".join(f"{n}×liv{i+1}" for i, n in enumerate(sc["slots"]) if n > 0)
    cantrip_part = f"ESATTAMENTE {cantrips} trucchetti (level=0) e " if cantrips else ""
    return (
        f"INCANTESIMI — {class_name} livello {level}: genera {cantrip_part}"
        f"ESATTAMENTE {known} incantesimi conosciuti di livello 1-{max_lvl}. "
        f"Slot disponibili: {slots_desc}. "
        f"Includi OBBLIGATORIAMENTE almeno 1 incantesimo di livello {max_lvl} e "
        f"distribuisci gli altri tra i livelli inferiori. NON superare il livello {max_lvl}."
    )


def _build_features_instruction(class_name: str, level: int, subclass: str) -> str:
    """Costruisce l'istruzione sulle feature di classe usando i dati JSON."""
    features = L.get_class_features(class_name, level)
    resources = L.get_resources_at(class_name, level)

    parts = []
    if features:
        parts.append(
            f"CAPACITÀ DI CLASSE ESATTE ({class_name} livello {level}): "
            + "; ".join(features) + ". "
            "Genera una voce in class_features per OGNUNA di queste, con descrizione "
            "completa. NON aggiungerne altre fuori da questo elenco, NON ometterne."
        )
    if resources:
        res_desc = ", ".join(f"{k}={v}" for k, v in resources.items())
        parts.append(f"Risorse al livello {level}: {res_desc} (riflettile nelle descrizioni).")
    if subclass:
        parts.append(f"Includi le capacità della sottoclasse '{subclass}' previste fino al livello {level}.")
    return " ".join(parts)


def _gather_context(session_id: str | None, race: str, char_class: str,
                    level: int, subclass: str) -> str:
    """Raccoglie dai manuali (RAG) il contesto utile: incantesimi, tratti, capacità."""
    if not session_id:
        return ""
    queries = [
        f"{char_class} class features level {level}",
        f"{race} racial traits",
        f"{char_class} spell list spells",
        f"{char_class} starting equipment proficiencies",
    ]
    if subclass:
        queries.append(f"{subclass} subclass features")

    seen, chunks = set(), []
    for q in queries:
        for doc in search(session_id, q, k=2):
            fp = doc.page_content[:80]
            if fp not in seen:
                seen.add(fp)
                chunks.append(doc.page_content)
    # Limitiamo a 5 chunk: con i modelli "reasoning" serve lasciare budget di
    # token per il ragionamento + il JSON di output (contesto troppo grande →
    # output troncato/vuoto).
    return "\n\n".join(chunks[:5])


def generate_character(
    race: str,
    char_class: str,
    level: int,
    subclass: str = "",
    alignment: str = "",
    brief: str = "",
    session_id: str | None = None,
    language: str = "Italiano",
    unit_system: str = "imperial",
) -> CharacterSheet:
    """
    Genera una scheda personaggio meccanicamente corretta e ricca di contenuto.

    I dati JSON garantiscono numeri e progressione; i manuali (RAG) forniscono
    le descrizioni; lo schema Pydantic valida il risultato.
    """
    print(f"[CHARACTER] {race} {char_class} ({subclass or '—'}) Lv{level} | {language}")

    # Normalizza la sottoclasse (ignora i segnaposto del frontend)
    sub = subclass if subclass and subclass not in (
        "Nessuna", "Nessuna / Non ancora disponibile", "Altro (personalizzato)"
    ) else ""

    spell_instruction = _build_spell_instruction(char_class, level)
    features_instruction = _build_features_instruction(char_class, level, sub)
    context = _gather_context(session_id, race, char_class, level, sub)

    sub_part = f" Sottoclasse: {sub}." if sub else ""
    align_part = f" Allineamento: {alignment}." if alignment else ""
    brief_part = f" Note aggiuntive: {brief}." if brief.strip() else ""
    units_part = unit_instruction(unit_system)
    units_block = f"{units_part}\n\n" if units_part else ""

    instruction = (
        f"Crea una scheda personaggio per D&D 5e. "
        f"Razza: {race}. Classe: {char_class}.{sub_part} Livello: {level}.{align_part}{brief_part}\n\n"
        # --- Regola di lingua ---
        f"LINGUA: i NOMI propri (incantesimi, capacità, tratti, oggetti) restano "
        f"nella lingua originale del manuale (inglese per D&D 5e): 'Fireball' NON "
        f"diventa 'Palla di Fuoco'. Le DESCRIZIONI sono in {language}.\n\n"
        # --- Unità di misura ---
        f"{units_block}"
        # --- Feature esatte dai JSON ---
        f"{features_instruction}\n\n"
        # --- Tratti razziali ---
        f"TRATTI RAZZIALI: includi tutti i tratti di {race} con descrizione completa.\n\n"
        # --- Incantesimi esatti dai JSON ---
        f"{spell_instruction}\n\n"
        # --- Resto ---
        f"Genera anche: competenze (proficiencies), abilità (skills), equipaggiamento "
        f"iniziale adeguato alla classe, sei caratteristiche bilanciate (con la "
        f"caratteristica primaria della classe alta), background coerente e una breve storia. "
        f"Per gli incantesimi usa le descrizioni dei manuali nel contesto, se presenti."
    )

    sheet = generate_structured(
        instruction=instruction,
        schema=CharacterSheet,
        context=context,
        language=language,
    )

    # Rete di sicurezza: converte eventuali unità imperiali rimaste nel testo.
    if unit_system == "metric":
        _convert_sheet_units(sheet)
    return sheet


def level_up_character(
    sheet: CharacterSheet,
    new_level: int,
    session_id: str | None = None,
    language: str = "Italiano",
    unit_system: str = "imperial",
) -> CharacterSheet:
    """
    Fa EVOLVERE un personaggio esistente al nuovo livello mantenendo la sua
    identità. Rigenera le capacità, gli incantesimi e l'equipaggiamento per il
    nuovo livello (corretti secondo le tabelle JSON), ma conserva nome,
    caratteristiche, background, allineamento e storia: resta "lo stesso PG".

    Args:
        sheet: La scheda attuale del personaggio.
        new_level: Il nuovo livello (deve essere > livello attuale).
    """
    print(f"[LEVEL-UP] {sheet.name}: Lv{sheet.level} → Lv{new_level}")

    # Rigenera la scheda al nuovo livello (feature/incantesimi corretti dai JSON)
    brief = (
        f"Questo è lo STESSO personaggio che avanza di livello. "
        f"Mantieni coerenza con la sua storia: {sheet.backstory}"
    )
    evolved = generate_character(
        race=sheet.race,
        char_class=sheet.character_class,
        level=new_level,
        subclass=sheet.subclass or "",
        alignment=sheet.alignment,
        brief=brief,
        session_id=session_id,
        language=language,
        unit_system=unit_system,
    )

    # Preserva l'IDENTITÀ del personaggio originale (non cambia "chi è")
    evolved.name = sheet.name
    evolved.abilities = sheet.abilities
    evolved.background = sheet.background
    evolved.backstory = sheet.backstory
    evolved.alignment = sheet.alignment
    # La sottoclasse può sbloccarsi salendo di livello: tieni quella esistente
    # se c'era, altrimenti accetta quella nuova.
    if sheet.subclass:
        evolved.subclass = sheet.subclass

    return evolved


def _convert_sheet_units(sheet: CharacterSheet) -> None:
    """Converte in metrico le unità imperiali rimaste nei testi della scheda (in-place)."""
    for feat in sheet.class_features:
        feat.description = convert_text(feat.description, "metric")
    for trait in sheet.racial_traits:
        trait.description = convert_text(trait.description, "metric")
    for sp in sheet.spells:
        sp.description = convert_text(sp.description, "metric")
        sp.spell_range = convert_text(sp.spell_range, "metric")
        sp.duration = convert_text(sp.duration, "metric")
    sheet.equipment = [convert_text(item, "metric") for item in sheet.equipment]
    sheet.backstory = convert_text(sheet.backstory, "metric")
