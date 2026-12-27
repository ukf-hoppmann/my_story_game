# TASK-133 — Spezifikation: Seite „Ziele“

Vom Owner am 2026-12-27 freigegeben. Verhalten und Regeln stehen in
`STORY-026_spec.md` und in der Architektur; hier stehen Bausteine und Formen.

## Backend

Drei Operationen in `application/main_quest/`, jede mit eigener Prüfung der
Mitgliedschaft; gespeichert wird über `StateChangeWriter.commit_changes` wie beim
Ändern einer Figur:

| Operation | Wirkung |
|---|---|
| `AbandonGoal` | offen → aufgegeben, `ended_at` = letzter Zug, mindestens 1 |
| `ReopenGoal` | beendet → offen, `ended_at` leer; nicht, wenn eine andere Hauptquest offen ist |
| `RecheckMainQuest` | `CheckMainQuest` über die Züge seit Beginn, höchstens die letzten 20; ein Ende geht durch `ApproveGoals` |

Verbindliche Schnittstelle, je mit `{"base_revision": n}`:

| Anfrage | Antwort 200 |
|---|---|
| `POST /api/v1/runs/{run_id}/goals/{goal_id}/abandon` | `GameStateModel`, wie beim Ändern einer Figur |
| `POST /api/v1/runs/{run_id}/goals/{goal_id}/reopen` | `GameStateModel` |
| `POST /api/v1/runs/{run_id}/goals/{goal_id}/check` | `{outcome, quote, game_state}` |

`outcome` ist `open`, `completed` oder `failed`; `quote` ist die Textstelle oder
`null`; `game_state` hat nur bei einem Ende eine neue Revision. Ein Ende ohne
Belegstelle meldet `open`.

| Fall | Status und Code |
|---|---|
| Ziel unbekannt | 404 `goal_not_found` |
| Zug läuft, Stand veraltet | 409 `turn_in_progress`, `revision_conflict` (vorhanden) |
| Quests für das Spiel aus | 409 `quests_disabled` |
| Prüfen oder Aufgeben, aber nicht offen | 409 `goal_not_open` |
| Wieder öffnen, aber offen | 409 `goal_not_ended` |
| Wieder öffnen, andere Hauptquest offen | 409 `main_quest_already_open` |
| Prüfen ohne Weltverfolgung | 409 `world_tracking_disabled` |
| Prüfen, noch kein Zug seit Beginn | 409 `goal_nothing_to_check` |
| Modell antwortet auch beim zweiten Mal nicht | 502 `story_model_unavailable` (vorhanden) |

- Prüfen läuft in der Anfrage selbst, wie der Vorschlag im Wizard. Alle
  Sperrgründe werden vor dem Modellaufruf geprüft. Hat sich der Stand während
  des Aufrufs geändert, kommt `revision_conflict`, und nichts wird gespeichert.
- „Seit Beginn“ sind die Züge nach `started_at`; ohne `started_at` alle.

## Oberfläche

- `PlayNav` bekommt den Reiter `goals`; die Seite liegt unter
  `routes/Play/Goals/` und nimmt wie „Welt“ die ganze Breite.
- Oben die offene Hauptquest mit „Noch mal prüfen“ und „Aufgeben“, darunter
  „Beendet“, neueste zuerst, mit Status, Beginn und Ende („seit der Eröffnung“,
  „Zug 3 bis 12“) und „Wieder öffnen“.
- Ergebnis des Prüfens unter der Quest: erledigt oder gescheitert mit der
  Textstelle, sonst „Die Quest ist noch offen.“
- Ist keine offen: „Mit dem nächsten Zug bekommst du eine neue Hauptquest.“ Ist
  die Weltverfolgung aus, stattdessen, dass so lange keine neue entsteht.
- Während ein Zug läuft, sind die Knöpfe gesperrt, mit Hinweis.
- „Noch mal prüfen“ ist gesperrt, solange die Weltverfolgung aus ist, mit Hinweis.
- Ablauf der Aktionen in einem Hook, Sortierung und Zeitangaben als Funktionen
  ohne React.

Drei Nacharbeiten im Frontend:

- `TurnScheduleSettings` und `ImageAutomationSettings` nutzen `ToggleField`
  (`frontend` Regel 5).
- Der Hinweis zu den gleichzeitigen Modellaufrufen (`callsHint`) nennt bis zu
  fünf Aufrufe, der fünfte prüft die Hauptquest.
- Der letzte Schritt des Wizards ist bei 390 px rechts abgeschnitten, auch die
  neuen Felder der Hauptquest: Knopfreihe und Figurenzeilen umbrechen.

## Tests

- Backend: jede Aktion erlaubt und je Sperrgrund abgelehnt, fremdes Spiel, Zug
  läuft, Auswahl der höchstens 20 Züge.
- Frontend: Seite mit offener, ohne offene und mit beendeten Quests, Ergebnis des
  Prüfens, Sperre im Zug, ohne Quests kein Reiter; Ansicht bei 390 px.
