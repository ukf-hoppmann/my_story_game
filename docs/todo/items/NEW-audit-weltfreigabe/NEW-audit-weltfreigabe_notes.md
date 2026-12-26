# NEW-audit-weltfreigabe — Freigabe der Weltänderungen in eigene Schritte teilen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Schnitt und Plan vorlegen, nachdem die Scope-Pfade stimmen. (2026-12-26)
- Open:
  - Zeitpunkt: STORY-024 ändert dieselbe Datei; nicht parallel zu deren Tasks umbauen (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` Regel 1, `story-turn` Regel 4; STORY-024, TASK-064 (gleiches Vorgehen bei den Szenenbildern)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (cca51a253d01)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `approve_world_changes.py` hat 1150 Zeilen, die Klasse `ApproveWorldChanges` 816. Allein der Steckbrief in 0.7.0 brachte 87 Zeilen dazu. 19 von 33 Backend-Commits seit dem 21.12. haben die Datei geändert.
- Verstoß gegen Regel 1: Eine wachsende Klasse muss geteilt werden, wenn ihre Teile aus verschiedenen Gründen geändert werden.
- Die zehn Einzelregeln sind gut ausgelagert (`FindBodyPartItems`, `FollowScene`, …). Jede ist aber an anderer Stelle von Hand eingebaut: Konstruktor, `apply`, `_entity_references`, `_build` (165 Zeilen), `_units` oder `_attempt` (97 Zeilen), dazu `DropCause`.
- **Vorgeschlagener Schnitt:**
  1. Referenzen auflösen und umleiten
  2. Operationen bauen (`_build`, `_Built`)
  3. Einheiten bilden, z. B. Umzug als Paar (`_units`)
  4. Anwenden und Konflikte lösen (`_fold`, `_attempt`, `_conflicting`)
  5. Verworfenes berichten (`_report_drops`)
- Dabei fallen voraussichtlich viele der 51 Typfehler dieser Datei weg: `_build` benutzt dieselbe Schleifenvariable für verschiedene Typen.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
