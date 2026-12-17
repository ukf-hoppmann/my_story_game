# NEW-bild-erzeugung — Bild nach Plan erzeugen: Prompt-Stil, Anweisungen, LoRAs und Refine aus der Admin-Einstellung

## State

- Goal/Status: Spec geschrieben; wartet auf das Go des Owners.
- Next step: Umsetzen in der Reihenfolge der Story-Spec.
- Open: Keine.
- Decided:
  - Plan wird bei der Anfrage aufgelöst und am Bild gespeichert; Hintergrundlauf selbsttragend. (2026-12-17)
  - Spieler-Optionen und Modal-Modellliste entfallen (Breaking Change der API). (2026-12-17)
  - Trigger-Wörter nur im Hauptprompt; Refine-Prompt bei TAGS ohne zweiten LLM-Aufruf. (2026-12-17)
  - Negativ-Prompt (Haupt und Refine) nur im Plan, wenn die Standard-Guidance des jeweiligen Modells über 0 liegt. (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-17 — Rückmeldungen des Owners (04ad42a4b722)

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
