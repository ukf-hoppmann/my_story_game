# NEW-hauptquest-erzaehlung — Spezifikation: Erzählung verfolgt die Hauptquest

Vorschlag vom 2026-12-27, noch nicht freigegeben. Verhalten und Regeltexte sind
freigegeben (`STORY-026_spec.md`). Mit diesem Task kommen die Regeltexte zu
`story-turn` Regel 1 und 2 in die Architektur.

## Auswahl der Ziele

- `SelectAlwaysIncluded` liefert alle offenen Ziele als `open_goals` (bisher
  `main_goals`). Mit `quests_enabled = false` ist die Liste leer. Heute steht
  eine gespeicherte Quest auch mit ausgeschalteten Quests im Prompt.
- Die Besitzer offener Ziele gehören mit `SelectionPriority.ALWAYS` zum Rahmen.
- `SelectReferencedFactsKnowledgeGoals` wählt keine Ziele mehr und heißt
  `SelectReferencedFactsKnowledge`, die Datei entsprechend.
- `ApplySelectionBudget` kürzt keine Ziele und lässt keines fallen;
  `max_goals` entfällt. Ist ein Besitzer nicht mehr aktiv, bleibt das Ziel, nur
  ohne dessen Namen.

## Erzähl-Prompt

- Zeile im Abschnitt `[goals]`: `Jonas finden (Hauptquest von Mira) — …`, ohne
  Besitzer `(Hauptquest der Geschichte)`. Der Status entfällt, er ist immer offen.
- Neue Prompt-Aufgabe `main_quest_narration`, die vierzehnte. Ihr Text folgt den
  Direktiven in den Systemanweisungen, nur wenn eine offene Hauptquest im Kontext
  steht. Sie gilt für Züge mit Eingabe und für „Weitererzählen“ und wird in
  vorhandenen Datenbanken beim Start nachgetragen.

  > In [goals] steht die Hauptquest dieser Geschichte. Sie gibt eine Richtung
  > vor, keinen Zwang. Halte sie erreichbar: Lass hin und wieder Spuren,
  > Personen oder Hindernisse auftauchen, die mit ihr zu tun haben, wenn es zur
  > Szene passt. Nicht jeder Abschnitt muss sie berühren; ruhige Szenen und
  > Umwege sind erlaubt.
  >
  > Die Spielerfigur verfolgt die Quest nur, wenn der Spieler es eingibt. Nenne
  > sie im Erzähltext nie als Aufgabe und zähle keinen Fortschritt auf. Lass sie
  > nicht nebenbei enden: Ist sie erreicht oder endgültig verloren, erzählt der
  > Abschnitt es ausdrücklich.
  >
  > Einer der Vorschläge zum Weiterspielen führt in Richtung der Hauptquest,
  > ohne sie so zu nennen.

## Tests

- Offene Quest immer im Prompt, auch wenn der Text niemanden nennt und das
  Budget voll ist; beendete nie; ohne Quests weder Ziel noch Anweisung.
- Besitzer: einer, mehrere, keiner, nicht mehr aktiv.
- Charakterisierung: Ein Spiel ohne Ziele bekommt denselben Prompt wie heute.
