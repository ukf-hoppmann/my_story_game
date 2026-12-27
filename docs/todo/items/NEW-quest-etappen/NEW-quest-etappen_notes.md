# NEW-quest-etappen — Quests zählen, was schon geschafft ist

## State

- Goal/Status: Freigegeben, noch nicht begonnen. (2026-12-27)
- Next step: In einer neuen Session mit Sonnet umsetzen, sobald „Gegenstände mit festem Verbleib“ (`STORY-024`) fertig ist. (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Etappen mit Anzahl für alle Quests samt Regeländerungen; 0 von 1 ist der Normalfall (Owner, 2026-12-27)
  - Etappen sind im Wizard und unter „Ziele“ änderbar (Owner, 2026-12-27)
- References: Spec NEW-quest-etappen_spec.md; TASK-134 (Befund und Abwägung), STORY-026, STORY-024

State confirmed after entry 2026-12-27 — Freigabe und Einzelheiten (0410d4adf49e)

## 2026-12-27 — Freigabe und Einzelheiten

### Discussed

- Befund, Wege A bis C und die Frage nach einfachen Quests stehen in `TASK-134`.
- Reihenfolge: nach den Gegenständen, weil beide Freigabe und Prompts ändern.
- Beim Ausarbeiten festgelegt:
  - Eine Änderung der Etappen, die die Quest erfüllen würde, wird abgelehnt. Sonst könnte der Spieler sie über die Anzahl doch selbst als erledigt markieren; das hat der Owner für `STORY-026` vorerst ausgeschlossen.
  - „Wieder öffnen“ nimmt den zuletzt gezählten Eintrag zurück. Sonst wäre die Quest offen und zugleich voll.
  - Gespeichert werden Name und Zug, nicht die Belegstelle: `llm-integration` §6 verbietet, Belege des Modells zu übernehmen.
- Regeltext: Genannt waren `llm-integration` §6d und `story-turn` Regel 4. Als Folge ändern sich auch `llm-integration` §5a, §6b und §8 sowie `story-turn` Regel 9, weil sie aufzählen, was eine Quest enthält und was der Spieler daran ändern darf.

### Decided

- Etappen umsetzen, als neue Aufgabe unter `STORY-026`, in einer neuen Session mit Sonnet (Owner, 2026-12-27).

### Open

- Siehe Kopf.
