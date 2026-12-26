# TASK-049 — Wissen und Sichtbarkeit im Backend befüllen

## State

- Goal/Status: Wissen und Sichtbarkeit im Backend befüllen; noch nicht begonnen. (2026-12-26)
- Next step: Vor der Umsetzung Spec schreiben und den Regelkonflikt unten klären. (2026-12-26)
- Open:
  - Wie die Extraktion Wissen und Sichtbarkeit zuverlässig ableitet (Prompt/Schema) (2026-10-14)
  - Regelkonflikt: `llm-integration` §6a verlangt beim Spielstart leeres Wissen und öffentliche Sichtbarkeit, Kriterium 1 und 2 wollen beides schon dort befüllen; braucht eine Regeländerung oder engere Kriterien (2026-12-26)
- Decided:
  - Das Vergessen (früher Kriterium 2) liegt allein in `TASK-096` (Owner, 2026-12-26)
  - Die Welt-Ansicht im Frontend wird trotzdem vollständig gebaut; Wissensteile zeigen bis dahin einen Leer-Hinweis. (2026-10-14)
  - Sichtbarkeit wird in der UI nur angezeigt, nicht gefiltert; ein Spieler-/Spielleitungsmodus ist eine spätere Entscheidung. (2026-10-14)
- References: STORY-022, TASK-018, TASK-079, TASK-080, TASK-096

State confirmed after entry 2026-12-26 — Backlog bereinigt (b489a21778db)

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

## 2026-12-21 — Bezug zur Story STORY-022

### Discussed

- Für das Vergessen und Verlieren von Fakten, Wissen und Gegenständen legt der Owner die Story `STORY-022` unter `EPIC-002` an. Kriterium 2 dieses Tasks (Domänenoperation zum Vergessen, die `forgotten_at` setzt, und Vorschlag durch die Extraktion) überschneidet sich damit.

### Decided

- Kriterien und Ziel dieses Tasks bleiben bis zur Planung unverändert (2026-12-21).

### Open

- Ob Kriterium 2 in `STORY-022` verschoben wird oder hier bleibt; im Rahmen der Planung zu entscheiden.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Open from 2026-12-21 (Kriterium 2 hier oder in `STORY-022`) resolved: Das Vergessen stand doppelt, hier und in `TASK-096`. Es bleibt in `TASK-096`, das auf diesem Task aufbaut. Ziel, Kriterien und Zusammenfassung sind angepasst.
- Open from 2026-10-14 (Bezug zu `TASK-018`) resolved: `TASK-018` ist abgelehnt; wie Verborgenes im Story-Prompt erscheint, regelt `TASK-080` (Kriterium 3). Das wirkt erst, wenn dieser Task die Sichtbarkeit befüllt.
- Beim Abgleich aufgefallen: `llm-integration` §6a schreibt für die Initial-Extraktion leeres Wissen und die Standard-Sichtbarkeit vor. Das widerspricht Kriterium 1 und 2.

### Decided

- Vergessen hier streichen (Owner).

### Open

- Der Regelkonflikt, siehe Kopf.
