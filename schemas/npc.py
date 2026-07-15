# =============================================================================
# SCHEMAS/NPC.PY — Contratto del Personaggio Non Giocante (NPC)
# =============================================================================
# Un NPC ha due anime:
#   - NARRATIVA: chi è, com'è fatto, cosa vuole, cosa nasconde.
#   - MECCANICA: il blocco statistiche per usarlo in combattimento.
#
# Il blocco statistiche (stat_block) è un dizionario flessibile perché ogni
# sistema di gioco ha meccaniche diverse. Per D&D 5e conterrà HP, AC, CR, le
# sei caratteristiche, le azioni, ecc. — ma la struttura non è rigida, così
# lo stesso schema serve anche per altri sistemi in futuro.
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field


class NPC(BaseModel):
    """Personaggio non giocante con elementi narrativi e meccanici."""

    # --- Narrativa ---
    name: str = Field(description="Nome proprio dell'NPC.")
    race: str = Field(description="Razza o tipo di creatura (es. 'Human', 'Goblin').")
    role: str = Field(description="Ruolo narrativo (es. 'Locandiere', 'Capo dei banditi').")
    appearance: str = Field(description="Descrizione fisica dettagliata nella lingua dell'utente.")
    personality: str = Field(description="Tratti di personalità e modo di parlare/agire.")
    motivation: str = Field(description="Cosa desidera o persegue l'NPC.")
    secret: str = Field(description="Un segreto nascosto che il DM può rivelare al momento giusto.")

    # --- Meccanica ---
    stat_block: dict = Field(
        default_factory=dict,
        description=(
            "Blocco statistiche adatto al sistema. Per D&D 5e includi: hp, ac, "
            "speed, cr, le sei caratteristiche (str/dex/con/int/wis/cha), "
            "eventuali saves, skills, senses, languages, e una lista 'actions' "
            "dove ogni azione ha nome (originale), bonus/CD, danno e tipo. "
            "I nomi delle azioni restano nella lingua del manuale "
            "(es. 'Multiattack', 'Bite'); le descrizioni nella lingua dell'utente."
        ),
    )
