# TASK-119 — Typprüfung für das Backend einrichten

## State

- Goal/Status: Vorgehen vom Owner bestätigt, Umsetzung steht an. (2026-12-26)
- Next step: Umsetzen. (2026-12-26)
- Open: nichts
- Decided:
  - mypy in Standardstrenge, alle Meldungen beheben (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-119_spec.md; `docs/development/architecture.md` Regel 2 (typisierter Vertrag); `TASK-114`, `TASK-120`

State confirmed after entry 2026-12-26 — Neuer Stand von `main` (6e1d481f3d91)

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
