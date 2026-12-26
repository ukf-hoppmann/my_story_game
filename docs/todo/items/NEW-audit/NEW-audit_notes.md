# NEW-audit — Audit: Befunde zu Architektur, Modularität und Duplikaten beheben

## State

- Goal/Status: Audit gemacht, Befunde auf 12 Tasks verteilt; keine Umsetzung begonnen. (2026-12-26)
- Next step: Owner gibt den ersten Task frei; Empfehlung `NEW-audit-provider-adapter`. (2026-12-26)
- Open: nichts
- Decided:
  - Story „Audit“ mit einem Task je abgegrenzter Aufgabe anlegen und die Befunde übertragen (Owner, 2026-12-26)
- References: alle Tasks `NEW-audit-…`; TASK-006 (Einführung der Operationsarchitektur), TASK-039 (automatische Szenenbilder)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (0055ada212ec)

## 2026-12-26 — Befund aus dem Audit

### Discussed

**Fragen des Owners:** Wird die Architektur eingehalten? Wird wirklich modular als Composite gebaut oder in fester Reihenfolge ohne Austauschbarkeit? Wird Code häufig dupliziert?

**Antwort:** Ja, weitgehend eingehalten und wirklich komponiert. Duplikate sind selten, ballen sich aber in den Provider-Adaptern.

**Messwerte.** Das Audit lief auf Backend 0.6.11. Für die Tasks wurde alles auf 0.7.0 (`f07f61f`) nachgemessen; Zeilenangaben in den Tasks gelten für diesen Stand.

| Prüfung | 0.6.11 | 0.7.0 |
|---|---|---|
| Importe gegen die Schichtrichtung | 0 | 0 |
| Importzyklen | 0 | 0 |
| Exakt kopierte Zeilen Backend / Frontend (jscpd ab 6 Zeilen, 60 Token) | 2,29 % / 1,12 % | 2,24 % / 1,07 % |
| `approve_world_changes.py`, davon Klasse `ApproveWorldChanges` | 1063 / 738 Zeilen | 1150 / 816 Zeilen |
| Fehler mit mypy ohne Konfiguration, davon in `approve_world_changes.py` | 81 / 49 | 85 / 51 |
| Backend-Tests mit PostgreSQL | nur Persistenz und API: 304 grün | 2287 grün, 10 Live-Tests übersprungen |
| Frontend-Tests | 345 grün | 357 grün |

**Kein Mangel:** Die feste Reihenfolge in den Workflows (z. B. `PlayStoryTurn`) verlangt Regel 4 der Architektur. Austauschbar sind die Schritte selbst, nicht ihre Reihenfolge.

**Korrekturen gegenüber dem ersten Bericht:**
- Nicht vier, sondern sieben Operationen haben Standardbausteine im Konstruktor (`NEW-audit-verdrahtung`).
- Mit 0.7.0 ist eine zweite Operation ohne eigene Zugriffsprüfung dazugekommen (`NEW-audit-zugriffspruefung`).
- Dieselbe Scope-Lücke wie bei `story-turn` besteht auch bei `llm-integration` (`NEW-audit-scope-pfade`).

**Empfohlene Reihenfolge:**
1. `NEW-audit-provider-adapter`: klar abgegrenzt, wenig Risiko.
2. `NEW-audit-scope-pfade`, dann `NEW-audit-weltfreigabe`, bevor dort weitere Regeln dazukommen.
3. `NEW-audit-zugriffspruefung`, `NEW-audit-verdrahtung`, `NEW-audit-zusammenfassungs-policy`, `NEW-audit-verlaufsliste` in beliebiger Folge.
4. `NEW-audit-architekturtests`, `NEW-audit-typpruefung`, `NEW-audit-ci`.
5. `NEW-audit-frontend-regeln`, dann `NEW-audit-play-aufteilen`.

**Gesehen, aber kein eigener Task:**
- Automatische Szenenbilder löst das Frontend aus. Das ist so entschieden (`TASK-039`); ob Policies im Frontend liegen dürfen, klärt `NEW-audit-frontend-regeln`.
- Kleine Doppelungen, z. B. die Antwortmodelle in `initial_extraction_wire.py` und `turn_extraction_wire.py` oder die Einstellungen für Welt-Tracking und Szenenbild-Automatik: je unter 40 Zeilen, Zusammenlegen lohnt derzeit nicht.
- Szenenbilder und Katalogeinträge lassen sich noch nicht wiederherstellen oder endgültig löschen: schon in `TASK-063` und `TASK-071`.
- Weitere große Dateien (`prompt_management/operations.py`, `ImageSettings.tsx`, `Wizard.tsx`, `postgres/store.py`) wurden nur nach Größe erfasst, nicht im Einzelnen geprüft.

### Decided

- Story „Audit“ mit einem Task je abgegrenzter Aufgabe anlegen und die Befunde übertragen (Owner, 2026-12-26).

### Open

- Nichts.
