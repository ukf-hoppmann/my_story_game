# TASK-108 — Spezifikation: genannte Handlung ausführen

Freigegeben durch den Owner am 2026-12-25, am 2026-12-26 um die Antwort auf
Fragen ergänzt.

## Verhalten

Der Task `story_generation` bekommt in `Backend/prompts/story.base/1.toml` und
in allen fünf Sets denselben Absatz, direkt vor dem Absatz oder Satz über die
Spielerentscheidung:

> Was der Spieler als Handlung nennt, geschieht in diesem Abschnitt, und der
> Abschnitt erzählt auch, was darauf folgt. Spricht die Spielerfigur jemanden an
> oder fragt sie etwas, antwortet die angesprochene Figur noch im selben
> Abschnitt in wörtlicher Rede. Beende den Abschnitt nie mit der Frage der
> Spielerfigur. Halte den Weg bis zur Antwort kurz. Nennt der Spieler einen Weg
> oder ein Ziel, kommen die Figuren dort an, und der Abschnitt endet am neuen
> Ort. Hält sie etwas auf oder weigert sich eine andere Figur, erzähle, was
> geschieht. Wiederhole die Eingabe nicht mit ihren eigenen Worten, sondern
> erzähle, wie es geschieht und was daraus folgt.

## Grenzen

- Nur Prompt-Text. Kein Code, kein neues Feld, keine neue Direktive.
- Die Texte unter `others/` bleiben unverändert.
- Geänderte Prompts wirken erst nach dem Import in eine leere Datenbank oder
  nach dem Zurücksetzen im Admin-Bereich.

## Prüfung

- Test: Der Absatz steht wortgleich in jedem Set.
- Im Testspiel: Fragt die Spielerfigur jemanden, steht die Antwort im selben
  Abschnitt.
- Im Testspiel: Anteil der Züge, in denen die genannte Handlung am Ende
  geschehen ist (bisher in keinem von 3 Zügen ganz, in einem zum Teil).
