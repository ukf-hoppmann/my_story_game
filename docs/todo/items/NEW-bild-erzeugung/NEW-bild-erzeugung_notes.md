# NEW-bild-erzeugung — Bild nach Plan erzeugen: Prompt-Stil, Anweisungen, LoRAs und Refine aus der Admin-Einstellung

## State

- Goal/Status: Umgesetzt, verifiziert und bestätigt; abgeschlossen (Commit e567ef6, 2026-12-18).
- Next step: Keiner; der Live-Test gegen Modal läuft über `TASK-041` und braucht die Kostenfreigabe des Eigentümers.
- Open: Keine.
- Decided:
  - Plan wird bei der Anfrage aufgelöst und am Bild gespeichert; Hintergrundlauf selbsttragend. (2026-12-17)
  - Spieler-Optionen und Modal-Modellliste entfallen (Breaking Change der API). (2026-12-17)
  - Trigger-Wörter nur im Hauptprompt; Refine-Prompt bei TAGS ohne zweiten LLM-Aufruf. (2026-12-17)
  - Negativ-Prompt (Haupt und Refine) nur im Plan, wenn die Standard-Guidance des jeweiligen Modells über 0 liegt. (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-18 — Umsetzung abgeglichen und bestätigt (7f5fe507f1b1)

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

## 2026-12-18 — Umsetzung abgeglichen und bestätigt

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“. Die Umsetzung steht auf main (siehe Kopf) und wurde gegen die Abschlusskriterien geprüft: Klassen, Migrationen, Endpunkte, Beispielkatalog, `.gitignore`, Tests und Doku sind vorhanden; Backend 1114 Tests (106 ohne Postgres übersprungen) und Frontend 275 Tests grün.

### Decided

- Task vom Eigentümer bestätigt, abgeschlossen.
