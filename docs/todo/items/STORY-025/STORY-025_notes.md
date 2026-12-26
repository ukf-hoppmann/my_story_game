# STORY-025 — Audit: Befunde zu Architektur, Modularität und Duplikaten beheben

## State

- Goal/Status: Alle 12 Tasks sind auf `claude/dazzling-babbage-evz0k4` umgesetzt und geprüft; `main` ist inzwischen weiter und wird eingearbeitet. (2026-12-26)
- Next step: `main` in den Branch holen, alles erneut prüfen, dann den Owner nach dem Merge fragen. (2026-12-26)
- Open:
  - 33 Dateien mit Konflikten zu `main` und doppelte Migrationsnummer 023, siehe letzter Eintrag (2026-12-26)
- Decided:
  - Jeder Task wird in einer eigenen neuen Session mit Sonnet umgesetzt (Owner, 2026-12-26)
  - Alle 12 Tasks umsetzen; `main` bleibt bis zur Freigabe des Merges unberührt (Owner, 2026-12-26)
  - Tasks einzeln durchgehen; passt alles, werden alle am Stück umgesetzt (Owner, 2026-12-26)
  - Story „Audit“ mit einem Task je abgegrenzter Aufgabe anlegen und die Befunde übertragen (Owner, 2026-12-26)
- References: `TASK-112` bis `TASK-123`; TASK-006 (Einführung der Operationsarchitektur), TASK-039 (automatische Szenenbilder)

State confirmed after entry 2026-12-26 — Gesamtprüfung, `main` ist weiter (feb1047384db)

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
- Nicht vier, sondern sieben Operationen haben Standardbausteine im Konstruktor (`TASK-116`).
- Mit 0.7.0 ist eine zweite Operation ohne eigene Zugriffsprüfung dazugekommen (`TASK-115`).
- Dieselbe Scope-Lücke wie bei `story-turn` besteht auch bei `llm-integration` (`TASK-113`).

**Empfohlene Reihenfolge:**
1. `TASK-112`: klar abgegrenzt, wenig Risiko.
2. `TASK-113`, dann `TASK-114`, bevor dort weitere Regeln dazukommen.
3. `TASK-115`, `TASK-116`, `TASK-117`, `TASK-123` in beliebiger Folge.
4. `TASK-118`, `TASK-119`, `TASK-120`.
5. `TASK-121`, dann `TASK-122`.

**Gesehen, aber kein eigener Task:**
- Automatische Szenenbilder löst das Frontend aus. Das ist so entschieden (`TASK-039`); ob Policies im Frontend liegen dürfen, klärt `TASK-121`.
- Kleine Doppelungen, z. B. die Antwortmodelle in `initial_extraction_wire.py` und `turn_extraction_wire.py` oder die Einstellungen für Welt-Tracking und Szenenbild-Automatik: je unter 40 Zeilen, Zusammenlegen lohnt derzeit nicht.
- Szenenbilder und Katalogeinträge lassen sich noch nicht wiederherstellen oder endgültig löschen: schon in `TASK-063` und `TASK-071`.
- Weitere große Dateien (`prompt_management/operations.py`, `ImageSettings.tsx`, `Wizard.tsx`, `postgres/store.py`) wurden nur nach Größe erfasst, nicht im Einzelnen geprüft.

### Decided

- Story „Audit“ mit einem Task je abgegrenzter Aufgabe anlegen und die Befunde übertragen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Vorgehen für die Story

### Discussed

- Der Owner möchte die Tasks einzeln durchgehen und sie danach ohne weitere Unterbrechung umsetzen lassen.
- Die Story ist nach `main` gemerged und mit dem Viewer abgeglichen; die Platzhalter haben jetzt ihre IDs.

### Decided

