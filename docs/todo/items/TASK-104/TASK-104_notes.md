# TASK-104 — Testspiel spielen und auswerten

## State

- Goal/Status: Vier Testspiele, davon drei ausgewertet; vom zweiten (11 Züge) fehlt der Rest. Das vierte (10 Züge, Gemini) blieb ohne Dubletten, hatte aber nur einen Ort und eine Figur. (2026-12-31)
- Next step: Spiel mit mehreren Figuren und Ortswechseln spielen; den Rest des zweiten Testspiels (11 Züge) auswerten. (2026-12-31)
- Open:
  - Überholte dauerhafte Fakten bleiben stehen, 2 Fälle im vierten Testspiel: beobachten oder Prompt schärfen? (2026-12-31)
  - R1 und Modellvergleich beim Spielstart: Mit Gemini entstand der Schauplatz richtig, ein Start; mit E4B seit den neuen Prompts nicht geprüft (2026-12-31)
  - Drittes Testspiel: falscher Schauplatzwechsel in Zug 5, kein dauerhafter Fakt zu Auftrag und Lohn, falsch entfernte `knows`-Beziehungen in Zug 2 (2026-12-27)
  - Befund aus dem zweiten Testspiel: Frage an eine Figur ohne Antwort im selben Abschnitt, siehe `TASK-108` (2026-12-26)
  - Im zweiten Testspiel ansehen: Handlung ausgeführt (`TASK-108`, Kriterium 4), neuer Schauplatz genannt und Figuren ohne Ortsangabe (`TASK-109`), Einordnung neuer Gegenstände (`TASK-110`), Griffe und Haltungen als anhaltend (`TASK-111`), Füllung des Steckbriefs (`TASK-106`), Geschlecht richtig gewählt und keine Stimmungen in den Charakterzügen (`TASK-125`), doppelte Einträge (`TASK-099`, `TASK-100`) (2026-12-26)
  - Im nächsten Spiel ansehen, ob das Modell den Eigennamen einer schon bekannten Figur in `new_name` nennt, und nur echte Eigennamen (`TASK-126`) (2026-12-26)
  - Im nächsten Spiel ansehen, ob bei getrennten Extraktions-Aufrufen Beziehungen oder Fakten wegfallen, weil sie eine gerade benannte Figur mit dem neuen Namen statt mit dem Handle ansprechen (`TASK-126`) (2026-12-26)
  - Charakterzüge: Trotz geschärftem Prompt wurde ein momentaner Ausdruck zum Charakterzug, bisher ein Fall. Weiter beobachten oder das Feld nur noch dem Nutzer überlassen (`TASK-125`)? (2026-12-26)
  - Die übrigen Punkte des zweiten Testspiels sind noch nicht ausgewertet (2026-12-26)
  - Kriterium 3: `TASK-100` hat sich bewährt, Empfehlung: bleibt; `TASK-097` war hier nicht nötig (2026-12-25)
- Decided:
  - Prompts für Spielstart und Züge ändern: Schauplätze zuerst, Schiffe als Orte, wichtiges Eingebautes als Gegenstand (Owner, 2026-12-27)
  - Doppelte Figur: N1, N2 und N3 umsetzen (`TASK-126`), N4 nicht (Owner, 2026-12-26)
  - Für V1 bis V4 Tasks anlegen und planen (Owner, 2026-12-25)
- References: STORY-024, TASK-105, TASK-106, TASK-098, TASK-099, TASK-100, TASK-101, TASK-102, TASK-095, TASK-055, TASK-083, TASK-108, TASK-109, TASK-110, TASK-111, TASK-125, TASK-126, TASK-049, TASK-134

State confirmed after entry 2026-12-31 — Viertes Testspiel, erstes mit Gemini (56911ebfb156)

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

## 2026-12-26 — Doppelte Figur im zweiten Testspiel

### Discussed

