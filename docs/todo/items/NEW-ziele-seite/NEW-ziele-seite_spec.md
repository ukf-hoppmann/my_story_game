# NEW-ziele-seite — Spezifikation: Seite „Ziele“

Vorschlag vom 2026-12-27, noch nicht freigegeben. Verhalten und Regeltexte sind
freigegeben (`STORY-026_spec.md`). Mit diesem Task kommen `story-turn` Regel 9 und
die Ergänzung zu `persistence` Regel 3 in die Architektur.

## Backend

Drei Operationen in `application/main_quest/`, jede mit eigener Prüfung der
Mitgliedschaft; gespeichert wird über `StateChangeWriter.commit_changes` wie beim
Ändern einer Figur:

| Operation | Wirkung |
|---|---|
| `AbandonGoal` | offen → aufgegeben, `ended_at` = letzter Zug, mindestens 1 |
| `ReopenGoal` | beendet → offen, `ended_at` leer; nicht, wenn eine andere Hauptquest offen ist |
| `RecheckMainQuest` | `CheckMainQuest` über die Züge seit Beginn, höchstens die letzten 20; ein Ende geht durch `ApproveGoals` |

| Anfrage (je mit `base_revision`) | Antwort |
|---|---|
| `POST /runs/{id}/goals/{goal_id}/abandon` | neuer Spielstand |
| `POST /runs/{id}/goals/{goal_id}/reopen` | neuer Spielstand |
| `POST /runs/{id}/goals/{goal_id}/check` | `outcome`, `quote`, Spielstand (neu nur bei einem Ende) |

- 404 bei unbekanntem Ziel; 409, wenn ein Zug läuft, der Stand veraltet ist,
  Quests aus sind oder der Status des Ziels nicht passt.
- Prüfen läuft in der Anfrage selbst, wie der Vorschlag im Wizard. Es ist
  gesperrt, solange die Weltverfolgung aus ist (§6d) oder noch kein Zug seit
  Beginn der Quest erzählt ist.

## Oberfläche

- `PlayNav` bekommt den Reiter `goals`; die Seite liegt unter
  `routes/Play/Goals/` und nimmt wie „Welt“ die ganze Breite.
- Oben die offene Hauptquest mit „Noch mal prüfen“ und „Aufgeben“, darunter
  „Beendet“, neueste zuerst, mit Status, Beginn und Ende („seit der Eröffnung“,
  „Zug 3 bis 12“) und „Wieder öffnen“.
- Ergebnis des Prüfens unter der Quest: erledigt oder gescheitert mit der
  Textstelle, sonst „Die Quest ist noch offen.“
- Ist keine offen: „Mit dem nächsten Zug bekommst du eine neue Hauptquest.“
- Während ein Zug läuft, sind die Knöpfe gesperrt, mit Hinweis.
- Ablauf der Aktionen in einem Hook, Sortierung und Zeitangaben als Funktionen
  ohne React.

Zwei Nacharbeiten im Frontend:

- `TurnScheduleSettings` und `ImageAutomationSettings` nutzen `ToggleField`
  (`frontend` Regel 5).
- Der letzte Schritt des Wizards ist bei 390 px rechts abgeschnitten, auch die
  neuen Felder der Hauptquest: Knopfreihe und Figurenzeilen umbrechen.

## Tests

- Backend: jede Aktion erlaubt und je Sperrgrund abgelehnt, fremdes Spiel, Zug
  läuft, Auswahl der höchstens 20 Züge.
- Frontend: Seite mit offener, ohne offene und mit beendeten Quests, Ergebnis des
  Prüfens, Sperre im Zug, ohne Quests kein Reiter; Ansicht bei 390 px.
