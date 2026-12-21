# TASK-092 — Zweck von Fakten festlegen und Extraktions-Prompt schärfen

## State

- Goal/Status: Planung begonnen; Befund zu Prompts und Messung erhoben, noch nichts umgesetzt. (2026-12-21)
- Next step: Owner entscheidet über Vorschlag (ChatGPT als Grundlage, gekürzt, mit zwei Korrekturen) und die fehlende Gemini-Zug-Extraktion; danach Varianten bauen und messen. (2026-12-21)
- Open:
  - Welche Prompt-Dateien geändert werden: nur das aktive Paket `story.base/1.toml` oder auch alle Sätze in `sets/` und `others/` (2026-12-21)
  - Ob die Initial-Extraktion denselben Fakt-Filter bekommt wie die Zug-Extraktion (2026-12-21)
  - Zug-Extraktion von Gemini fehlt noch (2026-12-21)
  - Ob das Schema ein Feld braucht, an dem die Messung Fakten erkennt, oder ob Zählen je Zug genügt (2026-12-21)
- Decided:
  - Prompts werden von Gemini und ChatGPT geschärft, Auftrag von Claude vorbereitet (Owner, 2026-12-21)
  - Definition: Ein Fakt gilt über die aktuelle Szene hinaus und kann spätere Handlung beeinflussen; Handlungen, Gesprochenes, Stimmungen und momentane Lage sind keine Fakten (Owner, 2026-12-21, aus `STORY-022`)
- References: STORY-022, STORY-020, TASK-093, TASK-095

State confirmed after entry 2026-12-21 — Gemini: Zug-Extraktion bewertet (eb0cb0b2f107)

## 2026-12-21 — Planungsbefund

### Discussed

- Fakten entstehen an zwei Stellen: `worldstate_initialization` (Eröffnung, Feld `facts`) und `worldstate_extraction` (Zug, Feld `added_facts`). Beide Prompts verlangen nur „in der Erzählung beobachtbar“, die Zug-Extraktion zusätzlich mit wörtlichem Beleg; ein Filter nach Dauerhaftigkeit fehlt.
- Das Schema beschreibt Fakten nur mit `statement` und `subject_ref`.
- Betroffene Prompt-Texte: `story.base/1.toml` und je zwei Extraktions-Tasks in fünf Sätzen unter `sets/` und fünf Varianten unter `others/` (zusammen elf Dateien mit je zwei Tasks).
- Messung: Das Vergleichs-Tool (`tools/extraction_bench`, `STORY-020`) liefert „Änderungen je Bereich“ je Zug und Variante und führt eigene Prompt-Texte unter `tools/extraction_bench/prompts`. Fakten pro Zug lassen sich damit vor und nach der Änderung zählen. Es braucht dafür Logs mit Spielzügen und ein erreichbares Modell.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-21 — Vorgehen: Prompts von Gemini und ChatGPT schärfen lassen

### Discussed

- Owner: Die Extraktionsprompts sollen nur noch Elemente erfassen, die tendenziell später relevant sein könnten, nicht mehr fast alles (gilt für Entitäten, Beziehungen, Zustände und Fakten, nicht nur Fakten).
- Gemini und ChatGPT schärfen Prompts besser. Sie bekommen einen Auftrag mit Problem, Definition, Wünschen, harten Randbedingungen und den beiden Originalen (`worldstate_initialization`, `worldstate_extraction` aus `story.base/1.toml`) und liefern je einen neuen Text samt Änderungsliste und Testfällen.
- Der Owner gibt die Ergebnisse zurück; danach werden sie mit dem Vergleichs-Tool gegen das Original gemessen.

### Decided

- Prompt-Entwurf extern durch Gemini und ChatGPT; Auftrag von Claude vorbereitet (Owner, 2026-12-21).
- Der Auftrag lässt Regeln zum Verlieren von Gegenständen weg; sie gehören zu `TASK-094`.

### Open

- Siehe Kopf.

## 2026-12-21 — Erste Ergebnisse von Gemini und ChatGPT: Bewertung

### Discussed

- Eingegangen: Gemini nur die Initial-Extraktion (der Text kam doppelt, die Zug-Extraktion fehlt), ChatGPT beide Prompts.
- Gemini: kompakt, behält die technischen Regeln unverändert, Relevanzfilter für Entitäten, Beziehungen und Fakten, Testfrage „drei Züge“, Ausschlussliste mit Gegenbeispiel. Schwächen: Ausschluss-Beispiele stammen aus den Testzügen („stochert im Feuer“, „liegt auf dem Stein“) und verzerren eine spätere Messung mit denselben Zügen; „keine Dialoge“ kollidiert mit Schulden und Versprechen, die meist im Dialog entstehen; Tippfehler „gebrautes“; „Blickrichtungen“ unklar.
- ChatGPT: deckt alle Elemente ab (Entitäten, Beziehungen, Zustände und `entity_updates`, Fakten, Entfernen), benennt den Dialog-Konflikt ausdrücklich („Dauerhafte Fakten dürfen auch aus Gespräch oder Handlung kommen“) und „Fehlende Erwähnung ist kein Beleg für Wegfall“. Schwächen: geschätzt zwei- bis dreimal so lang wie das Original (Vorgabe höchstens 30 bis 40 Prozent mehr), technische Regeln teils doppelt.
- Risiken in beiden: (1) „narrativ relevante Figur“ und „Statisten auslassen“ können in der Initial-Extraktion eine Figur ausblenden, die der Spieler später steuert; die Anwendung wählt die Spielerfigur erst nach der Extraktion. (2) Der Orts-Filter kann eine nötige Szene leer lassen; `scene` braucht immer einen Ort.

### Decided

- Noch nichts; Owner entscheidet, wie weiter (siehe Kopf).

### Open

- Zug-Extraktion von Gemini nachreichen oder weglassen.
- Vorschlag: ChatGPT als Grundlage, gekürzt und um die beiden Risiken ergänzt, gegen Original und Gemini (Initial) messen.

## 2026-12-21 — Gemini: Zug-Extraktion bewertet

### Discussed

- Gemini hat die Zug-Extraktion nachgereicht. Sie ist kompakt, behält alle technischen Regeln des Originals und ersetzt die Beispiele aus den Testzügen durch allgemeine. Relevanzfilter, Testfrage „drei Züge“, Gegenbeispiel und das Mengenziel („meist 0 neue Entitäten, höchstens 0 bis 3 Fakten je Zug“) sind drin.
- Schwächen: (1) Der Filter „mitgenommen, erworben, versprochen, wiederkehrend, plotrelevant“ gilt für alle neuen Entitäten, passt aber nur auf Gegenstände. Ein neuer Ort, an den der Zug wechselt, und eine neue benannte Figur, die im Zug handelt, müssen angelegt werden, sonst kann `scene` nicht auf den Ort zeigen. (2) „Keine Äußerungen und Dialogzeilen“ kollidiert mit Schulden und Versprechen, die im Gespräch entstehen. (3) Das Mengenziel als harte Grenze kann einen ereignisreichen Zug beschneiden. (4) Beziehungen außer `possesses` (knows, allied_with, hostile_to) sind nicht gefiltert.

### Decided

- Noch nichts.

### Open

- Vorschlag: Gemini als Grundlage der Zug-Extraktion mit vier Korrekturen; Messung gegen Original und ChatGPT.
