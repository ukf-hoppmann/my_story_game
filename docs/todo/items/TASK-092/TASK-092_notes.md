# TASK-092 — Zweck von Fakten festlegen und Extraktions-Prompt schärfen

## State

- Goal/Status: Planung begonnen; Befund zu Prompts und Messung erhoben, noch nichts umgesetzt. (2026-12-21)
- Next step: Owner entscheidet Umfang der Prompt-Änderung (alle Sätze oder zuerst `story.base/1.toml`) und das Vorgehen bei der Messung. (2026-12-21)
- Open:
  - Welche Prompt-Dateien geändert werden: nur das aktive Paket `story.base/1.toml` oder auch alle Sätze in `sets/` und `others/` (2026-12-21)
  - Ob die Initial-Extraktion denselben Fakt-Filter bekommt wie die Zug-Extraktion (2026-12-21)
  - Ob das Schema ein Feld braucht, an dem die Messung Fakten erkennt, oder ob Zählen je Zug genügt (2026-12-21)
- Decided:
  - Definition: Ein Fakt gilt über die aktuelle Szene hinaus und kann spätere Handlung beeinflussen; Handlungen, Gesprochenes, Stimmungen und momentane Lage sind keine Fakten (Owner, 2026-12-21, aus `STORY-022`)
- References: STORY-022, STORY-020, TASK-093, TASK-095

State confirmed after entry 2026-12-21 — Planungsbefund (0b345684bf4f)

## 2026-12-21 — Planungsbefund

### Discussed

- Fakten entstehen an zwei Stellen: `worldstate_initialization` (Eröffnung, Feld `facts`) und `worldstate_extraction` (Zug, Feld `added_facts`). Beide Prompts verlangen nur „in der Erzählung beobachtbar“, die Zug-Extraktion zusätzlich mit wörtlichem Beleg; ein Filter nach Dauerhaftigkeit fehlt.
- Das Schema beschreibt Fakten nur mit `statement` und `subject_ref`.
- Betroffene Prompt-Texte: `story.base/1.toml` und je zwei Extraktions-Tasks in fünf Sätzen unter `sets/` und fünf Varianten unter `others/` (zusammen elf Dateien mit je zwei Tasks).
- Messung: Das Vergleichs-Tool (`tools/extraction_bench`, `STORY-020`) liefert „Änderungen je Bereich“ je Zug und Variante und führt eigene Prompt-Texte unter `tools/extraction_bench/prompts`. Fakten pro Zug lassen sich damit vor und nach der Änderung zählen. Es braucht dafür Logs mit Spielzügen und ein erreichbares Modell.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.
