# NEW-audit-typpruefung — Typprüfung für das Backend einrichten

## State

- Goal/Status: Probelauf gemacht, nicht eingerichtet. (2026-12-26)
- Next step: Nach `NEW-audit-weltfreigabe` Werkzeug und Strenge entscheiden. (2026-12-26)
- Open:
  - mypy oder pyright; Empfehlung mypy, weil der Probelauf damit schon vorliegt (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` Regel 2 (typisierter Vertrag); `NEW-audit-weltfreigabe`, `NEW-audit-ci`

State confirmed after entry 2026-12-26 — Befund aus dem Audit (350f09e129f0)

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
- Reihenfolge: erst `NEW-audit-weltfreigabe`, sonst werden 51 Stellen repariert, die danach umgebaut werden.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
