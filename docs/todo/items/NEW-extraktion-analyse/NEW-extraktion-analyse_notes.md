# NEW-extraktion-analyse — Extraktionsfehler im Debug-Modus gezielt auswerten

## State

- Goal/Status: Story und fünf Tasks angelegt, Spec steht; noch nichts umgesetzt (2026-12-18)
- Next step: `NEW-log-korrelation` planen und nach Freigabe umsetzen (2026-12-18)
- Open:
  - Läuft das Backend auf dem Stand mit `llm.call` (TASK-036-Commits vom 2026-12-17)? Im gelieferten Log fehlt die Zeile (2026-12-18)
- Decided:
  - Erst Logging schärfen, dann Zuverlässigkeit (Freigabe, Retry, Prompt) als Folgearbeit (2026-12-18)
  - Debug-Modus schreibt zwei Dateien: Analyse ohne Text, Inhalt über `content_id` verknüpft (2026-12-18)
  - Technischer Aufbau von Prompts, Antworten und Beziehungen gehört in die Analysedatei; Details in der Spec (2026-12-18)
  - Abgeleitete Prüfungen liefern nur Ja/Nein oder Handles, keine Namen oder Namens-Hashes (2026-12-18)
- References: Spec NEW-extraktion-analyse_spec.md; `NEW-log-korrelation`, `NEW-log-zwei-dateien`, `NEW-log-struktur`, `NEW-ablehnung-codes`, `NEW-zug-ablauf-auswertung`; verwandt `TASK-024`, `TASK-042`

State confirmed after entry 2026-12-18 — Log-Analyse und Logging-Konzept (4a5f33663b9b)

## 2026-12-18 — Log-Analyse und Logging-Konzept

### Discussed

- Log vom 2026-12-17: häufigste Fehler sind Domänen-Ablehnungen ganzer Vorschläge (4× „Nur Akteure können Gegenstände besitzen“, 2× „Aufenthaltsbeziehung muss auf einen Ort zeigen“, 1× „Bekanntschaften benötigen zwei Akteure“), einmal zehn verworfene Items wegen Refs in Namensform, je einmal abgeschnittene und leere Extraktionsantwort.
- Schwächen des Logs: `run_id` immer `null` (wird ausdrücklich mit `None` überschrieben), kein Hinweis auf das verursachende Item, keine `call_id`, Ref-Werte (Namen) im prod-Log, viel httpx-Rauschen.
- Optionen: A nur prod-Log erweitern (begrenzt, kein Text erlaubt); B Debug-Modus mit einer Datei inklusive Texten (einfach, aber nicht teilbar); C Debug-Modus mit zwei Dateien, Inhalte getrennt über IDs (Analyse teilbar, Texte bei Bedarf).
- Frage des Eigentümers, ob die Analysedatei allein reicht: ja für Muster und Häufigkeiten, wenn der technische Aufbau von Prompt, Antwort und Beziehungen sowie abgeleitete Prüfungen (Ref passt auf Name eines Handles, Duplikat, Beleg in Narration) dort stehen; die Inhaltsdatei braucht es für die inhaltliche Frage, ob das Modell die Geschichte falsch verstanden hat.

### Decided

- Option C, Begründung des Eigentümers: Log darf ausführlich sein, Prompts und Story-Texte nur in einer getrennten, über IDs verknüpften Datei.
- Technische Teile von Prompts und Beziehungen kommen in die Analysedatei.
- Aufteilung: eine Story unter `EPIC-002` mit fünf Tasks (Korrelation, zwei Dateien, Struktur, Ablehnungscodes, Ablauf und Auswertung).

### Open

- Ob das gelieferte Log vom aktuellen Stand stammt (fehlende `llm.call`-Zeilen).
