# =============================================================================
# SERVICES/NPC.PY — Generazione di Personaggi Non Giocanti
# =============================================================================
# Un NPC unisce narrativa (chi è, cosa vuole, cosa nasconde) e meccanica
# (blocco statistiche). Quando la "classe" dell'NPC è una classe D&D nota,
# arricchiamo l'istruzione con la sua progressione esatta dai JSON.
# =============================================================================

from data import loader as L
from rag.vectorstore import search
from schemas.npc import NPC
from services.structured import generate_structured
from services.units import unit_instruction, convert_text


def generate_npc(
    brief: str,
    race: str = "",
    npc_class: str = "",
    level: int | None = None,
    subclass: str = "",
    alignment: str = "",
    session_id: str | None = None,
    language: str = "Italiano",
    unit_system: str = "imperial",
) -> NPC:
    """Genera un NPC completo con elementi narrativi e blocco statistiche."""
    print(f"[NPC] {race} {npc_class} Lv{level} | {language}")

    sub = subclass if subclass and subclass not in (
        "Nessuna", "Nessuna / Non ancora disponibile", "Altro (personalizzato)"
    ) else ""

    # Identità da iniettare nel prompt
    identity = []
    if race:
        identity.append(race)
    if npc_class:
        identity.append(npc_class)
    if sub:
        identity.append(f"sottoclasse {sub}")
    if level:
        identity.append(f"livello/CR {level}")
    if alignment:
        identity.append(f"allineamento {alignment}")
    identity_part = f"Identità: {', '.join(identity)}. " if identity else ""

    # Se la classe è nota, aggiungi la progressione esatta come guida meccanica
    features_part = ""
    if npc_class and level:
        feats = L.get_class_features(npc_class, level)
        if feats:
            features_part = (
                f"Capacità di classe di riferimento ({npc_class} liv {level}): "
                + "; ".join(feats) + ". Usale per rendere coerente il blocco statistiche. "
            )

    # Contesto RAG (utile per mostri/PNG presenti nei manuali)
    context = ""
    if session_id:
        chunks = []
        for q in [f"{race} {npc_class} stat block", f"{npc_class} abilities actions"]:
            for doc in search(session_id, q, k=2):
                chunks.append(doc.page_content)
        context = "\n\n".join(chunks[:6])

    units_part = unit_instruction(unit_system)
    units_block = f"{units_part}\n\n" if units_part else ""

    instruction = (
        f"Crea un NPC completo per D&D 5e. {identity_part}"
        f"Brief del Dungeon Master: {brief}.\n\n"
        f"{features_part}\n"
        f"Genera: nome, razza/tipo, ruolo narrativo, aspetto fisico dettagliato, "
        f"personalità, motivazione, un segreto nascosto, e un blocco statistiche "
        f"(stat_block) completo per D&D 5e con hp, ac, speed, cr, le sei "
        f"caratteristiche, eventuali saves/skills/senses/languages e una lista "
        f"'actions' (ogni azione con nome, bonus/CD, danno e tipo).\n\n"
        f"{units_block}"
        f"LINGUA: i NOMI propri (azioni, armi, capacità come 'Multiattack', 'Bite') "
        f"restano in inglese; le DESCRIZIONI e il testo narrativo in {language}."
    )

    npc = generate_structured(
        instruction=instruction,
        schema=NPC,
        context=context,
        language=language,
    )

    # Rete di sicurezza: converte eventuali unità imperiali rimaste (testi + stat_block).
    if unit_system == "metric":
        _convert_npc_units(npc)
    return npc


def _convert_npc_units(npc: NPC) -> None:
    """Converte in metrico le unità imperiali rimaste in un NPC (in-place)."""
    npc.appearance = convert_text(npc.appearance, "metric")
    npc.personality = convert_text(npc.personality, "metric")
    npc.motivation = convert_text(npc.motivation, "metric")
    npc.secret = convert_text(npc.secret, "metric")
    # stat_block è un dict flessibile: convertiamo solo i valori testuali (es. speed "30 ft.").
    for key, value in npc.stat_block.items():
        if isinstance(value, str):
            npc.stat_block[key] = convert_text(value, "metric")
