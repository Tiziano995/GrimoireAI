# =============================================================================
# SERVICES/CAMPAIGN.PY — Generazione di campagne / avventure
# =============================================================================
# Data una descrizione del Dungeon Master, produce una struttura narrativa
# completa (ambientazione, fazioni, villain, colpi di scena, sessioni) E un
# bestiario di mostri BILANCIATO per il gruppo: il numero di giocatori e il
# loro livello determinano i Gradi di Sfida adeguati agli scontri.
# Usa il RAG (SRD + manuali) per ancorare toni, ambientazioni e statistiche.
# =============================================================================

from schemas.campaign import Campaign
from services._common import gather_context, language_rule, unit_block
from services.structured import generate_structured
from services.units import convert_text, convert_stat_block


def _encounter_guidance(num_players: int, party_level: int) -> str:
    """
    Costruisce l'indicazione di bilanciamento: con N giocatori di livello L,
    quali Gradi di Sfida sono adatti per scontri equilibrati.
    """
    # Regola pratica D&D 5e: un mostro "alla pari" ha CR ~ livello del gruppo;
    # scontri di gruppo usano più mostri di CR inferiore.
    boss_cr = max(1, party_level + 2)
    standard_cr = max(1, party_level)
    minion_cr = max(1, party_level // 3) if party_level >= 3 else 1
    return (
        f"GRUPPO: {num_players} giocatori di livello {party_level}. "
        f"Genera mostri BILANCIATI per questo gruppo: "
        f"sgherri/minion intorno a CR {minion_cr}, "
        f"nemici standard intorno a CR {standard_cr}, "
        f"un boss/elite fino a CR {boss_cr}. "
        f"Adatta numero e potenza degli scontri al gruppo: non creare mostri "
        f"troppo deboli o letali. Collega i mostri alle fazioni e al villain."
    )


def generate_campaign(
    brief: str,
    num_sessions: int = 3,
    num_players: int = 4,
    party_level: int = 3,
    num_monsters: int = 4,
    session_id: str | None = None,
    language: str = "Italiano",
    unit_system: str = "imperial",
) -> Campaign:
    """Genera una campagna completa con bestiario bilanciato per il gruppo."""
    print(f"[CAMPAIGN] {brief[:50]}... | {num_sessions} sess | "
          f"{num_players}p Lv{party_level} | {num_monsters} mostri | {language}")

    context = gather_context(
        session_id,
        [brief, "setting lore factions monsters stat block"],
    )

    encounter_part = _encounter_guidance(num_players, party_level)

    instruction = (
        f"Crea una campagna completa per D&D 5e basata su questo brief del "
        f"Dungeon Master: {brief}.\n\n"
        f"{encounter_part}\n\n"
        f"Genera: titolo evocativo, ambientazione, aggancio narrativo iniziale, "
        f"fazioni principali, antagonista (villain) con motivazioni, alcuni colpi "
        f"di scena, {num_sessions} sessioni pianificate (titolo, sommario, scene, "
        f"scontri), e un bestiario di {num_monsters} mostri bilanciati per il "
        f"gruppo (ognuno con nome, tipo, CR, descrizione, tattiche e stat_block "
        f"completo).\n\n"
        f"{unit_block(unit_system)}"
        f"{language_rule(language)} Tutto coerente e pronto da giocare."
    )

    campaign = generate_structured(
        instruction=instruction,
        schema=Campaign,
        context=context,
        language=language,
    )

    # Rete di sicurezza: converte eventuali unità imperiali rimaste.
    # (Prima MANCAVA: le campagne erano l'unico generatore senza conversione —
    # con unit_system="metric" il bestiario poteva restare in piedi/libbre.)
    if unit_system == "metric":
        _convert_campaign_units(campaign)
    return campaign


def _convert_campaign_units(campaign: Campaign) -> None:
    """Converte in metrico le unità imperiali rimaste in una campagna (in-place)."""
    campaign.setting = convert_text(campaign.setting, "metric")
    campaign.plot_hook = convert_text(campaign.plot_hook, "metric")
    campaign.villain = convert_text(campaign.villain, "metric")
    campaign.factions = [convert_text(f, "metric") for f in campaign.factions]
    campaign.twists = [convert_text(t, "metric") for t in campaign.twists]
    for sess in campaign.sessions:
        sess.summary = convert_text(sess.summary, "metric")
        sess.scenes = [convert_text(s, "metric") for s in sess.scenes]
        sess.encounters = [convert_text(e, "metric") for e in sess.encounters]
    # I mostri del bestiario si convertono come quelli di monster.py.
    for m in campaign.monsters:
        m.description = convert_text(m.description, "metric")
        m.tactics = convert_text(m.tactics, "metric")
        convert_stat_block(m.stat_block)
