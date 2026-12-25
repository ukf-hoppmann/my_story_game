# TASK-066 — Admin-Bildeinstellung: versionierte Auswahl, Prüfregeln und Admin-API

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in db38121, Admin-API unter `/api/v1/admin/image`. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - Versionierte Einstellung nach dem Muster `llm_task_settings`; ohne Version gilt der Fallback aus `app.toml`. (2026-12-17)
  - Auswahlregeln serverseitig: Modellzuordnung, Gewichtsgrenzen, Maximum (Standard 6, 1 bis 10), Refine nur mit Fähigkeit `sdxl_refine`. (2026-12-17)
  - Jedes Modell kann LoRAs bekommen, die der Katalog ihm zuordnet; die Art muss nur passen, wenn das Modell eine `lora_kind` nennt. (2026-12-25)
  - Je LoRA sind einzelne Trigger-Wörter wählbar; ohne Auswahl gelten alle. (2026-12-25)
  - Negativ-Prompts liegen in der Einstellung und werden gespeichert, auch wenn das Modell sie nicht auswertet; die Wirkung entscheidet die Planauflösung. (2026-12-17)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (92e0b8a65849)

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

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“ und führte die Negativ-Prompts als Vorschlag; der Owner hat sie am 2026-12-17 entschieden.
- Seitdem geändert: LoRA-Regel gelockert (e88b0fc), Trigger-Wörter je LoRA wählbar (d3f237a). Die Spec dieses Tasks nennt noch die alte LoRA-Regel.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
