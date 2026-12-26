# TASK-115 — Zugriffsprüfung in die Operationen holen und nur einmal bauen

## State

- Goal/Status: Vorgehen und Architekturregel vom Owner bestätigt, nicht begonnen. (2026-12-26)
- Next step: Umsetzen, sobald alle Tasks der Story besprochen sind. (2026-12-26)
- Open: nichts
- Decided:
  - Gemeinsame Mitgliedsprüfung, auch in den zwei Operationen ohne Prüfung (Owner, 2026-12-26)
  - Neue Architekturregel 12 „Access to a run“ freigegeben, Wortlaut in der Spec (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-115_spec.md; `Backend/src/story_game/api/routers/runs.py`, `Backend/src/story_game/application/game_state/`

State confirmed after entry 2026-12-26 — Bestätigt (a7680cfdd04e)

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

## 2026-12-26 — Vorgehen und Regelvorschlag

### Discussed

- Alle Anfragen der Anwendungsschicht mit `run_id` durchgesehen: Ohne Identität sind nur `UpdateGameConfigurationRequest` und `EditRunCharacterRequest`. `CommitCompletedTurnRequest` hat auch keine, wird aber nur innerhalb des Zugs nach dessen Prüfung aufgerufen; die `…PersistenceRequest`-Typen gehören zur Datenbankschnittstelle.
- Vorgehen: eine gemeinsame Prüfung neben `RunAccessDenied`, benutzt von den fünf Operationen, die sie heute selbst ausschreiben, und neu von den beiden ohne Prüfung. Zuerst die Tests für Nichtmitglieder.
- Der Router für die Einstellungen lädt das Spiel weiterhin, weil er die aktuellen Werte braucht; der für die Figur nicht mehr.
- Vorschlag für `architecture.md`, neue Regel 12 „Access to a run“:
  > An operation that reads or changes a run on behalf of a caller MUST take the caller's identity in its request and check the membership itself, with the shared membership check. A router or another caller MUST NOT be the only guard. Operations that run only inside such an operation are exempt.

| Weg | Für | Gegen |
|---|---|---|
| Mit Regel (Empfehlung) | das Muster hat sich mit 0.7.0 schon einmal kopiert; ein Test in `TASK-118` kann die Regel prüfen | eine Regel mehr |
| Nur die zwei Stellen beheben | weniger Text | der nächste Endpunkt kann es wieder vergessen |

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Vorgehen und Regeltext vorgelegt.

### Decided

- Bestätigt („Beides passt“); die Regel steht als Kriterium 6 (Owner, 2026-12-26).

### Open

- Nichts.
