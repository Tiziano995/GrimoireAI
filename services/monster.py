# =============================================================================
# SERVICES/MONSTER.PY — Generazione di mostri/creature
# =============================================================================
# Genera un mostro completo (lore + statistiche) bilanciato per un dato Grado
# di Sfida. Usa il RAG (SRD + manuali) per ancorare le statistiche alle regole.
# =============================================================================

from rag.vectorstore import search
from schemas.monster import Monster
from services.structured import generate_structured
from services.units import unit_instruction, convert_text


def generate_monster(
    brief: str,
    challenge_rating: str = "",
    creature_type: str = "",
    session_id: str | None = None,
    language: str = "Italiano",
    unit_system: str = "imperial",
) -> Monster:
    """Genera un mostro completo bilanciato per il Grado di Sfida indicato."""
    print(f"[MONSTER] CR{challenge_rating} {creature_type} | {language}")

    cr_part = f"Grado di Sfida (CR) target: {challenge_rating}. " if challenge_rating else ""
    type_part = f"Tipo di creatura: {creature_type}. " if creature_type else ""

    # Contesto RAG: cerca creature simili nei manuali/SRD
    context = ""
    if session_id:
        chunks = []
        for q in [f"{creature_type} {brief} stat block", f"creature CR {challenge_rating} actions"]:
            for doc in search(session_id, q, k=2):
                chunks.append(doc.page_content)
        context = "\n\n".join(chunks[:5])

    units_part = unit_instruction(unit_system)
    units_block = f"{units_part}\n\n" if units_part else ""

    instruction = (
        f"Crea un mostro/creatura completo per D&D 5e. {type_part}{cr_part}"
        f"Descrizione richiesta: {brief}.\n\n"
        f"Genera: nome, tipo, taglia, grado di sfida, allineamento, una descrizione/lore, "
        f"le tattiche di combattimento, e un blocco statistiche (stat_block) COERENTE con "
        f"il Grado di Sfida {challenge_rating or 'scelto'} (hp, ac, speed, sei caratteristiche, "
        f"saves/skills/senses, resistenze/immunità se sensate, e una lista 'actions').\n\n"
        f"{units_block}"
        f"LINGUA: nomi delle azioni in inglese (es. 'Multiattack', 'Bite'); descrizioni in {language}."
    )

    monster = generate_structured(
        instruction=instruction,
        schema=Monster,
        context=context,
        language=language,
    )

    if unit_system == "metric":
        monster.description = convert_text(monster.description, "metric")
        monster.tactics = convert_text(monster.tactics, "metric")
        for key, value in monster.stat_block.items():
            if isinstance(value, str):
                monster.stat_block[key] = convert_text(value, "metric")

    return monster
