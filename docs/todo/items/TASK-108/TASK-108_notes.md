# TASK-108 — Erzählung führt die genannte Handlung aus

## State

- Goal/Status: Umgesetzt und in `main` (Backend 0.7.1). Im Testspiel mit Gemini wurden Handlungen und Fragen in 10 von 10 Zügen ausgeführt und beantwortet; ein Ortswechsel kam nicht vor. (2026-12-31)
- Next step: Im nächsten Testspiel einen Ortswechsel spielen (`TASK-104`). (2026-12-31)
- Open:
  - Kriterium 4: Ankommen am genannten Ziel ist noch nicht geprüft (2026-12-31)
- Decided:
  - Absatz ergänzt: Wer angesprochen wird, antwortet noch im selben Abschnitt (Owner, 2026-12-26)
  - Plan und Regeltext freigegeben, Umsetzung in dieser Session (Owner, 2026-12-25)
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec TASK-108_spec.md; STORY-024, TASK-104 (Vorschlag V1), STORY-018

State confirmed after entry 2026-12-31 — Bewertung im Testspiel (693ab8a49712)

## 2026-12-25 — Anlage aus dem ersten Testspiel

### Discussed

- Befund (`TASK-104`): In zwei von drei Zügen geschah die genannte Handlung nicht (Einpacken, Verlassen des Raums), im dritten nur zum Teil. Einmal wiederholte der Text nur die Eingabe. Der Schauplatzwechsel kam dadurch schon in der Geschichte zu spät.
- Ursache: Der Prompt sagt nur, dass die Handlung auf die Eingabe „reagieren“ soll. Das lässt offen, ob sie auch geschieht.
- Kernfrage: Wo steht die Vorgabe?

| Weg | Für | Gegen |
|---|---|---|
| Ein Absatz in `story_generation`, in allen Prompt-Sets gleich (Empfehlung) | gilt bei jedem Genre und jeder Einstellung, leicht zu prüfen | sechs Dateien |
| Eigene Direktive im Prompt-Paket | eine Stelle je Datei, im Admin einzeln änderbar | ebenfalls je Datei nötig, dazu eine neue Kennung im Paketformat |
| Text der Tempo- oder Agency-Optionen ändern | kein neuer Text | wirkt nur bei dieser Einstellung |

- Widerspruch zu vorhandenen Texten geprüft: „Lege keine Spielerentscheidung fest“ und die Agency-Optionen bleiben gültig, denn der Absatz betrifft nur, was der Spieler selbst genannt hat. Andere Figuren behalten ihre eigene Entscheidung; das regelt `npc_agency`, und der Absatz nimmt sie ausdrücklich aus.
- Die Wirkung lässt sich ohne das Modell des Owners nicht messen.

### Decided

- Der Owner hat Anlegen und Planen beauftragt (2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Freigabe

### Discussed

- Plan für alle vier Tasks mit den genauen Regelsätzen vorgelegt. Empfehlung: hier nacheinander, weil mehrere Abschnitte dieselben Dateien ändern.

### Decided

- Der Owner gibt Plan und Regelsätze frei: „Plan hier umsetzen“ (2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung

### Discussed

- Der Absatz steht wortgleich in `1.toml` und allen fünf Sets, als eigener Absatz vor der Vorgabe zur Spielerentscheidung. Ein Test prüft das.
- Ob das Modell sich daran hält, ist hier nicht prüfbar; der Erzähl-Prompt wuchs um rund 390 Zeichen.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Befund: Frage ohne Antwort

### Discussed

Meldung des Owners aus dem zweiten Testspiel: Der Spieler lässt seine Figur eine andere etwas fragen. Der Abschnitt schildert erst Haltung und Stimmung und endet dann mit der wörtlichen Frage. Die gefragte Figur antwortet nicht.

- Die Regel „spricht der Spieler eine Figur an, antwortet sie in eigenen Worten“ steht in `1.toml` und vier der fünf Sets, in `chatgpt` nur sinngemäß. Das Modell hat sie übergangen.
- Vermutung: Der Absatz dieses Tasks begünstigt das. Er sagt, die genannte Handlung sei am Ende des Abschnitts getan. Ist die Handlung eine Frage, ist sie mit dem Fragen getan. Dazu kommt die Länge von ein bis zwei Absätzen, die der Vorlauf schon füllt.
- Belegt ist das nicht: Im ersten Testspiel, ohne den Absatz, gab es genau eine Frage an eine Figur, und sie wurde beantwortet. Dort stand sie als wörtliche Rede in der Eingabe, hier als Beschreibung der Handlung.

Vorschlag für den Absatz, wortgleich in allen sechs Dateien (neu sind der zweite bis vierte Satz, der erste ist angepasst):

> Was der Spieler als Handlung nennt, geschieht in diesem Abschnitt, und der Abschnitt erzählt auch, was darauf folgt. Fragt oder sagt die Spielerfigur jemandem etwas, antwortet diese Figur noch im selben Abschnitt in wörtlicher Rede. Beende den Abschnitt nie mit der Frage der Spielerfigur. Halte den Weg bis zur Antwort kurz. Nennt er einen Weg oder ein Ziel, kommen die Figuren dort an, und der Abschnitt endet am neuen Ort. Hält sie etwas auf oder weigert sich eine andere Figur, erzähle, was geschieht. Wiederhole die Eingabe nicht mit ihren eigenen Worten, sondern erzähle, wie es geschieht und was daraus folgt.

| Weg | Für | Gegen |
|---|---|---|
| Absatz ergänzen (Empfehlung) | behebt den Fall direkt, Ortswechsel bleiben geregelt | rund 200 Zeichen mehr Prompt |
| Absatz streichen | nimmt die vermutete Ursache weg | Handlungen bleiben wieder unausgeführt wie im ersten Testspiel |
| Zweiter Modellaufruf bei fehlender Antwort | unabhängig vom Prompt | jeder Zug wird langsamer, neue Prüfregel nötig |

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Absatz ergänzt

### Discussed

- Der Absatz steht wie vorgeschlagen in allen sechs Dateien, der Test prüft den neuen Wortlaut. Gegenüber dem Vorschlag sprachlich berichtigt: „Spricht die Spielerfigur jemanden an oder fragt sie etwas“ statt „Fragt oder sagt die Spielerfigur jemandem etwas“, und „Nennt der Spieler einen Weg“ statt „Nennt er“.
- Mit echtem Modell nicht geprüft.

### Decided

- Absatz ergänzen und nach `main`, Backend 0.7.1 (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-31 — Bewertung im Testspiel

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`.

- In allen 10 Zügen geschah, was der Spieler genannt hat, auch bei zwei Handlungen in einer Eingabe.
- Alle Fragen (in 5 Zügen) wurden im selben Abschnitt in wörtlicher Rede beantwortet. Kein Abschnitt endete mit der Frage der Spielerfigur.
- Nicht vorgekommen: ein genannter Weg oder ein Ziel an einem anderen Ort. Dieser Teil der Task ist nicht geprüft.

Empfehlung: Kriterium 4 nach einem Spiel mit Ortswechsel als erfüllt ansehen.

### Decided

- Noch nichts.

### Open

- Ankommen am genannten Ziel.
