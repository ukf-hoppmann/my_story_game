# NEW-bild-einstellung — Admin-Bildeinstellung: versionierte Auswahl, Prüfregeln und Admin-API

## State

- Goal/Status: Spec geschrieben; wartet auf das Go des Owners.
- Next step: Umsetzen in der Reihenfolge der Story-Spec.
- Open:
  - Negativ-Prompts in der Einstellung: Vorschlag, zur Bestätigung durch den Owner (2026-12-17)
- Decided:
  - Versionierte Einstellung nach dem Muster `llm_task_settings`; ohne Version gilt der Fallback. (2026-12-17)
  - Auswahlregeln serverseitig: Art und Modellzuordnung, Gewichtsgrenzen, Maximum, Refine nur mit Fähigkeit `sdxl_refine`. (2026-12-17)
  - Negativ-Prompts liegen in der Einstellung (Vorschlag). (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-17 — Zuschnitt (6bb614aadb1b)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Versionierte Einstellung nach dem Muster `llm_task_settings`; ohne Version gilt der Fallback.
- Auswahlregeln serverseitig: Art und Modellzuordnung, Gewichtsgrenzen, Maximum, Refine nur mit Fähigkeit `sdxl_refine`.
- Negativ-Prompts liegen in der Einstellung (Vorschlag).

### Open

- Negativ-Prompts in der Einstellung: Vorschlag, zur Bestätigung durch den Owner (2026-12-17)
