# STORY-025 — Audit: Befunde zu Architektur, Modularität und Duplikaten beheben

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3 und Frontend 0.7.7. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts; die kleinen Funde stehen in `NEW-audit-reste`. (2026-12-26)
- Decided:
  - Sammel-Task für die kleinen Funde anlegen (Owner, 2026-12-26)
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Merge nach `main` und Releases freigegeben (Owner, 2026-12-26)
  - Jeder Task wird in einer eigenen neuen Session mit Sonnet umgesetzt (Owner, 2026-12-26)
  - Alle 12 Tasks umsetzen; `main` bleibt bis zur Freigabe des Merges unberührt (Owner, 2026-12-26)
  - Tasks einzeln durchgehen; passt alles, werden alle am Stück umgesetzt (Owner, 2026-12-26)
  - Story „Audit“ mit einem Task je abgegrenzter Aufgabe anlegen und die Befunde übertragen (Owner, 2026-12-26)
- References: `TASK-112` bis `TASK-123`; TASK-006 (Einführung der Operationsarchitektur), TASK-039 (automatische Szenenbilder)

State confirmed after entry 2026-12-26 — Sammel-Task angelegt (8f50c01fadf0)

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

## 2026-12-26 — `main` eingearbeitet, erneut geprüft

### Discussed

- `main` (Backend 0.9.1, Frontend 0.7.5) ist im Branch. Das Verhalten kommt von beiden Seiten, der Aufbau vom Audit: Die Policy bestimmt das Fenster der Zusammenfassung, die Einstellung „Ablauf eines Zuges“ bestimmt, was parallel läuft. Die Einstellung zur Zusammenfassung hat jetzt Migration 024.
- Messungen auf `09bd320`: kopierte Zeilen Backend / Frontend 0,45 % / 0,91 %, Importzyklen 0, mypy 0 (291 Dateien), 77 Dateien ohne Scope, `Play.tsx` 362 Zeilen (auf `main` 733). Backend 2855 bestanden, 10 übersprungen (Live-Tests), Tools 187, Vitest 451; GitHub-Lauf grün.
- Umstieg nachgestellt: Auf `main` hängt ein Spiel nach einer gescheiterten Zusammenfassung wirklich fest („müssen lückenlos aneinander anschließen“). Mit dem neuen Stand läuft dasselbe Spiel weiter.

**Kleine Funde, nicht behoben, Owner entscheidet:**
- Nach dem Wechsel in „Welt“ und zurück ist ein mehrzeiliges Eingabefeld nur eine Zeile hoch, bis man tippt (`TASK-122`).
- „Ziele“ in der Navigation hat keine Funktion (`TASK-122`).
- Bei 420 px Breite ist die Einstellungsseite zu breit (`TASK-117`).
- „Auf Original zurücksetzen“ ist ausgegraut, solange der Text nie bearbeitet wurde, auch wenn das mitgelieferte Original neuer ist (`TASK-117`).
- Beschädigte Spielstände melden beim Ändern der Einstellungen, beim Speichern eines Zugs und beim Neu-Erzählen keinen passenden Fehler (`TASK-115`).
- Einige Frontend-Dateien folgen den neuen Frontend-Regeln noch nicht ganz (`TASK-121`).
- Fünf verirrte Dateien `*.d.er` unter `Backend/src/story_game/{application,domain}/__pycache__/` sind versioniert.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — In `main`

### Discussed

- Der Owner hat den Merge freigegeben und auf Neues auf `main` hingewiesen: „Figuren bekommen ihren Eigennamen“ (Backend 0.9.2, Frontend 0.7.6) kam kurz davor dazu. Eine eigene Session hat es eingearbeitet; die Namensvergabe ist ein eigener Baustein im ersten Schritt der Weltfreigabe und lässt sich wie die anderen weglassen.
- Geprüft auf `5a8cfcc`: Backend 2930 bestanden, 10 übersprungen (Live-Tests), Tools 187, Vitest 459, mypy (292 Dateien), `tsc -b` und `oxlint` ohne Meldung, GitHub-Lauf grün; Namensvergabe im Browser durchgespielt.

### Decided

- Merge `b42dd0f`, Backend 0.9.3 (`8f06c64`), Frontend 0.7.7 (`830c53d`). Beides Patch: Fehlerbehebung und eine Einstellung zu einer vorhandenen Funktion, die API ist nur ergänzt.

### Open

- Siehe Kopf.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat Story und alle zwölf Tasks als fertig bestätigt. Mit einem echten Modell, echter Anmeldung und Szenenbildern ist der Stand nicht geprüft.

**Kleine Funde ohne eigenen Task, vollständige Liste.** Einen Sammel-Task hat der Owner nicht entschieden, deshalb ist keiner angelegt.

Bedienung:
- Nach dem Wechsel in „Welt“ und zurück ist ein mehrzeiliges Eingabefeld nur eine Zeile hoch, bis man tippt (`TASK-122`).
- „Ziele“ in der Navigation hat keine Funktion (`TASK-122`).
- Bei 420 px Breite macht die Reiterleiste die Einstellungsseite 739 px breit (`TASK-117`).
- „Auf Original zurücksetzen“ ist ausgegraut, solange der Text nie bearbeitet wurde, auch wenn das mitgelieferte Original neuer ist (`TASK-117`).

Verhalten:
- `update_configuration`, `commit_turn` und `rewind` melden einen beschädigten Spielstand nicht als `persistence_consistency_failed` (`TASK-115`).
- Bleibt nach einem Zusammenfassungs-Fenster von 20 Zügen ein Rest unter N, folgt er erst, wenn wieder N Züge offen sind (`TASK-117`).
- `app.toml` erlaubt beim Abstand der Zusammenfassung mehr als 20, die Oberfläche nur 1 bis 20 (`TASK-117`).

Code und Doku:
- Abweichungen von den Frontend-Regeln 2, 5, 6 und 7; Liste in den Notizen von `TASK-121`.
- Frontend-Tests liegen neben dem Code statt unter `Backend/tests`, wie es die Testregel des Harness sagt (`TASK-121`).
- Das README nennt Node 20, Vitest 5 verlangt mindestens 22.12 (`TASK-120`).
- Fehlermeldungen schreiben mal „LM-Studio-Adapter“, mal „LM Studio-Adapter“ (`TASK-112`).
- Fünf verirrte Dateien `*.d.er` unter `Backend/src/story_game/{application,domain}/__pycache__/` sind versioniert.

### Decided

- `STORY-025` und `TASK-112` bis `TASK-123` sind abgeschlossen (Owner).

### Open

- Ob aus den kleinen Funden ein Sammel-Task wird.

## 2026-12-26 — Sammel-Task angelegt

### Decided

- Die kleinen Funde sind in `NEW-audit-reste` gesammelt (Owner). Die Story bleibt abgeschlossen.
