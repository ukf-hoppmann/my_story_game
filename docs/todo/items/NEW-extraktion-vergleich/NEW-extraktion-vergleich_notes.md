# NEW-extraktion-vergleich — Extraktionsvarianten mit einem Vergleichs-Tool messen

## State

- Goal/Status: Spec steht; Umsetzung noch nicht gestartet. (2026-12-18)
- Next step: Owner prüft die Spec und gibt die Umsetzung frei (Sonnet-Session). (2026-12-18)
- Open:
  - Prompt-Texte der Varianten V1 bis V3 werden bei der Umsetzung entworfen und dem Owner gezeigt. (2026-12-18)
- Decided:
  - Vergleich in einem eigenständigen Tool auf gespeicherten Zügen, nicht im Spiel. (2026-12-18)
  - Welt aus der Datenbank (Basisrevision), Namenserkennung als Backend-Klasse im Tool. (2026-12-18)
  - Textfreie Benchmarks und getrennte Inhaltsdatei. (2026-12-18)
  - Kein Umschalter im Spiel und keine Architekturänderung vor der Entscheidung. (2026-12-18)
- References: TASK-083, TASK-084, TASK-055, STORY-019

State confirmed after entry 2026-12-18 — Anlage (d893e310626b)

## 2026-12-18 — Anlage

### Discussed

- Owner fragt, ob beide Ansätze parallel einstellbar sind; Antwort: im Spiel erst nach Regeländerung, zum Vergleich besser ein Tool mit gleicher Eingabe.
- Owner schlägt das Nachschlagewerk vor (Register statt ganzer Welt, Treffer nachladen); daraus Variante V3.
- Owner will alles parallel zum Spiel testen, ohne Text loggen, alle wichtigen Benchmarks ziehen und dann entscheiden.
