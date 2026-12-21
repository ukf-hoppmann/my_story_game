# TASK-049 — Wissen und Sichtbarkeit im Backend befüllen

## State

- Goal/Status: Wissen und Sichtbarkeit im Backend befüllen; noch nicht begonnen. (2026-12-21)
- Next step: In der Planung von `NEW-vergessen` klären, ob das Vergessen (Kriterium 2) dorthin wandert. (2026-12-21)
- Open:
  - Wie die Extraktion Wissen, Vergessen und Sichtbarkeit zuverlässig ableitet (Prompt/Schema) (2026-10-14)
  - Bezug zu `TASK-018` (verdecktes Wissen im Story-Prompt) (2026-10-14)
  - Ob Kriterium 2 (Vergessen) nach `NEW-vergessen` verschoben wird oder hier bleibt (2026-12-21)
- Decided:
  - Die Welt-Ansicht im Frontend wird trotzdem vollständig gebaut; Wissensteile zeigen bis dahin einen Leer-Hinweis. (2026-10-14)
  - Sichtbarkeit wird in der UI nur angezeigt, nicht gefiltert; ein Spieler-/Spielleitungsmodus ist eine spätere Entscheidung. (2026-10-14)
  - Kriterien und Ziel bleiben bis zur Planung unverändert. (2026-12-21)
- References: NEW-vergessen, TASK-018, TASK-079

State confirmed after entry 2026-12-21 — Bezug zur Story NEW-vergessen (1eb3bdcd82ff)

## 2026-10-14 — Befund bei der Welt-Ansicht (Frontend)

### Discussed

- Domäne, Persistenz und API kennen KnowledgeEntry (learned_at/forgotten_at) und Visibility (inkl. actor_known mit actor_id).
- GrantKnowledge wird nirgends erzeugt; eine Vergessen-Operation existiert nicht; initial_world_extraction.py und approve_story_turn_changes.py legen Fakten ohne Sichtbarkeit an (Default public).

### Decided

- Die Welt-Ansicht im Frontend wird trotzdem vollständig gebaut; Wissensteile zeigen bis dahin einen Leer-Hinweis.
- Sichtbarkeit wird in der UI nur angezeigt, nicht gefiltert. Ein Spieler-/Spielleitungsmodus ist eine spätere Entscheidung.

### Open

- Wie die Extraktion Wissen, Vergessen und Sichtbarkeit zuverlässig ableitet (Prompt/Schema), ist zu klären.
- Bezug zu TASK-018 (verdecktes Wissen im Story-Prompt).

## 2026-12-21 — Bezug zur Story NEW-vergessen

### Discussed

- Für das Vergessen und Verlieren von Fakten, Wissen und Gegenständen legt der Owner die Story `NEW-vergessen` unter `EPIC-002` an. Kriterium 2 dieses Tasks (Domänenoperation zum Vergessen, die `forgotten_at` setzt, und Vorschlag durch die Extraktion) überschneidet sich damit.

### Decided

- Kriterien und Ziel dieses Tasks bleiben bis zur Planung unverändert (2026-12-21).

### Open

- Ob Kriterium 2 in `NEW-vergessen` verschoben wird oder hier bleibt; im Rahmen der Planung zu entscheiden.
