# TASK-117 — Zeitpunkt der Zusammenfassung als eigene Policy (Spec)

## Policy

- Bekommt die bisherigen Absätze und Züge und das Intervall N; antwortet „nicht fällig“ oder mit dem Fenster der Züge.
- Fällig, wenn seit dem letzten Absatz mindestens N Züge vergangen sind, den neuen Zug eingerechnet.
- Fenster: alle Züge seit dem letzten Absatz, höchstens 20; der Rest folgt beim nächsten Zug.
- Liest das Intervall bei jedem Zug neu. Ist die Einstellung nicht lesbar, gilt der Wert aus `app.toml`, und es wird protokolliert.
- `PlayStoryTurn` ruft die Policy auf und führt aus; eine gescheiterte Zusammenfassung bricht den Zug nicht ab.

## Einstellung

- Einstellungen, Reiter „Spiel“: „Zusammenfassung alle … Züge“, ganze Zahl von 1 bis 20, mit Hinweis, was der Wert für das Gedächtnis des Modells bedeutet.
- Gilt für alle Spiele ab dem nächsten Zug. Nur Admins ändern sie. Aufbau wie Welt-Tracking: eigene Tabelle, Lesen und Speichern als Operationen, Endpunkt, Anzeige von „zuletzt geändert“.
- Vorgabe bis zum ersten Speichern: `app.toml` `[story_summary] interval`. `context_segment_count` bleibt nur in `app.toml`.

## Prompt

Ein Text für den Standard und alle fünf Prompt-Sätze:

```text
Fasse die Züge im Abschnitt [turns] zu einem kurzen Absatz zusammen. Der
Absatz wird an die früheren Zusammenfassungen angehängt. Die früheren kennst du
nicht; verweise nicht auf sie.

Halte fest, was für spätere Züge zählt: wer beteiligt ist, wo die Handlung
steht, was sich dauerhaft verändert hat, was abgesprochen wurde und welche Ziele
und Fragen offen sind. Was nicht vorkommt, erwähnst du nicht. Lass Atmosphäre,
wörtliche Rede und Ausschmückung weg. Erfinde nichts hinzu und bewerte nicht.

Schreibe zusammenhängende Prosa in ganzen Sätzen und in der vorgegebenen
Sprache. Verwende keine Aufzählungen, keine Überschriften und keine
Formatierungszeichen wie * oder #. Sprich den Spieler nicht an. Halte dich kurz:
Der Absatz ist Gedächtnis, keine Nacherzählung.
```

## Tests

- Policy: erster Zug, kurze Geschichte, nach Neu-Erzählen, Lücke, geändertes Intervall, mehr als 20 offene Züge.
- Zugfolge mit gescheiterter Zusammenfassung und mit Intervallwechsel, auch gegen PostgreSQL.
- Einstellung: Speichern, Grenzen, nur Admin; Oberfläche.
- Alle Prompt-Sätze enthalten denselben Zusammenfassungstext.
