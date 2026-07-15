# =============================================================================
# SCHEMAS/MONSTER.PY — Contratto del Mostro / Creatura
# =============================================================================
# Un mostro è simile a un NPC ma orientato al combattimento: ha un blocco
# statistiche completo, tattiche d'uso e una breve descrizione/lore. È usato
# sia dal generatore di mostri autonomo, sia incorporato nelle campagne come
# bestiario bilanciato per il gruppo.
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field


class Monster(BaseModel):
    """Creatura/mostro con statistiche di combattimento e lore."""

    name: str = Field(description="Nome del mostro (es. 'Goblin Boss', 'Young Red Dragon').")
    type: str = Field(description="Tipo/categoria (es. 'Umanoide', 'Drago', 'Non-morto').")
    size: str = Field(default="", description="Taglia (es. 'Piccola', 'Media', 'Grande', 'Enorme').")
    challenge_rating: str = Field(default="", description="Grado di Sfida (CR), es. '1/4', '2', '10'.")
    alignment: str = Field(default="", description="Allineamento (es. 'Caotico Malvagio').")
    description: str = Field(description="Descrizione/lore della creatura nella lingua dell'utente.")
    tactics: str = Field(default="", description="Come combatte: strategie, priorità, comportamento.")
    stat_block: dict = Field(
        default_factory=dict,
        description=(
            "Blocco statistiche D&D 5e: hp, ac, speed, le sei caratteristiche "
            "(str/dex/con/int/wis/cha), eventuali saves, skills, senses, languages, "
            "damage resistances/immunities, e una lista 'actions' (ogni azione con "
            "nome originale inglese, bonus/CD, danno e tipo). Le descrizioni in "
            "lingua utente, i nomi delle azioni in inglese (es. 'Multiattack')."
        ),
    )
