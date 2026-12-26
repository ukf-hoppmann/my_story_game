# TASK-104 — Testspiel spielen und auswerten

## State

- Goal/Status: Erstes Testspiel (8 Züge) ausgewertet: Figuren stabil, zu viele Gegenstände, Schauplatzwechsel fehlt. Aus den Vorschlägen sind vier Tasks geworden. (2026-12-25)
- Next step: Zweites Testspiel mit `main` (Backend 0.9.0, Frontend 0.7.3), leerer Datenbank und mindestens 10 Zügen. Es prüft die vier Tasks und den Steckbrief (`TASK-105`, `TASK-106`, `TASK-125`). (2026-12-26)
- Open:
  - Zweites Testspiel läuft; erster Befund: Frage an eine Figur ohne Antwort im selben Abschnitt, siehe `TASK-108` (2026-12-26)
  - Im zweiten Testspiel ansehen: Handlung ausgeführt (`TASK-108`, Kriterium 4), neuer Schauplatz genannt und Figuren ohne Ortsangabe (`TASK-109`), Einordnung neuer Gegenstände (`TASK-110`), Griffe und Haltungen als anhaltend (`TASK-111`), Füllung des Steckbriefs (`TASK-106`), Geschlecht richtig gewählt und keine Stimmungen in den Charakterzügen (`TASK-125`), doppelte Einträge (`TASK-099`, `TASK-100`) (2026-12-26)
  - Mindestens 10 Züge für Kriterium 1; dieses Spiel hatte 8 (2026-12-25)
  - Kriterium 3: `TASK-100` hat sich bewährt, Empfehlung: bleibt; `TASK-097` war hier nicht nötig (2026-12-25)
- Decided:
  - Für V1 bis V4 Tasks anlegen und planen (Owner, 2026-12-25)
- References: STORY-024, TASK-105, TASK-106, TASK-098, TASK-099, TASK-100, TASK-101, TASK-102, TASK-095, TASK-055, TASK-083, TASK-108, TASK-109, TASK-110, TASK-111, TASK-125

State confirmed after entry 2026-12-26 — Umfang des zweiten Testspiels (44daae6c2459)

## 2026-12-25 — Auswertung des ersten Testspiels

### Discussed

Grundlage: Export mit Datenbank, Logs und Prompts vom 2026-12-25, 8 Züge, leere Datenbank, Logmodus `debug` ab dem Spielstart, 3 parallele Extraktions-Aufrufe, Modell Gemma 4 E4B. Die Orts-Regeln aus Backend 0.6.10 waren nicht dabei: Die Prompts wurden vorher geladen und enthalten sie nicht. Die Backend-Version steht nicht im Export, sie ist aus den Zeiten erschlossen.

| Messgröße | Spiel vom 2026-12-24 | Dieses Spiel |
|---|---|---|
| Doppelte Figuren | 3 | 0 |
| Doppelte Gegenstände | 5 | 0 sichere, 1 Grenzfall |
| Falsche Umleitungen | nicht vorhanden | 0 von 6 |
| Dauer je Zug, Median | 76 s (7 Züge) | 65 s (8 Züge) |

Was gewirkt hat:

- 6 neue Einträge wurden auf vorhandene umgeleitet, 3 über den Namen und 3 über `same_as`. Alle 6 waren richtig. Gerade die 3 Gegenstände hätten ohne `same_as` Dubletten ergeben.
- 69 von 69 vorgeschlagenen Fakten ordnete das Modell als momentan ein, sie wurden nicht gespeichert. Es kam in 8 Zügen aber auch kein dauerhafter Fakt dazu; das ist zu beobachten.
- Keine Beschreibung wurde überschrieben. 5 gleiche Beziehungen wurden verworfen.

Was nicht gut ist:

