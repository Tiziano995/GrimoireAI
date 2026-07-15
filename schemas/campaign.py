# =============================================================================
# SCHEMAS/CAMPAIGN.PY — Contratto della campagna / avventura
# =============================================================================
# Una campagna è una struttura narrativa che il Dungeon Master può usare come
# scheletro per le sue sessioni di gioco. Contiene la cornice generale
# (ambientazione, fazioni, villain) e una lista di sessioni pianificate, ognuna
# con scene e scontri.
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field

from schemas.monster import Monster


class Session(BaseModel):
    """Una singola sessione di gioco pianificata."""
    title: str = Field(description="Titolo evocativo della sessione.")
    summary: str = Field(description="Sommario di cosa accade nella sessione (2-3 frasi).")
    scenes: list[str] = Field(
        default_factory=list,
        description="Scene principali della sessione, in ordine.",
    )
    encounters: list[str] = Field(
        default_factory=list,
        description="Scontri o sfide previsti (combattimenti, enigmi, trappole).",
    )


class Campaign(BaseModel):
    """Campagna completa con cornice narrativa e sessioni."""

    title: str = Field(description="Titolo della campagna.")
    setting: str = Field(description="Ambientazione: dove e quando si svolge, atmosfera.")
    plot_hook: str = Field(description="Aggancio narrativo iniziale che coinvolge i giocatori.")
    factions: list[str] = Field(
        default_factory=list,
        description="Fazioni principali in gioco, ognuna con una breve descrizione.",
    )
    villain: str = Field(description="L'antagonista principale: chi è e cosa vuole.")
    twists: list[str] = Field(
        default_factory=list,
        description="Colpi di scena che il DM può introdurre durante la campagna.",
    )
    sessions: list[Session] = Field(
        default_factory=list,
        description="Sessioni pianificate, in ordine cronologico.",
    )
    monsters: list[Monster] = Field(
        default_factory=list,
        description=(
            "Bestiario della campagna: mostri bilanciati per il gruppo (numero di "
            "giocatori e livello/CR indicati), pronti da usare negli scontri. "
            "Ogni mostro ha statistiche complete adeguate al Grado di Sfida."
        ),
    )
