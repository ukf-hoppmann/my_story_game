# TASK-127 — Kleine Funde aus dem Audit beheben

## State

- Goal/Status: Die 13 Punkte werden einzeln mit dem Owner besprochen; Punkt 1 ist entschieden. (2026-12-26)
- Next step: Punkt 2 („Ziele“) besprechen. (2026-12-26)
- Open:
  - Punkte 3 bis 13 besprechen (2026-12-26)
  - Frage 1: „Ziele“ in der Navigation und im Seitenfeld ausblenden, bis das Spiel Ziele anlegt? (2026-12-26)
  - Frage 2: Rest nach einem 20er-Fenster schon beim nächsten Zug zusammenfassen oder so lassen? (2026-12-26)
  - Frage 3: Frontend-Tests neben dem Code lassen? (2026-12-26)
  - Frage 4: Die fünf `*.d.er`-Dateien löschen? (2026-12-26)
- Decided:
  - Punkt 1: Eingabefeld beheben (Owner, 2026-12-26)
  - Alle 13 Punkte einzeln der Reihe nach besprechen (Owner, 2026-12-26)
  - Sammel-Task für die kleinen Funde anlegen (Owner, 2026-12-26)
- References: Spec TASK-127_spec.md; STORY-025, TASK-112, TASK-115, TASK-117, TASK-120, TASK-121, TASK-122

State confirmed after entry 2026-12-26 — Besprechung der 13 Punkte (76b448c7a15d)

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

## 2026-12-26 — Besprechung der 13 Punkte

### Discussed

Der Owner möchte die Punkte der Spec einzeln und der Reihe nach besprechen. Ablauf: erst Bedienung (1 bis 4), dann Verhalten (5 bis 7), dann Code und Doku (8 bis 13).

**Punkt 1, Eingabefeld nach dem Wechsel zu „Welt“ und zurück:** Der Text bleibt, das Feld zeigt aber nur eine Zeile. Empfehlung: beheben, kleine Änderung ohne Nachteil.

**Punkt 2, „Ziele“:** Beim Prüfen am Code gefunden: Weder ein Zug noch der Spielstart legt Ziele an. Auch das Feld „Ziele“ neben der Geschichte bleibt deshalb immer leer („Noch keine Ziele bekannt.“). Die Datenbank und der Kontext für das Modell könnten Ziele aufnehmen.

### Decided

- Punkt 1: beheben (Owner).

### Open

- Punkte 2 bis 13.
