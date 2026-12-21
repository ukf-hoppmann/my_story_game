# Messskript für parallele LLM-Aufrufe

`tools/llm_parallel_bench.py` misst, wie schnell LM Studio 1 bis 4 gleichzeitige
Aufrufe bearbeitet. Es braucht nur Python (ab 3.10), nutzt erfundene Prompts und
keine Spieldaten.

## Vorbereitung in LM Studio

- Server starten; Modell `gemma-4-e4b-uncensored-hauhaucs-aggressive`.
- Beim Laden „Max Concurrent Predictions“ auf mindestens 4 setzen (falls die
  Version die Einstellung anbietet).
- Kontextlänge auf mindestens 16384 setzen, damit vier Aufrufe zusammen
  hineinpassen.
- Währenddessen nicht spielen.

## Aufruf

Vom Repository-Root:

```bash
python3 tools/llm_parallel_bench.py
```

Läuft LM Studio woanders: `--url http://<rechner>:1234/v1`. Weitere Optionen
zeigt `--help`.

## Versuchsreihe

Je Stufe 1, 2, 3 und 4 Aufrufe, drei Wiederholungen, ausgewertet als Median.
Vorher läuft ein Aufwärmlauf, der nicht zählt.

| Reihe | Arbeit | Frage |
|---|---|---|
| `load` | jeder Aufruf erzeugt 600 Token | Wie viel mehr Durchsatz bringt Parallelität? |
| `split` | 600 Token insgesamt, aufgeteilt | Wird ein geteilter Aufruf früher fertig? |

Die Eingabe hat je Aufruf grob 1800 Token, ähnlich der Zug-Extraktion.

## Ergebnis lesen

- **Gesamt s:** Zeit, bis alle Aufrufe fertig sind.
- **Speedup:** bei `load` gegenüber denselben Aufrufen nacheinander, bei `split`
  gegenüber dem einen ungeteilten Aufruf. 1,0 bedeutet kein Gewinn.
- **Spätester Start s:** Wartezeit bis zum ersten Token des zuletzt begonnenen
  Aufrufs. Liegt sie nahe an der Dauer der anderen Aufrufe, arbeitet der Server
  sie nacheinander ab.
- **Ausgabe-Token:** Antwortet das Modell kürzer als verlangt, sind die Stufen
  nicht vergleichbar; dann zählt Token/s.

Die Einzelwerte stehen in `llm_parallel_bench.csv`.

Die Reihe `split` teilt nur die Ausgabe. Eine echte Aufteilung der Extraktion
schickt außerdem je Aufruf eigenes Nachdenken und eigenen Weltausschnitt mit
und kann deshalb schlechter abschneiden.