Grundlage: Export mit Datenbank und Logs vom 2026-12-26, 11 Züge, Logmodus `debug`, Modell Gemma 4 E4B. Züge 1 bis 7 liefen noch mit den alten Prompts, ab Zug 8 mit denen aus Backend 0.9.0.

**Befund**

- Eine Nebenfigur steht unter ihrer Bezeichnung in der Welt. In Zug 11 nennt sie auf Nachfrage ihren Namen. Danach gibt es sie zweimal: einmal mit der Bezeichnung, einmal mit dem Namen.
- Das Modell hat in derselben Antwort beides geliefert: ein Update der vorhandenen Figur und eine neue Figur mit dem Eigennamen. Beide Steckbriefe sind in allen vier gefüllten Feldern gleich. `same_as` war leer, Aliase auch.
- Der Prompt trägt dazu bei: Er verlangt, jede benannte Figur anzulegen, die nicht im Register steht. Einen Platz für „diese Figur heißt jetzt so“ gibt es nur versteckt als Alias im Update.
- Lücke in der Freigabe, mit der echten Freigabe nachgestellt: Auch wenn das Update den Namen als Alias nennt, entsteht die zweite Figur. Namen aus Updates zählen beim Wiedererkennen nicht mit.
- Sonst stimmt das Wiedererkennen: 13 von 13 Umleitungen waren richtig. Alle hätte schon der Namensvergleich gefunden. Dass `same_as` etwas unter anderem Namen erkennt, ist in diesem Spiel also nicht belegt.

**Soll ein Zug ausgefüllte Felder ändern dürfen?** (Frage des Owners)

- Gegen die Dublette hilft das nicht: Der Steckbrief hat kein Feld für den Namen.
- In 12 Extraktionen wollte das Modell genau einmal ein ausgefülltes Feld ändern, und zwar in eine Stimmung. In Zug 11 wurde ein momentaner Ausdruck zum Charakterzug, trotz des geschärften Prompts.

| Nr. | Vorschlag | Für | Gegen |
|---|---|---|---|
| N1 | Der Steckbrief bekommt das Feld Name. Nennt ein Zug den Eigennamen einer vorhandenen Figur, wird er ihre Bezeichnung, die alte wird Alias; höchstens einmal je Figur, danach nur noch Alias | das Modell füllt den Steckbrief der richtigen Figur schon zuverlässig; alle alten Namen bleiben auffindbar | Satz in `story-turn` Regel 4; ob das Modell das Feld füllt, zeigt erst ein Lauf |
| N1a | Wie N1, aber der Name wird nur Alias | kleinere Änderung | Welt-Ansicht und Prompts nennen die Figur weiter bei der alten Bezeichnung |
| N2 | Namen und Aliase aus Updates zählen beim Wiedererkennen neuer Einträge | feste Regel ohne Modell, schließt die Lücke | allein wirkungslos, solange das Modell den Namen nicht am Update nennt |
| N3 | Der Nutzer kann Name und Aliase in der Welt-Ansicht ändern | Fehler des Modells sind von Hand korrigierbar | API und Formular ändern sich; eine schon vorhandene Dublette entfernt das nicht |
| N4 | Ein Zug darf alle Felder ändern | Falsches kann sich berichtigen | Stimmungen überschreiben Feststehendes; langsame Veränderung ist `TASK-107` |

Empfehlung: N1 und N2 zusammen, danach N3. N4 nicht.

### Decided

- N1, N2 und N3 umsetzen, als eigener Task `TASK-126` unter `STORY-024` (Owner, 2026-12-26). N4 bleibt verworfen; langsame Veränderung ist `TASK-107`.

### Open

- Siehe Kopf.

## 2026-12-27 — Drittes Testspiel: Gegenstände

### Discussed

Grundlage: Export mit Datenbank und Logs vom 2026-12-27, 7 Züge, Logmodus `debug`, Modell Gemma 4 E4B. Ausgewertet sind die Gegenstände.

