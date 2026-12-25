# TASK-064 — Szenenbild-Erzeugung als Composite umbauen (verhaltensgleich)

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in 9c43616. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - Reiner Umbau, keine Verhaltensänderung; Charakterisierungstests zuerst. (2026-12-17)
  - Kein neues Verhalten, damit spätere Tasks Leaves statt Verzweigungen ergänzen. (2026-12-17)
  - Aufbau heute: `GenerateSceneImage` ruft `ComposeImagePrompt` (mit `WriteDetailedImagePrompt` und `CompactImagePrompt`), speichert die Prompts und ruft `RenderImage`. (2026-12-25)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (7972fa3b1903)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Reiner Umbau, keine Verhaltensänderung; Charakterisierungstests zuerst.
- Kein neues Verhalten, damit spätere Tasks Leaves statt Verzweigungen ergänzen.

### Open

- Keine.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“.
- Der Aufbau aus dem Umbau besteht weiter; Prompt-Stile, Anweisungen und LoRAs kamen mit `TASK-067` und `TASK-068` dazu.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
