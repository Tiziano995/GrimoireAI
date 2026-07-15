# =============================================================================
# SCHEMAS/CHARACTER_SHEET.PY — Contratto della scheda personaggio
# =============================================================================
# Cosa fa uno "schema" Pydantic?
# - Definisce ESATTAMENTE la struttura che l'AI deve produrre.
# - Valida automaticamente l'output: se manca un campo o ha il tipo sbagliato,
#   Pydantic lancia un errore e il service può ritentare la generazione.
# - Le `description` di ogni campo vengono usate per istruire l'AI su cosa
#   scrivere in quel campo: sono parte del "prompt" implicito.
#
# REGOLA DI LINGUA (applicata nei service, ricordata qui):
# - I NOMI propri (incantesimi, capacità, oggetti) restano nella lingua del
#   manuale (di solito inglese): "Fireball", non "Palla di Fuoco".
# - Le DESCRIZIONI sono nella lingua scelta dall'utente.
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field


class Abilities(BaseModel):
    """Le sei caratteristiche base (D&D 5e)."""
    strength: int = Field(description="Forza: punteggio (tipicamente 3-20).")
    dexterity: int = Field(description="Destrezza: punteggio (3-20).")
    constitution: int = Field(description="Costituzione: punteggio (3-20).")
    intelligence: int = Field(description="Intelligenza: punteggio (3-20).")
    wisdom: int = Field(description="Saggezza: punteggio (3-20).")
    charisma: int = Field(description="Carisma: punteggio (3-20).")


class Spell(BaseModel):
    """Un incantesimo con tutti i dettagli meccanici."""
    name: str = Field(description="Nome dell'incantesimo nella lingua del manuale (es. 'Fireball').")
    level: int = Field(description="Livello dello slot: 0 = trucchetto, 1-9 per gli altri.")
    school: str = Field(default="", description="Scuola di magia (es. Evocation, Illusion).")
    casting_time: str = Field(default="", description="Tempo di lancio (es. '1 action', '1 bonus action').")
    spell_range: str = Field(default="", description="Gittata (es. '150 feet', 'Touch', 'Self').")
    duration: str = Field(default="", description="Durata (es. 'Instantaneous', 'Concentration, up to 1 minute').")
    components: str = Field(default="", description="Componenti (es. 'V, S, M').")
    description: str = Field(
        description=(
            "Descrizione meccanica completa nella lingua dell'utente: effetto, "
            "danni e tipo (es. '8d6 da fuoco'), tiro salvezza, effetti a livelli "
            "superiori. Minimo 2-3 frasi."
        )
    )


class Feature(BaseModel):
    """Una capacità di classe o un tratto razziale."""
    name: str = Field(description="Nome nella lingua del manuale (es. 'Sneak Attack', 'Darkvision').")
    source: str = Field(default="", description="Origine: 'classe', 'sottoclasse' o 'razza'.")
    description: str = Field(
        description=(
            "Descrizione completa nella lingua dell'utente: cosa fa, come si "
            "attiva, quante volte, eventuali bonus/danni. Minimo 2 frasi."
        )
    )


class CharacterSheet(BaseModel):
    """Scheda personaggio completa per GDR da tavolo."""

    # --- Identità ---
    name: str = Field(description="Nome proprio del personaggio.")
    race: str = Field(description="Razza (es. 'High Elf').")
    character_class: str = Field(description="Classe (es. 'Wizard').")
    subclass: str | None = Field(
        default=None,
        description="Sottoclasse se disponibile a questo livello, altrimenti null.",
    )
    level: int = Field(default=1, description="Livello del personaggio (1-20).")
    alignment: str = Field(default="", description="Allineamento (es. 'Caotico Buono').")
    background: str = Field(description="Background (es. 'Sage', 'Criminal', 'Folk Hero').")

    # --- Statistiche ---
    abilities: Abilities = Field(description="Le sei caratteristiche base.")

    # --- Capacità ---
    class_features: list[Feature] = Field(
        default_factory=list,
        description=(
            "TUTTE le capacità di classe (e sottoclasse) dal livello 1 al livello "
            "corrente. Non omettere nessuna capacità prevista dalla progressione."
        ),
    )
    racial_traits: list[Feature] = Field(
        default_factory=list,
        description="TUTTI i tratti razziali della razza del personaggio.",
    )

    # --- Competenze ---
    proficiencies: list[str] = Field(
        default_factory=list,
        description="Competenze in armature, armi, strumenti e tiri salvezza.",
    )
    skills: list[str] = Field(
        default_factory=list,
        description="Abilità in cui il personaggio è competente (es. ['Stealth', 'Arcana']).",
    )

    # --- Magia ---
    spells: list[Spell] = Field(
        default_factory=list,
        description=(
            "Tutti gli incantesimi conosciuti/preparati, con descrizione completa. "
            "Lista vuota [] per classi non incantatrici. Rispetta il numero e i "
            "livelli previsti dalla progressione della classe."
        ),
    )

    # --- Equipaggiamento e storia ---
    equipment: list[str] = Field(
        default_factory=list,
        description="Equipaggiamento iniziale (armi, armature, oggetti) con nomi originali.",
    )
    backstory: str = Field(
        description="Storia del personaggio (2-4 frasi) nella lingua dell'utente.",
    )