- 8 Gegenstände, 7 davon am Ende ohne Verbleib, 0 gelöscht. Das Modell schlug genau eine Löschung vor, die Freigabe verwarf sie.

| Ursache | Gegenstände |
|---|---|
| Besitz entfernt, obwohl der neue Ort ein unbekannter Verweis war: Das Paar greift nur, wenn beide Enden auflösbar sind | 2 |
| Löschung als `still_in_use` verworfen, obwohl Update (nur momentan) und Beziehung (Ziel kein Ort) selbst wegfielen | 1 (auch in Zeile 1) |
| Zwei Besitzer im selben Vorschlag, beide verworfen | 2 |
| Möbelstück: beim Spielstart gibt es keine Einordnung | 1 |
| Nur in wörtlicher Rede versprochen; der Prompt nennt „versprochen“ als Grund zum Anlegen | 3 |

- Die ersten beiden Zeilen sind mit der echten Freigabe nachgestellt.
- Beim Spielstart nannte das Modell den Schauplatz nur in `scene_refs`, nicht als Ort. Bis Zug 2 gab es deshalb keinen Ort, an dem etwas liegen konnte.
- Folge für die Erzählung: Der verlorene Besitz fehlt im Prompt des nächsten Zugs.
- Nebenbefunde: In Zug 5 sprang der Schauplatz ohne Anlass zurück. Alle Fakten zu Auftrag, Lohn und Termin ordnete das Modell als momentan ein. In Zug 2 entfernte es zwei `knows`-Beziehungen, die laut eigener Begründung bleiben sollten.

### Decided

