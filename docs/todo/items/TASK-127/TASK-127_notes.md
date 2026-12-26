# TASK-127 — Kleine Funde aus dem Audit beheben

## State

- Goal/Status: Angelegt, noch nicht begonnen. (2026-12-26)
- Next step: Die vier offenen Fragen mit dem Owner klären. (2026-12-26)
- Open:
  - Frage 1: „Ziele“ in der Navigation entfernen oder mit Funktion füllen? (2026-12-26)
  - Frage 2: Rest nach einem 20er-Fenster schon beim nächsten Zug zusammenfassen oder so lassen? (2026-12-26)
  - Frage 3: Frontend-Tests neben dem Code und die Tests der Werkzeuge in `tools/tests` lassen? (2026-12-26)
  - Frage 4: Die fünf `*.d.er`-Dateien löschen? (2026-12-26)
- Decided:
  - `TASK-054` (Ablage der Tests) geht in Frage 3 auf (Owner, 2026-12-26)
  - Sammel-Task für die kleinen Funde anlegen (Owner, 2026-12-26)
- References: Spec TASK-127_spec.md; STORY-025, TASK-112, TASK-115, TASK-117, TASK-120, TASK-121, TASK-122, TASK-054

State confirmed after entry 2026-12-26 — Ablage der Tests aus TASK-054 (7fe3327e2515)

## 2026-12-26 — Anlage

### Discussed

- Bei der Umsetzung von `STORY-025` sind Kleinigkeiten aufgefallen, die zu keinem der zwölf Tasks gehörten. Der Owner möchte sie in einem Task sammeln.
- Platz: `STORY-025` ist abgeschlossen und bleibt es. Der Task hängt an `EPIC-002`, weil dort auch die übrigen Arbeiten an Spielbildschirm und Zugablauf liegen; er ist dafür nicht nötig.
- Beim Prüfen am Code: Die Kopien von `formatDateTime` aus der Liste von `TASK-121` sind schon weg und stehen deshalb nicht mehr in der Spec.

**Offene Fragen mit Empfehlung:**

1. „Ziele“ in der Navigation: entfernen, bis es eine Ansicht dafür gibt. Alternative: eine Ansicht bauen, das wäre ein eigener Task.
2. Rest nach einem 20er-Fenster: so lassen. Er tritt nur bei großem Rückstand auf, und es geht nichts verloren, der Rest kommt nur später.
3. Frontend-Tests: neben dem Code lassen. So ist es bei Vitest üblich, und alle liegen heute dort. Es braucht nur die Entscheidung des Owners, weil die Testregel des Harness davon abweicht.
4. `*.d.er`-Dateien: löschen. Sie liegen in `__pycache__`, das sonst nicht versioniert wird, und kein Code nutzt sie.

### Decided

- Sammel-Task anlegen (Owner).

### Open

- Die vier Fragen oben.

## 2026-12-26 — Ablage der Tests aus TASK-054

### Discussed

- `TASK-054` stellte dieselbe Frage wie Frage 3 und nahm zusätzlich `tools/tests` mit. Die Harness-Config kennt nur einen Testordner, `Backend/tests`.
- Möglichkeiten aus `TASK-054`: Frontend als Teilprojekt mit eigenem Testordner, bewusste Ausnahme für Tests neben dem Code, Umzug nach `Frontend-Web/tests`. Bei einem Umzug braucht es einen eigenen Eintrag für die Umsetzung.
- Empfehlung bleibt: neben dem Code lassen, `tools/tests` ebenso, und beides als bewusste Ausnahme festhalten.

### Decided

- `TASK-054` hier zusammenführen (Owner).

### Open

- Frage 3 mit `tools/tests`, siehe Kopf.
