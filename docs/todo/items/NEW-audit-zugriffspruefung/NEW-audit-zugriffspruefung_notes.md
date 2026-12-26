# NEW-audit-zugriffspruefung — Zugriffsprüfung in die Operationen holen und nur einmal bauen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. Über die heutige API ist kein unbefugter Zugriff möglich. (2026-12-26)
- Next step: Plan vorlegen und Freigabe einholen. (2026-12-26)
- Open:
  - Soll „Zugriff prüft die Operation, nicht der Router“ eine Architekturregel werden? Bisher steht das nirgends (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `Backend/src/story_game/api/routers/runs.py`, `Backend/src/story_game/application/game_state/`

State confirmed after entry 2026-12-26 — Befund aus dem Audit (d19e627cefe8)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Ohne eigene Prüfung: `UpdateGameConfiguration` (`game_state/update_configuration.py`) und seit 0.7.0 `EditRunCharacter` (`game_state/edit_character.py`). Ihre Anfragen enthalten keine Identität.
- Geschützt sind sie nur, weil der Router vorher `LoadGame` aufruft (`runs.py:276` und `runs.py:329`, dort mit dem Kommentar „Loading is the membership check“). Ein zweiter Aufrufer ohne diesen Schritt könnte fremde Spiele ändern.
- Das Muster breitet sich aus: Beim Audit auf 0.6.11 war es eine Stelle, mit 0.7.0 sind es zwei.
- Dieselbe Prüfung samt Meldung ist fünfmal ausgeschrieben: `game_state/load_game.py:43`, `load_player_input.py:44`, `submit_story_turn.py:72`, `replay_story_input.py:76`, `rewind_story_to_input.py:108`. `play_story_turn.py:301` sieht ähnlich aus, ermittelt aber die gesteuerten Figuren.
- Kein förmlicher Verstoß: Regel 10 verlangt Sperren in der Operation nur für das Entfernen. Der Befund ist ein Risiko, keine Lücke.
- **Vorschlag:** eine kleine Funktion neben `RunAccessDenied`. Neues Verhalten, deshalb zuerst die Tests.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