- Tasks einzeln durchgehen; passt alles, werden alle am Stück umgesetzt (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Abgleich mit `main` vor der Umsetzung

### Discussed

- Auf `main` kamen dazu: Zug ohne Eingabe („Weiter“, `NEW-weiter-knopf`, Backend 0.8.0, Frontend 0.7.1) und der ergänzte Absatz aus `TASK-108`. Der Stand ist ohne Konflikte in den Branch geholt.
- Messungen wiederholt:

| Prüfung | 0.7.0 | 0.8.0 / 0.7.1 |
|---|---|---|
| Importzyklen, Importe gegen die Schichtrichtung | 0 | 0 |
| Kopierte Zeilen Backend / Frontend | 2,24 % / 1,07 % | 2,19 % / 1,03 % |
| mypy | 85 Fehler | 87 Fehler |
| Dateien ohne Scope | 104 | 104 |
| `Play.tsx` | 683 Zeilen | 709 Zeilen |

- Einordnung: Das Audit bleibt gültig, keine weiteren Tasks. Die neue Funktion hält sich an die Regeln; die Zeile „Spieler: …“ gibt es dadurch nur noch einmal (`exchange_text`). Angepasst sind die Angaben in `TASK-117`, `TASK-119` und `TASK-122`.

### Decided

- Alle 12 Tasks umsetzen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Umsetzung in eigenen Sessions

### Discussed

- Jeder Task läuft in einer eigenen Session mit Sonnet und arbeitet auf `claude/dazzling-babbage-evz0k4`. Diese Planungs-Session startet sie, prüft jedes Ergebnis und startet dann den nächsten Task.
- Reihenfolge: zuerst 113. Danach zwei Stränge nebeneinander, die verschiedene Dateien ändern: Backend 114, 116, 115, 117, 112, 118, 119 und Frontend 121, 123, 122. Zuletzt 120 und die Gesamtprüfung.
- Ausgangsstand (Backend 0.8.0): Backend mit PostgreSQL 2325 bestanden, 10 übersprungen (Live-Tests); Tools 187 bestanden.

### Decided

- Jeweils eine neue Session mit Sonnet (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Gesamtprüfung, `main` ist weiter

### Discussed

- Messungen wiederholt (Stand `7860d40`), gleiche Skripte wie im Audit:

| Prüfung | vorher (0.8.0 / 0.7.1) | nachher |
|---|---|---|
| Importe gegen die Schichtrichtung, Importzyklen | 0 | 0 |
| Kopierte Zeilen Backend / Frontend | 2,19 % / 1,03 % | 0,46 % / 0,91 % |
| Freigabe der Weltänderungen | eine Datei mit 1150 Zeilen, Klasse mit 816 | 26 Dateien in `world_approval/`, die größte mit 307 Zeilen |
| Operationen, die sich Bausteine selbst bauen | 7 | 0 (zwei Vorgabewerte sind reine Grenzwerte) |
| mypy | 87 Fehler | 0 |
| Dateien der Anwendungsschicht ohne Scope | 104 | 77 (6967 Zeilen), ausdrücklich so geführt |
| `Play.tsx` | 709 Zeilen | 344 Zeilen |
| Backend-Tests mit PostgreSQL | 2325 | 2749 |
| Frontend-Tests | 365 | 425 |
| Umfang ohne Tests, Backend / Frontend | 31 881 / 8956 Zeilen | 32 758 / 9339 Zeilen |

- Der Code ist insgesamt nicht kürzer geworden: Adapter und Freigabe haben Zeilen gespart, die neue Einstellung, die Aufteilung und deren Beschreibungen brauchen mehr.
- Ganze App im Browser mit PostgreSQL, nachgebautem Modell-Server und Ersatz-Anmeldung gespielt: Anlegen, Züge, gescheiterte Zusammenfassung, geänderter Abstand, Neu-Erzählen, alle Einstellungen. Keine Fehler. Nicht geprüft: echte Anbieter, Szenenbilder, Keycloak.
- `main` hat inzwischen einen Knopf im Spielbildschirm, eine gemeinsame Box für Weitererzähltes (`TASK-124`), das Geschlecht als Auswahl (`TASK-125`) und die parallele Zusammenfassung mit einstellbarem Ablauf (`TASK-055`), Backend 0.9.1, Frontend 0.7.5. Das trifft dieselben Stellen wie `TASK-114`, `TASK-117` und `TASK-122`: 33 Dateien mit Konflikten. Migration 023 ist auf `main` vergeben, die Zusammenfassung bekommt 024.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.
