# TASK-068 — Bild nach Plan erzeugen: Prompt-Stil, Anweisungen, LoRAs und Refine aus der Admin-Einstellung

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in e567ef6. (2026-12-25)
- Next step: Keiner; der Lauf gegen echtes Modal gehört zu `TASK-041` und braucht die Kostenfreigabe des Owners. (2026-12-25)
- Open: Keine.
- Decided:
  - Plan wird bei der Anfrage aufgelöst und am Bild gespeichert; Hintergrundlauf selbsttragend. (2026-12-17)
  - Spieler-Optionen und Modal-Modellliste entfallen (Breaking Change der API). (2026-12-17)
  - Trigger-Wörter stehen im Hauptprompt und im Refine-Prompt. (2026-12-25)
  - Refine-Prompt bei TAGS ohne zweiten LLM-Aufruf; bei SENTENCES kürzt ein zweiter Aufruf. (2026-12-17)
  - Negativ-Prompt (Haupt und Refine) nur im Plan, wenn die Standard-Guidance des jeweiligen Modells über 0 liegt. (2026-12-17)
  - Passt die gespeicherte Einstellung nicht mehr zum Katalog, wird die Anfrage abgelehnt. (2026-12-25)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `TASK-039`; `TASK-041`; `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (f0b39600b680)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Plan wird bei der Anfrage aufgelöst und am Bild gespeichert; Hintergrundlauf selbsttragend.
- Spieler-Optionen und Modal-Modellliste entfallen (Breaking Change der API).
- Trigger-Wörter nur im Hauptprompt; Refine-Prompt bei TAGS ohne zweiten LLM-Aufruf.

### Open

- Keine.

## 2026-12-17 — Rückmeldungen des Owners

### Discussed

- Negativ-Prompt je Modell mit Guidance.

### Decided

- Negativ-Prompt (Haupt und Refine) nur im Plan, wenn die Standard-Guidance des jeweiligen Modells über 0 liegt.

### Open

- Keine.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“.
- Überholt: „Trigger-Wörter nur im Hauptprompt“. Seit e88b0fc (2026-12-18) stehen sie auch im Refine-Prompt. Die Spec dieses Tasks nennt noch den alten Stand.
- Seitdem dazugekommen: Bilder zu jedem Abschnitt (318e32a) und automatisch alle x Züge (`TASK-039`); beide nutzen denselben Plan.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
