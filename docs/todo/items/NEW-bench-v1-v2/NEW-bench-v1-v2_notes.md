# NEW-bench-v1-v2 — Vergleichs-Tool: Varianten V1 (umgedreht) und V2 (zugeschnitten)

## State

- Goal/Status: Schritt 2 umgesetzt und getestet (Tool-Tests 88 grün); wartet auf Bestätigung und eine echte Messung durch den Owner. (2026-12-18)
- Next step: Owner misst `run --variants V0,V1,V2`; danach `NEW-bench-v3`. (2026-12-18)
- Open:
  - Nicht gegen echtes LM Studio und die Spieldatenbank erprobt. (2026-12-18)
  - Ob V1/V2 mit ihrem Prompt wirklich weniger denken, zeigt erst die Messung. (2026-12-18)
- Decided:
  - Prompts liegen als Dateien im Tool (`prompts/v1.md`, `prompts/v2_zusatz.md`), nicht im Prompt-Paket. (2026-12-18)
  - V2 behält die Zeilen der vollen Projektion, statt eine zweite zu bauen. (2026-12-18)
- References: STORY-020 (Spec), TASK-083, NEW-bench-grundgeruest, docs/tools/extraction-bench.md

## 2026-12-18 — Umsetzung Schritt 2

### Decided

- **V1:** gleicher Ausschnitt und Schema wie V0; eigener Aufgabentext aus `prompts/v1.md`. Die Option `extraction.combined` und die Direktiven des Pakets werden wie im Spiel angehängt, nur `worldstate_extraction` wird ersetzt. Die Regeln sind wörtlich aus dem Spiel-Prompt übernommen; ein Test prüft die Kernsätze. Neu: Absatz „Vorgehen“ (Ereignisse, dann Handles, dann Antwort) und der Satz, unberührte Einträge nicht einzeln zu prüfen oder zu begründen.
- **V2:** `excerpt.trim_excerpt` wählt Spielerfigur, Szene, per `ResolveMentionedEntities` genannte Entitäten (nur Erzählung, Spielereingabe leer, weil die Eingabe nicht Teil der Extraktion ist), Beziehungen mit einem dieser Enden samt anderem Ende (eine Stufe) und Tatsachen zu enthaltenen Entitäten; Rest als Namensliste `[other_names]`.
- **Handles stabil, kleine Hilfsfunktion statt zweiter Projektion:** `extraction_projection` nummeriert nach Position im Kontext; eine Projektion eines gekürzten Kontexts würde die Handles verschieben und Vergleich und Rückübersetzung brechen. Das Tool filtert daher die fertigen Zeilen der vollen Projektion (Abschnitte `[entities]`, `[relations]`, `[facts]`; Folgezeilen gehören zur Zeile davor) und hängt die Namensliste an. Backend unverändert. Die volle Projektion bleibt die Grundlage für Rückübersetzung und Freigabe-Prüfung.
- **Benchmarks:** `excerpt.name_list` neu (Anzahl nur als Name); `reference_outside_excerpt` für V2 mit „voll sichtbar“ gerechnet, d. h. Referenz-Änderungen an Namenslisten-Einträgen zählen als außerhalb. Report: Zeile „Ausschnitt (Mittel)“ je Variante.

### Open

- Tatsachen ohne Subjekt gehören nicht in den Zuschnitt (Spec: „Fakten nur zu diesen“). Wenn die Messung zeigt, dass das schadet, ist das ein Punkt für die Auswertung.
- Hat ein Eintrag in der Beschreibung Zeilenumbrüche, hängt das Tool Folgezeilen an die vorherige Zeile; ein Eintrag, dessen Folgezeile selbst mit `e<Zahl> ` beginnt, würde falsch zerlegt (unwahrscheinlich, nicht abgesichert).
- Keine Architekturregel kollidiert; Spiel-Prompt und Backend unverändert.

### Tests

- `python -m pytest tools/tests -q`: 88 passed (8 neu in `test_extraction_bench_variants.py`; Backend nicht berührt, nicht neu gelaufen).
