# TASK-115 — Zugriffsprüfung in die Operationen holen und nur einmal bauen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts für diesen Task; gesammelt in STORY-025: kein passender Fehler bei beschädigten Spielständen an drei Stellen. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Gemeinsame Mitgliedsprüfung, auch in den zwei Operationen ohne Prüfung (Owner, 2026-12-26)
  - Neue Architekturregel 12 „Access to a run“ freigegeben, Wortlaut in der Spec (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
  - Auch die vier Szenenbild-Operationen nutzen die gemeinsame Prüfung (Planungs-Session, 2026-12-26)
  - `ExecuteStoryTurn` bleibt, er fällt unter die Ausnahme der Regel (Planungs-Session, 2026-12-26)
- References: Spec TASK-115_spec.md; `Backend/src/story_game/application/game_state/membership.py`

State confirmed after entry 2026-12-26 — Abschluss (bfd53aebddcc)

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

## 2026-12-26 — Umsetzung

### Discussed

- Die Prüfung steht in `game_state/membership.py` (`check_run_membership`, `load_member_run`); alle Stellen der Spec benutzen sie, dazu `LoadContinuationOptions`. Die Einstellungen prüfen vor der Validierung.
- Tests: Backend 2535 bestanden, 10 übersprungen; Tools 187 bestanden; mypy unverändert. Neu sind ein API-Test je Endpunkt zur Reihenfolge der Ablehnungen und Operationstests für Nichtmitglieder.
- Durchsicht der übrigen Operationen mit `run_id`: Keine schreibt die Prüfung sonst noch aus. `StartPlaythrough`, `PlayStoryTurn` und `RequestSceneImage` prüfen über `LoadGame`. `_controlled_entity_ids` in `PlayStoryTurn` bleibt, es ermittelt die gesteuerten Figuren.
- Reihenfolge bei „laufender Zug“ und „veralteter Stand“ zugleich (Figur): PostgreSQL meldet zuerst den veralteten Stand, das Testdouble den laufenden Zug. Durch den Task unverändert.

### Decided

- Nichts.

### Open

- `ListSceneImages`, `LoadSceneImage`, `LoadSceneImageContent`, `ArchiveSceneImage`: Die Identität steht in der Anfrage, gefiltert wird aber in `PostgresSceneImageStore` (Nichtmitglied: leere Liste bzw. „nicht gefunden“ statt 403). Nichts ist ungeschützt. Empfehlung: vor `TASK-118` entscheiden, ob die Regel diesen Weg zulässt oder die Operationen umgebaut werden.
- `ExecuteStoryTurn` umschließt `PlayStoryTurn` und setzt nach jedem Fehlschlag die Eingabe auf `failed`, auch nach einer Ablehnung. Es läuft heute nur nach `SubmitStoryTurn` oder `ReplayStoryInput`.
- Figur ändern: Früher meldete das Laden einen beschädigten Spielstand als 500 `persistence_consistency_failed`. Jetzt liest ihn nur noch der Schreibweg, der ihn nicht so übersetzt (422 oder ungefangener Fehler). Nur bei kaputten Daten.

## 2026-12-26 — Nacharbeit nach der Prüfung

### Discussed

- Die Planungs-Session hat nach ihrer Prüfung zwei Ergänzungen verlangt.
- `ListSceneImages`, `LoadSceneImage`, `LoadSceneImageContent` und `ArchiveSceneImage` prüfen jetzt selbst (`scene_image/run_access.py`, auf `load_member_run`). Kein anderer Aufrufer nutzte den `SceneImageReader`; der Filter in `PostgresSceneImageStore` und die Identität im Port sind entfallen. Nach außen unverändert: leere Liste bzw. 404, nie 403; Datenbank nicht erreichbar 503.
- `commit_changes` übersetzt Fehler beim Lesen des gespeicherten Stands wie `load_state`; eine unzulässige Änderung bleibt 422.
- Für `TASK-118`: `ExecuteStoryTurn` hat keine eigene Prüfung und fällt unter die Ausnahme der Regel, weil er nur nach `SubmitStoryTurn` oder `ReplayStoryInput` läuft. `PlayStoryTurn`, `StartPlaythrough` und `RequestSceneImage` prüfen über `LoadGame`; die Szenenbild-Operationen über `is_run_member`.

### Decided

- Szenenbilder auf die gemeinsame Prüfung umstellen, Fehlercode bei beschädigtem Stand wiederherstellen, `ExecuteStoryTurn` lassen (Planungs-Session, 2026-12-26).

### Open

- `update_configuration`, `commit_turn` und `rewind` lesen den Stand ohne diese Übersetzung. Nicht geändert.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-115` ist abgeschlossen (Owner).

### Open

- Nichts für diesen Task. In den Notizen von `STORY-025` gesammelt: kein passender Fehler bei beschädigten Spielständen an drei Stellen.
