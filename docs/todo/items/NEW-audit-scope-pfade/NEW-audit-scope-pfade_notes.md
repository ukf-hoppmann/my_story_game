# NEW-audit-scope-pfade — Scope-Pfade an die Dateien anpassen, die sie regeln

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Dateiliste mit dem Owner abstimmen; eine Regeländerung braucht seine Freigabe. (2026-12-26)
- Open:
  - Pfade ergänzen oder die Dateien in Pakete (z. B. `application/world_approval/`) verschieben und das Paket eintragen (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` (Scopes-Tabelle), `docs/development/architecture/story-turn.md`, `NEW-audit-weltfreigabe`

State confirmed after entry 2026-12-26 — Befund aus dem Audit (e8b411edb671)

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

- **Empfehlung:** jetzt die Pfade ergänzen; das Paket für die Weltfreigabe zusammen mit `NEW-audit-weltfreigabe` anlegen.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