- **Gegenstände:** 7 neue Gegenstände in 8 Zügen, davon 5 unnötig: ein Geruch, eine Geste und drei Teile eines vorhandenen Buchs. Einer ist Kulisse und ein Grenzfall. Der Prompt verbietet Gerüche und Körperliches ausdrücklich, das Modell hält sich nicht daran.
- **Schauplatz:** In Zug 8 verlassen alle Figuren den Raum. Der Aufruf für Figuren und Orte legte den neuen Ort richtig an. Der Aufruf für Beziehungen und Schauplatz läuft gleichzeitig, kennt den neuen Ort nicht und nannte weiter den alten als Schauplatz. Er entfernte bei allen drei Figuren den alten Aufenthaltsort, ohne einen neuen zu nennen; die feste Regel ließ den alten deshalb stehen. Der nächste Zug hätte wieder im alten Raum begonnen.
- **Erzählung:** Der Wechsel kam schon in der Geschichte zu spät. In zwei von drei Zügen führte die Erzählung die genannte Handlung nicht aus (Einpacken, Verlassen des Raums), im dritten nur zum Teil (Weg bis zum Ziel). Einmal wiederholte sie nur die Worte des Spielers.
- **Zustände:** 13 von 45 Zuständen galten als anhaltend, darunter Griffe und Haltungen, die Züge später noch im Prompt stehen. Zweimal steht derselbe Zustand mit einem Zusatz in Klammern doppelt da. Zustandsnamen landen auch als Aliase. (Berichtigt am 2026-12-25: Der schlechte Alias war kein Zustand, siehe `TASK-111`.)
- **Kleineres:** Ein mitgetragener Gegenstand gilt als im Raum abgelegt. In einem Zug verwechselte das Modell Handles von Beziehungen mit denen von Figuren; 3 Beziehungen gingen verloren.

Vorschläge:

| Nr. | Vorschlag | Für | Gegen |
|---|---|---|---|
| V1 | Erzähl-Prompt: Die genannte Handlung ist am Ende des Abschnitts geschehen; bei einem Weg kommen die Figuren an, außer etwas hält sie erkennbar auf; Worte des Spielers nicht wiederholen | behebt die Ursache in der Geschichte | nur ein Prompt, Wirkung erst im Spiel messbar |
| V2a | Den Schauplatz im Aufruf für Figuren und Orte erfragen, der den neuen Ort kennt. Wer seinen alten Ort verliert und keinen neuen bekommt, folgt dem Schauplatz | kostet keine Zeit, beide Angaben passen zusammen | braucht einen Satz in `story-turn` Regel 4 |
| V2b | Aufrufe nacheinander, der zweite kennt die neuen Einträge | sauberste Eingabe | geschätzt 20 bis 40 s mehr je Zug |
| V2c | Feste Regel: erster neuer Ort des Zugs wird Schauplatz | hätte in Zug 8 gepasst | rät, sobald ein Ort nur gesehen wird |
| V3 | Pflichtfeld je neuem Gegenstand: eigenständig, Teil von etwas, Wirkung oder Geruch, Geste, Kulisse. Nur Eigenständiges wird gespeichert | Einordnen kann das Modell, siehe Lebensdauer und `same_as`; Verbote befolgt es nicht | Satz in `story-turn` Regel 4, etwas längere Antwort |
| V4 | Feste Regeln: zusammengesetzte Gesten erkennen; Zustände ohne Zusatz in Klammern vergleichen; Zustandsnamen nicht als Alias | billig, ohne Modell | fängt nur, was in der Liste steht |

Empfehlung: V1, V2a und V3, dazu V4 als Sicherung. V2b nur, wenn V2a im nächsten Spiel nicht reicht. Die Orts-Regeln aus 0.6.10 helfen gegen Stellen im Raum und nur gesehene Orte, nicht gegen den fehlenden Wechsel.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-25 — Vorschläge werden Tasks

### Discussed

| Vorschlag | Task |
|---|---|
| V1 Erzählung | `TASK-108` |
| V2a Schauplatz | `TASK-109` |
| V3 Gegenstände, dazu zusammengesetzte Gesten aus V4 | `TASK-110` |
| V4 Zustände und Aliase | `TASK-111` |

- V2b und V2c sind nicht geplant. V2b bleibt die Ausweichlösung, falls V2a im zweiten Testspiel nicht reicht.
- Worauf das zweite Testspiel zusätzlich achtet: ob dauerhafte Fakten überhaupt noch entstehen, ob Griffe und Haltungen weiter als anhaltend gelten, ob mitgetragene Gegenstände als abgelegt gelten und ob Handles verwechselt werden. Dafür gibt es noch keinen Task.

### Decided

- Der Owner hat Anlegen und Planen beauftragt und danach die Umsetzung freigegeben (2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-26 — Umfang des zweiten Testspiels

### Discussed

- Der Owner hat acht Tasks vor dem Testspiel bestätigt. Was dort nur mit echtem Modell zu sehen ist, steht jetzt gesammelt im Kopf unter `Open`.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.
