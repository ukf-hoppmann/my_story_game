# TASK-119 — Typprüfung für das Backend einrichten

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - mypy in Standardstrenge, alle Meldungen beheben (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-119_spec.md; `docs/development/architecture.md` Regel 2 (typisierter Vertrag); `TASK-114`, `TASK-120`

State confirmed after entry 2026-12-26 — Abschluss (a2c4e3e3f218)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Die Architektur beruht auf typisierten Anfragen und Ergebnissen, im Projekt ist aber keine Typprüfung eingerichtet.
- Probelauf mit mypy 2.5.0 ohne Konfiguration auf 0.7.0: 85 Fehler in 15 von 270 Dateien. Ob echte Fehler darunter sind, ist nicht untersucht; alle Tests sind grün.

| Datei | Fehler |
|---|---|
| `application/approve_world_changes.py` | 51 |
| `infrastructure/llm/openai_compatible/turn_extraction_wire.py` | 10 |
| `application/follow_scene.py` | 5 |
| übrige zwölf Dateien | 19 |

- Ein Teil entsteht durch Notlösungen im Code, etwa die Handle-Felder in `ApproveWorldChangesRequest` mit Standardwert `None` und `# type: ignore`.
- Reihenfolge: erst `TASK-114`, sonst werden 51 Stellen repariert, die danach umgebaut werden.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Vorgehen

### Discussed

- Werkzeug: mypy, weil der Probelauf damit vorliegt. Strenge: Standard. Die strenge Stufe würde deutlich mehr melden, vor allem fehlende Angaben, und lässt sich später schrittweise einschalten.
- Alle Fehler werden behoben, keine Datei ausgenommen. Findet sich ein echter Fehler, wird er mit Test behoben und im Bericht genannt.
- Reihenfolge: nach `TASK-114`, weil 51 der 85 Fehler in der Datei stecken, die dort geteilt wird.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Werkzeug und Strenge vorgestellt.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Neuer Stand von `main`

### Discussed

- Mit dem Zug ohne Eingabe (Backend 0.8.0) meldet mypy 87 statt 85 Fehler in 17 Dateien. Neu: `generate_story.py` und `story_generation_wire.py`, beide weil Eingabe oder Anweisung leer sein kann.

### Decided

- Nichts Neues entschieden.

### Open

- Nichts.

## 2026-12-26 — Umsetzung

### Discussed

- `mypy` in `Backend/`: keine Meldung in 277 Quelldateien (mypy 2.5.0, mit `warn_unused_ignores`). Vorher 37 Meldungen in 17 Dateien, davon eine überflüssige Ausnahme.
- Jede Meldung geprüft: kein echter Fehler, nur ungenaue Angaben. Deshalb kein neuer Test.
- Im Quelltext steht kein `# type: ignore` mehr. `Any` neu an einer Stelle mit Begründung (`turn_extraction_wire.py`, dynamisches Schema). Drei Arten `assert` an Stellen, an denen die Datenbank oder die Anfrage immer einen Wert liefert.
- Neu: `CharacterProfile.with_fields`, `StoryGenerationRequest.current_text`. Die Schemata der Zug-Extraktion sind unverändert (verglichen).
- Tests: Backend 2593 bestanden, 10 übersprungen; Tools 187 bestanden.

### Decided

- Nichts Neues entschieden.

### Open

- Nichts.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-119` ist abgeschlossen (Owner).

### Open

- Nichts.
