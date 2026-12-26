# TASK-113 — Scope-Pfade an die Dateien anpassen, die sie regeln (Spec)

## Ziel

Jede Datei unter `Backend/src/story_game` ist einem Scope zugeordnet oder bewusst als „ohne Scope“ geführt, und das bleibt so.

## Zuordnung

| Scope | neu erfasst (unter `Backend/src/story_game/application/`) |
|---|---|
| `story-turn` | Ordner `world_approval/**`; `apply_selection_budget.py`, `expand_one_hop.py`, `populate_scene_locations.py`, `resolve_mentioned_entities.py`, `load_player_input.py`, `replay_story_input.py`, `rewind_story_to_input.py` |
| `llm-integration` | `generate_story.py`, `story_initialization.py`, `initialize_story.py`, `initial_world_extraction.py`, `merge_extraction_parts.py`, `reconcile_seed_character.py`, `propose_game_run.py`, `confirm_game_run_proposal.py` |
| `persistence` | `interrupt_pending_turns.py` |

Die Regeltexte der Scopes ändern sich nicht.

## Ordner `application/world_approval/`

`approve_world_changes.py`, `approve_initial_world.py`, `approve_story_turn_changes.py`, `apply_condition_changes.py`, `check_item_deactivations.py`, `fill_character_profile.py`, `find_body_part_items.py`, `find_equal_entry.py`, `follow_scene.py`, `keep_last_location.py`, `redirect_duplicate_entities.py`, `replace_text_handles.py`, `report_cleaned_items.py`, `scene_fact_expiry.py`. Der Umzug ändert nur Importe.

## Pflege

- **Regel** in `architecture.md` unter der Scopes-Tabelle (freigegeben vom Owner am 2026-12-26):
  > A change that adds, moves, or renames a file under `Backend/src/story_game` MUST, in the same change, assign it to a scope in this table or list it as a file without a scope. Enforced by: `Backend/tests/architecture/test_scopes.py`.
- **Test** `Backend/tests/architecture/test_scopes.py`: Er schlägt fehl, wenn eine Datei weder einem Scope noch der Liste „ohne Scope“ zugeordnet ist oder wenn ein Eintrag auf keine Datei passt. Er benutzt denselben Pfadabgleich wie der Hook.
- **Liste „ohne Scope“** im Test, ganze Ordner als ein Eintrag, lose Dateien unter `application/` einzeln.
