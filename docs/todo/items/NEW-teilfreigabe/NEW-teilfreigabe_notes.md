# NEW-teilfreigabe — Ungültige Einträge einzeln verwerfen und protokollieren statt den ganzen Zug

## State

- Goal/Status: Angelegt, Planung steht aus. (2026-12-21)
- Next step: Architekturregeln der Freigabe prüfen und einen Plan zur Freigabe vorlegen. (2026-12-21)
- Open:
  - Welche Einträge hängen an einem verworfenen Eintrag und fallen mit weg (neue Entität und ihre Beziehungen, Fakten, Szene)? (2026-12-21)
  - Braucht es eine Änderung der Architekturregeln (heute Alles-oder-nichts)? (2026-12-21)
- Decided:
  - Ein ungültiger Eintrag soll nicht mehr den ganzen Zug verwerfen; verworfene Einträge kommen ins Log. (2026-12-21)
- References: `TASK-081` (Befund Lauf `0973acad`: 9 bzw. 10 Einträge wegen eines Eintrags verworfen) (2026-12-21)

State confirmed after entry 2026-12-21 — Anlage (ca5018d6b78c)

## 2026-12-21 — Anlage

### Discussed

- Heute verwirft ein ungültiger Eintrag den ganzen Änderungsvorschlag. In den Logs vom 2026-12-21 gingen so zweimal alle übrigen, plausiblen Einträge verloren.

### Decided

- Owner: Nicht mehr alles ablehnen, wenn ein Eintrag scheitert. Die gescheiterten Einträge sollen ins Log, damit nachvollziehbar wird, was schiefging. Textfrei in der Analysedatei, Text nur in der Inhaltsdatei (Logging-Regel des Owners).

### Open

- Abhängige Einträge und Architekturregeln, siehe Head.
