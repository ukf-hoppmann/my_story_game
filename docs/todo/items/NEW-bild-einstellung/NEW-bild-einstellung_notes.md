# NEW-bild-einstellung — Admin-Bildeinstellung: versionierte Auswahl, Prüfregeln und Admin-API

## State

- Goal/Status: Umgesetzt, verifiziert und bestätigt; abgeschlossen (Commit db38121, 2026-12-18).
- Next step: Keiner; der Live-Test gegen Modal läuft über `TASK-041` und braucht die Kostenfreigabe des Eigentümers.
- Open: Keine.
- Decided:
  - Versionierte Einstellung nach dem Muster `llm_task_settings`; ohne Version gilt der Fallback. (2026-12-17)
  - Auswahlregeln serverseitig: Art und Modellzuordnung, Gewichtsgrenzen, Maximum, Refine nur mit Fähigkeit `sdxl_refine`. (2026-12-17)
  - Negativ-Prompts liegen in der Einstellung (Vorschlag). (2026-12-17)
  - Negativ-Prompts werden gespeichert, auch wenn das Modell sie nicht auswertet; die Wirkung entscheidet die Planauflösung. (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-18 — Umsetzung abgeglichen und bestätigt (111cd8a8c216)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Versionierte Einstellung nach dem Muster `llm_task_settings`; ohne Version gilt der Fallback.
- Auswahlregeln serverseitig: Art und Modellzuordnung, Gewichtsgrenzen, Maximum, Refine nur mit Fähigkeit `sdxl_refine`.
- Negativ-Prompts liegen in der Einstellung (Vorschlag).

### Open

- Negativ-Prompts in der Einstellung: Vorschlag, zur Bestätigung durch den Owner (2026-12-17)

## 2026-12-17 — Rückmeldungen des Owners

### Discussed

- Negativ-Prompts nur bei Guidance über 0, siehe Notes der Story.

### Decided

- Negativ-Prompts werden gespeichert, auch wenn das Modell sie nicht auswertet; die Wirkung entscheidet die Planauflösung.

### Open

- Keine.

## 2026-12-18 — Umsetzung abgeglichen und bestätigt

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“. Die Umsetzung steht auf main (siehe Kopf) und wurde gegen die Abschlusskriterien geprüft: Klassen, Migrationen, Endpunkte, Beispielkatalog, `.gitignore`, Tests und Doku sind vorhanden; Backend 1114 Tests (106 ohne Postgres übersprungen) und Frontend 275 Tests grün.

### Decided

- Task vom Eigentümer bestätigt, abgeschlossen.
