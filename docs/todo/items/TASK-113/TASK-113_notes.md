# TASK-113 — Scope-Pfade an die Dateien anpassen, die sie regeln

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Pflegeregel für `architecture.md` freigegeben, Wortlaut in der Spec (Owner, 2026-12-26)
  - Die Tabelle wird auch gepflegt, nicht nur einmal nachgetragen (Owner, 2026-12-26)
  - Freigabe in den Ordner `application/world_approval/`, die übrigen 16 Dateien einzeln eintragen (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-113_spec.md; `docs/development/architecture.md` (Scopes-Tabelle), `docs/development/architecture/story-turn.md`, `TASK-114`

State confirmed after entry 2026-12-26 — Abschluss (6fb6d22955e1)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `story-turn` regelt die Freigabe der Weltänderungen (Regel 4), seine Pfade treffen `approve_world_changes.py` aber nicht. Mit `match_path` des Harness geprüft. Der Hook verlangt den Scope dort also nicht, obwohl 19 der 33 Backend-Commits seit dem 21.12. diese Datei geändert haben.
- Geregelt, aber nicht erfasst (alle direkt unter `Backend/src/story_game/application/`):

| Regel | Dateien |
|---|---|
| `story-turn` 2 (Kontextauswahl) | `apply_selection_budget.py`, `expand_one_hop.py`, `populate_scene_locations.py`, `resolve_mentioned_entities.py` |
| `story-turn` 4 (Freigabe) | `approve_world_changes.py`, `approve_initial_world.py`, `apply_condition_changes.py`, `check_item_deactivations.py`, `fill_character_profile.py`, `find_body_part_items.py`, `find_equal_entry.py`, `follow_scene.py`, `keep_last_location.py`, `redirect_duplicate_entities.py`, `replace_text_handles.py`, `report_cleaned_items.py`, `scene_fact_expiry.py` |
| `story-turn` 7 und 8 (Eingabe, neu erzählen) | `load_player_input.py`, `replay_story_input.py`, `rewind_story_to_input.py` |
| `persistence` 2 (offene Eingaben beim Start) | `interrupt_pending_turns.py` |
| `llm-integration` §5 bis §6b | `generate_story.py`, `story_initialization.py`, `initialize_story.py`, `initial_world_extraction.py`, `merge_extraction_parts.py`, `reconcile_seed_character.py`, `propose_game_run.py`, `confirm_game_run_proposal.py` |

| Weg | Für | Gegen |
|---|---|---|
| Pfade einzeln ergänzen | sofort wirksam, kein Code geändert | jede neue Datei muss wieder eingetragen werden |
| Dateien in Pakete verschieben | neue Dateien sind automatisch erfasst; ordnet die gut 60 losen Dateien der Anwendungsschicht | viele geänderte Importe |

- **Empfehlung:** jetzt die Pfade ergänzen; das Paket für die Weltfreigabe zusammen mit `TASK-114` anlegen.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Warum die Dateien nicht erfasst sind

### Discussed

- Frage des Owners: Warum werden sie bisher nicht erfasst?
- Die Tabelle erfasst Dateien nur über Namensmuster (`*story_turn*.py`, `select_*.py`, einzelne Namen). Die Zeilen sind seit dem 25.11. (`bd49dbe`) unverändert.
- 10 der 29 Dateien gab es am 25.11. schon; sie passten auf kein Muster und wurden nicht eigens eingetragen (z. B. `expand_one_hop.py`, `generate_story.py`).
- 19 kamen später dazu, ohne dass die Tabelle angepasst wurde. Wichtigster Fall: Am 21.12. zog die Freigabelogik aus der erfassten `approve_story_turn_changes.py` (721 auf 138 Zeilen) in die neue `approve_world_changes.py` um (`710c866`). Der neue Name enthält kein `story_turn`, damit fiel sie heraus; ebenso alle danach angelegten Einzelregeln.
- Niemand bemerkt das, weil der Hook bei einer nicht zugeordneten Datei schweigt.
- Ein Ordner für die Freigabe behebt die Ursache dort. Bei den einzeln eingetragenen Dateien bleibt das Risiko bestehen, dass eine neue oder umbenannte Datei fehlt.
- Vorgelegt: Freigabe in den Ordner `application/world_approval/` (umgezogen vor `TASK-114`), die übrigen 16 Dateien einzeln: 7 zu `story-turn`, 8 zu `llm-integration`, 1 zu `persistence`.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Zuordnung bestätigt, Tabelle dauerhaft pflegen

### Discussed

- Der Owner bestätigt die Zuordnung und verlangt zusätzlich, dass die Tabelle gepflegt wird. Einmal nachtragen reicht nicht.
- Ein Ordner allein genügt nicht: Lose Dateien direkt unter `application/` könnten weiter fehlen, und umbenannte Dateien hinterlassen Einträge, die ins Leere zeigen.

| Weg | Für | Gegen |
|---|---|---|
| Nur eine Regel | schnell | wird wieder vergessen, der Hook schweigt |
| Regel und Test (Vorschlag) | eine fehlende Datei fällt im Testlauf auf | wer eine Datei anlegt, muss sie zuordnen |

- Dateien ohne eigene Bereichsregeln gibt es weiter (nach der Zuordnung 114 von 240, etwa `api/**`, `domain/**`, `application/scene_image/**`). Sie stehen in einer Liste „ohne Scope“, ganze Ordner als ein Eintrag, die 19 losen Dateien unter `application/` einzeln.

### Decided

- Zuordnung und eigener Ordner für die Freigabe (Owner, 2026-12-26).
- Die Tabelle wird gepflegt; als Kriterium 4 aufgenommen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Pflegeregel freigegeben

### Discussed

- Regel und Test für die dauerhafte Pflege der Tabelle vorgelegt, Wortlaut in der Spec.

### Decided

- Freigegeben („113 passt“) (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Umsetzung

### Discussed

- 14 Dateien nach `application/world_approval/` verschoben (neu dazu: `__init__.py` nur mit Docstring), nur Importzeilen geändert.
- Scopes-Tabelle und Pflegeregel ergänzt, Test `Backend/tests/architecture/test_scopes.py` angelegt. Er war vor der Änderung rot (29 Dateien ohne Zuordnung).
- Probe mit absichtlichen Verstößen (neue Datei ohne Zuordnung, toter Eintrag in der Liste und in der Tabelle): jeweils rot.
- Tests mit PostgreSQL: Backend 2329 bestanden, 10 übersprungen (Live-Tests); Tools 187 bestanden.
- Nebenbefund, nicht geändert: Unter `__pycache__/` in `application/` und `domain/` sind fünf `.d.er`-Dateien eingecheckt. Der Test übergeht `__pycache__`.

### Decided

- Keine neuen Entscheidungen.

### Open

- Nichts.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-113` ist abgeschlossen (Owner).

### Open

- Nichts.