- Lösung in `STORY-024`, Spec STORY-024_spec_gegenstaende.md (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Spielstart ohne Schauplatz

### Discussed

Grundlage: Export vom 2026-12-27 mit Logs von drei Spielstarts, Gemma 4 E4B. Nur der Spielstart ist ausgewertet, die Züge im Log nicht.

- Keiner der drei Starts hat einen Schauplatz. Zweimal war ein Schiff, in dem die Handlung spielt, als Gegenstand eingeordnet; Aufenthalt und Schauplatz wurden deshalb verworfen. Einmal nannte das Modell den Raum nur in `scene_refs` und legte ihn nicht an.
- Anteil des Prompts: Fahrzeuge kamen nicht vor, Gegenstände brauchten keinen Platz, und Eingebautes war durch „besitzen oder weitergeben“ ausgeschlossen. Der Schauplatz wird erst am Ende der Antwort genannt, wenn die Einträge schon geschrieben sind.
- Anteil des Modells: Dass jeder Schauplatz angelegt werden muss, stand schon im Prompt.

| Nr. | Vorschlag | Für | Gegen |
|---|---|---|---|
| P | Prompts: Schauplätze zuerst, Schiffe als Orte, jeder Gegenstand mit Besitzer oder Platz, neues Beispiel | hilft jedem Modell | Wirkung nur mit echtem Modell messbar |
| R1 | Feste Regel beim Start: Ein Gegenstand, in dem eine Figur ist und der als Schauplatz genannt wird, wird zum Ort | mit den geloggten Antworten nachgestellt: beide Schiff-Starts stimmen | hilft nicht, wenn der Ort gar nicht angelegt ist; ändert `llm-integration` §6a und `story-turn` Regel 4 |
| R2 | Feste Regel beim Start: Was weder Besitzer noch Platz hat, kommt an den Hauptschauplatz | ordnet den Rest zu | rät; braucht dieselbe Regeländerung |
| M | Größeres offenes Modell, verglichen mit einem Skript, das geloggte Eröffnungen nachspielt | beseitigt vermutlich mehr als eine Regel | nicht gemessen; braucht mehr Speicher |

- In den Zügen musste auch die Stufe „ding“ in `item_type` wichtiges Eingebautes einschließen, sonst hätte die Freigabe es als „teil“ oder „kulisse“ verworfen.
- Empfehlung: zuerst P, dann ein neuer Start; R1 und R2 nur, wenn P und ein größeres Modell nicht reichen.

### Decided

- P umsetzen, für Spielstart und Züge (Owner, 2026-12-27).

### Open

- R1, R2 und M sind nicht entschieden, siehe Kopf.

## 2026-12-27 — Übernahme der Prompts in main

### Discussed

- Vor der Übernahme kamen die Regeln aus `STORY-024` (Verbleib von Gegenständen) in `main`. Beide ändern dieselben Prompts. Zusammengeführt ist es so: Die Texte aus `STORY-024` bleiben, dazu kommen Schauplätze zuerst, Schiffe als Orte und wichtiges Eingebautes als Gegenstand.
- `item_type` gibt es seit `STORY-024` auch beim Spielstart. Die Stufe „ding“ schließt dort jetzt ebenfalls wichtiges Eingebautes ein, sonst fiele die defekte Maschine beim Start weg.
- R2 ist durch `STORY-024` weitgehend erledigt: Neue Gegenstände ohne Verbleib liegen am Hauptschauplatz, und ein nur in `scene_refs` genannter Raum wird als Ort angelegt.
- Die drei geloggten Starts, erneut durch die Freigabe gespielt (Einordnung der Gegenstände dabei ergänzt, weil die alten Antworten sie nicht enthalten): Zwei haben jetzt einen Schauplatz. Der dritte hat keinen, weil das Schiff als Gegenstand eingeordnet war. Diesen Fall deckt nur der neue Prompt oder R1 ab.

### Decided

- Prompts in `main` übernehmen (Owner, 2026-12-27).

### Open

- R1 und M sind nicht entschieden, siehe Kopf.

## 2026-12-31 — Viertes Testspiel, erstes mit Gemini

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`. Ob die Datenbank vorher leer war, zeigt der Export nicht. Modell und Hardware sind anders als in den früheren Spielen, die Zahlen sind deshalb nur grob vergleichbar.

| Messgröße | 2026-12-24 | 2026-12-25 | Dieses Spiel |
|---|---|---|---|
| Doppelte Figuren und Orte | 3 Figuren | 0 | 0 |
| Doppelte Gegenstände | 5 | 0, 1 Grenzfall | 0 |
| Überschriebene Beschreibungen | nicht verglichen | 0 | 0 |
| Falsche Umleitungen | nicht vorhanden | 0 von 6 | keine Umleitung vorgekommen |
| Dauer je Zug, Median | 76 s | 65 s | 4,4 s (2,6 bis 11,3 s) |

Zu den offenen Punkten:

- Der Schauplatz entstand beim Start als Ort, alle Gegenstände haben einen Verbleib.
- Kulisse und Lichtwirkung wurden beim Start richtig aussortiert.
- Dauerhafte Fakten entstehen jetzt: 3 in 10 Zügen.
- Nicht geprüft, weil es nicht vorkam: Ortswechsel, neue Figuren, Eigennamen, Charakterzüge, doppelte Einträge bei vielen Figuren. Das Spiel hatte einen Ort und eine Figur.

Was nicht gut ist:

- Zwei dauerhafte Fakten sind überholt und stehen weiter da. Einer nennt einen Weg zur Lösung, der in der Geschichte schon versucht wurde und nicht reichte. Einer nennt den alten Platz von Gegenständen, die die Figur inzwischen hat. Der Prompt der Extraktion verlangt, Hinfälliges zu entfernen; das Modell tat es nicht.
- Zwei gleiche Gegenstände wurden ein Eintrag. Dass die Figur einen trägt und einen einsteckt, geht dadurch verloren.
- Wissen der Figur ging meist verloren, siehe `TASK-049`.

### Decided

- Noch nichts.

### Open

- Ein Spiel mit mehreren Figuren und Ortswechseln fehlt weiter.
- Überholte dauerhafte Fakten: beobachten oder den Prompt schärfen.
