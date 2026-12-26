# TASK-127 — Kleine Funde aus dem Audit beheben

## State

- Goal/Status: Abgeschlossen, auf `main` (Backend 0.9.5, Frontend 0.7.11). (2026-12-26)
- Next step: Keiner; weiter mit `NEW-frontend-tests-umzug`, sobald freigegeben. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abgeschlossen (Owner, 2026-12-26)
  - Zehn Punkte auf `main` bringen (Owner, 2026-12-26)
  - Umsetzung freigegeben, in neuen Sessions mit Sonnet; Story für Ziele anlegen (Owner, 2026-12-26)
  - Punkt 13: Die fünf `*.d.er`-Dateien löschen (Owner, 2026-12-26)
  - Punkt 12: überall „LM-Studio-Adapter“ (Owner, 2026-12-26)
  - Punkt 11: überall Node 24 (Owner, 2026-12-26)
  - Punkt 10: Frontend-Tests ziehen im eigenen Task `NEW-frontend-tests-umzug` um, `tools/tests` bleibt (Owner, 2026-12-26)
  - Punkt 9: Beispiel „z. B. melancholisch“ (Owner, 2026-12-26)
  - Punkt 8: Verhalten aus allen fünf Komponenten herauslösen (Owner, 2026-12-26)
  - Punkt 7b: Noch nicht zusammengefasste Züge gehen im Wortlaut mit (Owner, 2026-12-26)
  - Punkt 7: Abstand über 20 beim Start ablehnen, Vorgabe 5 statt 1 (Owner, 2026-12-26)
  - Punkt 6: Rest nach langem Rückstand bleibt, wie er ist (Owner, 2026-12-26)
  - Punkt 5: Meldung bei beschädigtem Spielstand mit beheben (Owner, 2026-12-26)
  - Punkt 4: Nie bearbeitete Texte und Modellwahlen beim Start erneuern (Owner, 2026-12-26)
  - Punkt 3: Reiter der Einstellungen in einer Zeile zum Wischen (Owner, 2026-12-26)
  - Punkt 2: „Ziele“ bleibt stehen, Ziele kommen nach der stabilen Welt (Owner, 2026-12-26)
  - Punkt 1: Eingabefeld beheben (Owner, 2026-12-26)
  - Alle 13 Punkte einzeln der Reihe nach besprechen (Owner, 2026-12-26)
  - `TASK-054` (Ablage der Tests) geht in Frage 3 auf (Owner, 2026-12-26)
  - Sammel-Task für die kleinen Funde anlegen (Owner, 2026-12-26)
- References: Spec TASK-127_spec.md; STORY-025, TASK-112, TASK-115, TASK-117, TASK-120, TASK-121, TASK-122, TASK-054

State confirmed after entry 2026-12-26 — Abschluss (c54b66882459)

## 2026-12-26 — Anlage

### Discussed

- Bei der Umsetzung von `STORY-025` sind Kleinigkeiten aufgefallen, die zu keinem der zwölf Tasks gehörten. Der Owner möchte sie in einem Task sammeln.
- Platz: `STORY-025` ist abgeschlossen und bleibt es. Der Task hängt an `EPIC-002`, weil dort auch die übrigen Arbeiten an Spielbildschirm und Zugablauf liegen; er ist dafür nicht nötig.
- Beim Prüfen am Code: Die Kopien von `formatDateTime` aus der Liste von `TASK-121` sind schon weg und stehen deshalb nicht mehr in der Spec.

**Offene Fragen mit Empfehlung:**

1. „Ziele“ in der Navigation: entfernen, bis es eine Ansicht dafür gibt. Alternative: eine Ansicht bauen, das wäre ein eigener Task.
2. Rest nach einem 20er-Fenster: so lassen. Er tritt nur bei großem Rückstand auf, und es geht nichts verloren, der Rest kommt nur später.
3. Frontend-Tests: neben dem Code lassen. So ist es bei Vitest üblich, und alle liegen heute dort. Es braucht nur die Entscheidung des Owners, weil die Testregel des Harness davon abweicht.
4. `*.d.er`-Dateien: löschen. Sie liegen in `__pycache__`, das sonst nicht versioniert wird, und kein Code nutzt sie.

### Decided

- Sammel-Task anlegen (Owner).

### Open

- Die vier Fragen oben.

## 2026-12-26 — Ablage der Tests aus TASK-054

### Discussed

- `TASK-054` stellte dieselbe Frage wie Frage 3 und nahm zusätzlich `tools/tests` mit. Die Harness-Config kennt nur einen Testordner, `Backend/tests`.
- Möglichkeiten aus `TASK-054`: Frontend als Teilprojekt mit eigenem Testordner, bewusste Ausnahme für Tests neben dem Code, Umzug nach `Frontend-Web/tests`. Bei einem Umzug braucht es einen eigenen Eintrag für die Umsetzung.
- Empfehlung bleibt: neben dem Code lassen, `tools/tests` ebenso, und beides als bewusste Ausnahme festhalten.

### Decided

- `TASK-054` hier zusammenführen (Owner).

### Open

- Frage 3 mit `tools/tests`, siehe Kopf.

## 2026-12-26 — Besprechung der 13 Punkte

### Discussed

Der Owner möchte die Punkte der Spec einzeln und der Reihe nach besprechen. Ablauf: erst Bedienung (1 bis 4), dann Verhalten (5 bis 7), dann Code und Doku (8 bis 13).

**Punkt 1, Eingabefeld nach dem Wechsel zu „Welt“ und zurück:** Der Text bleibt, das Feld zeigt aber nur eine Zeile. Empfehlung: beheben, kleine Änderung ohne Nachteil.

**Punkt 2, „Ziele“:** Beim Prüfen am Code gefunden: Weder ein Zug noch der Spielstart legt Ziele an. Auch das Feld „Ziele“ neben der Geschichte bleibt deshalb immer leer („Noch keine Ziele bekannt.“). Die Datenbank und der Kontext für das Modell könnten Ziele aufnehmen.

Der Owner lässt „Ziele“ stehen: Ziele gehören zu den nächsten Aufgaben, sobald die Welt stabil ist. Der Platzhalter wird dann gefüllt; Ausblenden würde sich nicht lohnen. Verworfen: ausblenden.

**Punkt 3, Reiterleiste der Einstellungen auf schmalen Bildschirmen:** Am laufenden Frontend nachgestellt. Ursache: Die Einstellungsseite darf nicht schmaler werden als ihr Inhalt, deshalb greift das vorhandene seitliche Wischen der Reiterleiste nicht. Zwei Möglichkeiten im Vergleich (Browser, 420 px):

| | Vorteil | Nachteil |
|---|---|---|
| A: eine Zeile zum Wischen | braucht wenig Platz, in der Reiterleiste schon so vorgesehen | hintere Reiter sind erst nach dem Wischen zu sehen |
| B: Reiter umbrechen | alle Reiter sofort sichtbar | drei Zeilen hoch, wirkt unruhig |

Empfehlung: A. Dabei gemessen: Mit A passt die Seite bei 420 px bis auf 2 px bei „Bildstil“; bei 360 px sind „Modelle“, „Aufgaben“, „Optionen“, „Bildstil“ und „Direktiven“ noch 16 bis 62 px zu breit. Das gehört mit behoben.

Der Owner wählt A. Verworfen: B, weil die Reiter auf dem Handy drei Zeilen bräuchten.

**Punkt 4, „Auf Original zurücksetzen“ ausgegraut:** Beim Prüfen am Code zeigt sich, dass der Knopf nur das Symptom ist. Beim Start werden nur fehlende Texte übernommen, vorhandene nie erneuert, auch wenn sie niemand bearbeitet hat. Eine verbesserte Anweisung aus einem Update wirkt in einer bestehenden Datenbank also nicht, zum Beispiel die Zusammenfassung als Prosa (`TASK-117`). Einzeln zurücksetzen geht nicht, weil der Knopf nur nach einer eigenen Bearbeitung aktiv ist; „Alle … zurücksetzen“ geht, verwirft aber auch eigene Änderungen. Die Oberfläche zeigt nicht an, dass ein Text veraltet ist. Bei der Modellwahl ist der Knopf genauso gebaut (`ModelSettings.tsx`).

| | Vorteil | Nachteil |
|---|---|---|
| A: nur der Knopf | kleinste Änderung; aktiv, sobald der Text vom Original abweicht | man muss selbst merken, dass es ein neues Original gibt, und jeden Text einzeln zurücksetzen |
| B: nie bearbeitete Texte beim Start erneuern | Verbesserungen kommen von selbst an; der Knopf stimmt dann ohne weitere Änderung | Texte können sich durch ein Update ändern, ohne dass man etwas tut |

Bei B bleiben bearbeitete Texte unberührt, und der alte Text steht weiter im Verlauf. Empfehlung: B.

Der Owner wählt B, auch für die Modellwahl. Verworfen: A, weil man veraltete Texte weiter selbst finden müsste.

**Punkt 5, beschädigter Spielstand:** Beim Prüfen am Code ist der Fund kleiner als aufgeschrieben. Die Figur ist seit `TASK-115` in Ordnung, das Neu-Erzählen meldet ihn auch richtig. Übrig sind das Ändern der Story-Einstellungen und das Speichern eines Zugs. Dort sieht ein beschädigter Stand wie eine ungültige Eingabe aus (422) oder wird nicht abgefangen. In der Oberfläche kommt man kaum dorthin: Ein beschädigtes Spiel lässt sich gar nicht erst öffnen, und das Laden meldet den Schaden richtig. Empfehlung: mit beheben, es sind zwei kleine Stellen, und `_read_stored_state` gibt es schon. Alternative: weglassen, weil es im Alltag nicht vorkommt. Der Owner möchte es mit beheben.

**Punkt 6, Rest nach einem Fenster von 20 Zügen:** Ein Rückstand über 20 entsteht nur, wenn Zusammenfassungen lange scheitern. Die Fensterregel durchgerechnet (Abstand N, Rückstand 25 Züge):

| N | erstes Fenster | der Rest |
|---|---|---|
| 1 | bei Zug 25: 1 bis 20 | bei Zug 26 |
| 4 | bei Zug 25: 1 bis 20 | bei Zug 26 |
| 10 | bei Zug 25: 1 bis 20 | bei Zug 30 |
| 20 | bei Zug 25: 1 bis 20 | bei Zug 40 |

Der Rest wartet also höchstens so lange wie jede andere Zusammenfassung mit diesem Abstand, und kein Zug geht verloren. Empfehlung: so lassen; ungenau ist nur der Satz „der Rest folgt beim nächsten Zug“ in der Spec von `TASK-117`. Alternative: den Rest sofort beim nächsten Zug zusammenfassen, das braucht eine Sonderregel. Der Owner lässt es so.

**Punkt 7, Abstand über 20 in `app.toml`:** Oberfläche und API erlauben 1 bis 20, die Konfigurationsdatei jede Zahl ab 1; die Doku nennt schon 1 bis 20. Durchgerechnet mit 30: Jedes Fenster fasst höchstens 20 Züge, deshalb hinkt die Zusammenfassung danach dauerhaft 10 Züge hinterher. Eine Meldung gibt es nicht. Die mitgelieferte Datei steht auf 1, es betrifft also nur eine eigene Änderung. Empfehlung: beim Start mit einer klaren Meldung ablehnen, wie bei anderen ungültigen Werten der Datei. Alternative: so lassen, die Doku nennt die Grenze.

Der Owner möchte die Meldung beim Start und dazu die Vorgabe auf 5 setzen. Verstanden als: Der mitgelieferte Wert in `app.toml` steigt von 1 auf 5; ein ungültiger Wert wird weiter abgelehnt und nicht durch 5 ersetzt.

**Punkt 7b, Folge der Vorgabe 5:** Das Modell bekommt beim Erzählen die letzten zwei Züge im Wortlaut und die letzten zwei Absätze. Durchgerechnet ohne gescheiterte Zusammenfassungen:

| Abstand | Rückblick insgesamt | zeitweise fehlen |
|---|---|---|
| 1 (heute) | 2 Züge | nichts |
| 3 | 6 bis 8 Züge | nichts |
| 5 | 10 bis 14 Züge | bis zu 2 jüngere Züge |
| 10 | 20 bis 29 Züge | bis zu 7 jüngere Züge |

Die 5 erinnert also viel weiter zurück als heute, lässt aber kurz vor der nächsten Zusammenfassung bis zu zwei Züge aus, zum Beispiel bei Zug 20 die Züge 16 und 17.

| | Vorteil | Nachteil |
|---|---|---|
| A: alle noch nicht zusammengefassten Züge im Wortlaut mitgeben, mindestens die letzten zwei | keine Lücke, bei jedem Abstand; bei 5 höchstens vier statt zwei Züge | bei großem Abstand wird die Anfrage an das Modell länger |
| B: Lücke lassen | nichts weiter zu ändern | das Modell vergisst zeitweise, was gerade erst geschah |
| C: Abstand 3 statt 5 | keine Lücke ohne weitere Änderung | kürzerer Rückblick, mehr Aufrufe |

Empfehlung: A, begrenzt auf 20 Züge, falls Zusammenfassungen länger scheitern. Keine Architekturregel legt die Zahl der Züge im Wortlaut fest. Der Owner wählt A. Verworfen: B und C.

**Punkt 8, Verhalten in Anzeige-Komponenten:** Die Frontend-Regeln trennen Anzeige und Verhalten. Fünf ältere Stellen halten sich noch nicht daran (am Code geprüft): Nachfragen, ob das Szenenbild fertig ist; Tasten in der Bild-Großansicht; Schließen des Menüs per Klick daneben oder Escape; Vorbelegung im Startdialog; mitwachsendes Textfeld in den Einstellungen. Das mitwachsende Textfeld gibt es doppelt, die zweite Fassung ist das Eingabefeld aus Punkt 1.

| | Vorteil | Nachteil |
|---|---|---|
| A: alle fünf herauslösen | die Regel gilt überall; Bausteine einzeln testbar und wiederverwendbar; mitwachsendes Textfeld nur noch einmal | Umbau ohne sichtbaren Nutzen, kleines Risiko |
| B: nur das Textfeld, weil Punkt 1 es ohnehin anfasst | kleinster Umbau | vier Ausnahmen bleiben |

Empfehlung: A. Es sind jeweils etwa 5 bis 20 Zeilen. Der Owner wählt A. Verworfen: B, weil vier Ausnahmen von der Regel blieben.

**Punkt 9, fester Text im Formular „Neue Option“:** Im leeren Feld „Options-ID“ steht als Beispiel „melancholic“, fest im Code und auf Englisch. Weitere feste Texte hat eine Suche nach Platzhaltern, Titeln und Beschriftungen nicht gefunden. Aus der ID entsteht der Name, den Spieler im Startdialog sehen; ein deutsches Beispiel ist deshalb hilfreicher. Empfehlung: „z. B. melancholisch“ in die Übersetzungsdatei. Alternative: so lassen, es ist nur ein Beispiel. Der Owner möchte es eindeutschen.

**Punkt 10, Ort der Tests (auch `TASK-054`):** Die Testregel des Harness sieht einen Ordner für alle Tests vor (`Backend/tests`); Abweichungen entscheidet der Owner. Davon weichen 56 Testdateien im Frontend ab, die neben ihrem Code liegen, und 15 in `tools/tests`.

| | Vorteil | Nachteil |
|---|---|---|
| A: so lassen und als Ausnahme festhalten | bei Vitest üblich; zu jedem Baustein sieht man sofort, ob er Tests hat; kein Umbau | drei Orte statt einem |
| B: Frontend-Tests nach `Frontend-Web/tests`, Tools bleiben | ein klarer Ordner je Teil | 56 Dateien und ihre Verweise ändern, ohne neuen Nutzen; eigener Eintrag nötig |

Alles nach `Backend/tests` kommt nicht infrage: Das Frontend ist ein eigenes Projekt mit anderer Sprache und anderem Testwerkzeug.

Empfehlung: A, mit einem Satz in Abschnitt 6 der Architekturregeln: „Backend tests live in `Backend/tests`, frontend tests next to the file they test, and tests of the tools in `tools/tests`.“ Er ist eine Regeländerung und braucht die Freigabe des Owners.

Der Owner wählt B: Die Frontend-Tests ziehen um, die Tests der Werkzeuge bleiben. Verworfen: A.

**Umfang des Umzugs** (am Code geprüft): 56 Testdateien und `setupTests.ts` nach `Frontend-Web/tests/`, nach dem Schema der Testregel (`implementation/unit` spiegelt `src`, `implementation/integration` für ganze Ansichten, `README.md` mit den Befehlen). Dazu 166 relative Verweise in den Tests, der Pfad in `vite.config.ts`, `include` in `tsconfig.app.json`, das Suchmuster in `importDirection.test.ts` und der Verweis darauf in `architecture/frontend.md`. Der GitHub-Lauf ruft nur `npm test` auf und bleibt gleich.

Vorschlag: eigener Task neben `TASK-053` (gleicher Umzug im Backend), umgesetzt nach `TASK-127`. Sonst vermischen sich verschobene und geänderte Tests, und die Prüfung der übrigen Punkte wird unübersichtlich. Alternative: gleich hier mit umziehen, ein Eintrag weniger.

Der Satz für Abschnitt 6 der Architekturregeln heißt dann: „Backend tests live in `Backend/tests`, frontend tests in `Frontend-Web/tests`, and tests of the tools in `tools/tests`.“ Der Owner wählt den eigenen Task und gibt den Satz frei: `NEW-frontend-tests-umzug`.

**Punkt 11, Node-Version im README:** Das README nennt Node 20. Das Testwerkzeug Vitest 5 verlangt laut Paketdatei 22.12 oder neuer (23 und 25 ausgenommen), Vite, oxlint und das React-Plugin 20.19 oder neuer; der GitHub-Lauf nutzt 22. Mit 20.20 liefen die Tests hier trotzdem. Node braucht nur, wer die Frontend-Tests ohne Docker startet.

Beim Prüfen zeigt sich, dass die Angaben insgesamt auseinandergehen:

| Stelle | Node |
|---|---|
| README, Voraussetzungen | 20 |
| `compose.yaml`, Ersatzwert ohne `docker.env` (auch in `docs/techdocs/configuration.md`) | 20 |
| Prüfung auf GitHub | 22 |
| `configs/docker/docker.env`, also die laufende App | 24 |

Mit Node 24.24 hier ausgeführt: 459 Frontend-Tests bestanden, Typprüfung und Lint ohne Meldung. Empfehlung: überall 24, damit alles mit derselben Version geprüft wird, die auch läuft. Alternative: nur das README auf „ab 22.12“ setzen. Der Owner wählt überall 24.

**Punkt 12, Schreibweise in einer Fehlermeldung:** Wird ein Modell-Baustein versehentlich mit einem anderen Anbieter aufgerufen, heißt es bei Geschichte, Extraktion und Zusammenfassung „Der LM-Studio-Adapter …“, bei den Szenenbild-Texten „Der LM Studio-Adapter …“. Die zweite Fassung ist eine eigene kleine Funktion nur für diese Schreibweise; `TASK-112` hatte sie behalten, um das Verhalten nicht zu ändern. Die Meldung erscheint nur bei einem Programmierfehler. Empfehlung: überall „LM-Studio-Adapter“, die Sonderfunktion entfällt. Alternative: so lassen. Der Owner möchte es vereinheitlichen.

**Punkt 13, fünf verirrte Dateien:** Herkunft geklärt: Es sind Zwischendateien von pylyzer, einem Prüfprogramm für Python auf dem Rechner des Owners. Ihr Inhalt ist ein fehlgeschlagener Prüflauf samt lokalem Ordnerpfad. Kein Code nutzt sie. Seit dem 2026-12-21 sind sie versioniert, obwohl `.gitignore` den Ordner `__pycache__` ausschließt; einmal gelöscht, kommen sie nicht von selbst zurück. Im Git-Verlauf bleiben sie sichtbar. Empfehlung: löschen. Der Owner stimmt zu.

**Vorschlag für „Ziele“** (zu Punkt 2, noch nicht angelegt): Story „Ziele im Spiel erkennen, anzeigen und abschließen“ unter `EPIC-002`, nicht erforderlich, Priorität Important, abhängig von `STORY-024`. Ziel: Das Spiel erkennt aus der Geschichte, was die Figuren vorhaben, zeigt offene und erledigte Ziele und berücksichtigt sie beim Erzählen. Kriterien: entschieden ist, wie Ziele entstehen und enden; Spielstart und Züge legen Ziele an und schließen sie ab; „Ziele“ in der Navigation und das Seitenfeld zeigen sie.

### Decided

- Punkt 1: beheben (Owner).
- Punkt 3: eine Zeile zum Wischen (Owner); die Seite passt danach auch bei 360 px auf jedem Reiter.
- Punkt 13: Dateien löschen (Owner).
- Punkt 12: überall „LM-Studio-Adapter“, Sonderfunktion entfällt (Owner).
- Punkt 11: überall Node 24 (Owner).
- Punkt 10: Frontend-Tests nach `Frontend-Web/tests` umziehen, `tools/tests` bleibt; eigener Task `NEW-frontend-tests-umzug`, Satz in den Architekturregeln (Owner).
- Punkt 9: Beispiel „z. B. melancholisch“ aus der Übersetzungsdatei (Owner).
- Punkt 8: alle fünf Stellen herauslösen (Owner).
- Punkt 7b: Lücke schließen, noch nicht zusammengefasste Züge gehen im Wortlaut mit (Owner).
- Punkt 7: Werte über 20 beim Start ablehnen, Vorgabe in `app.toml` von 1 auf 5 (Owner).
- Punkt 6: bleibt, wie es ist (Owner).
- Punkt 5: mit beheben (Owner).
- Punkt 4: nie bearbeitete Texte und Modellwahlen beim Start automatisch erneuern (Owner).
- Punkt 2: „Ziele“ bleibt unverändert stehen (Owner). Ziele werden als eine der nächsten Aufgaben umgesetzt, sobald die Welt stabil ist.

### Open

- Freigabe zur Umsetzung.
- Einen eigenen Eintrag für Ziele anlegen? Es gibt noch keinen; Vorschlag am Ende der Besprechung.

## 2026-12-26 — Freigabe und Aufteilung

### Discussed

- Aufgeteilt nach Bereich, damit die Sessions gleichzeitig arbeiten können und sich nicht in die Quere kommen:

| Paket | Punkte | Bereich |
|---|---|---|
| A | 1, 3, 8, 9 | Oberfläche |
| B | 4, 5, 12, 13 | Backend: Einstellungen, Fehlermeldungen, Aufräumen |
| C | 7, 11 | Zusammenfassung und Gedächtnis, Node-Version |

- Punkt 10 bleibt der eigene Task `NEW-frontend-tests-umzug` und kommt danach.

### Decided

- Umsetzung der zehn Punkte in neuen Sessions mit Sonnet (Owner).
- Story `NEW-ziele` angelegt (Owner).

### Open

- Nichts.

## 2026-12-26 — Umsetzung und Prüfung

### Discussed

- Umgesetzt in drei Sessions, danach mit dem neuen `main` (Frontend 0.7.10, Backend 0.9.4) zusammengeführt:

| Punkt | Commit |
|---|---|
| 1 | 638f302 |
| 3 | f1a487c |
| 4 | eeaae41 |
| 5 | f349cbd |
| 7 | 98409a5, f9bda0f, 60294d0 |
| 8 | 999092a |
| 9 | be259e8 |
| 11 | 00de328 |
| 12 | ba4f1e0 |
| 13 | 7f07cf8 |

- Tests auf dem gemeinsamen Stand: 3008 Backend (10 Live-Tests übersprungen), 187 Tools, 472 Frontend, mypy, `tsc` und oxlint ohne Meldung, GitHub-Lauf zu b19746c grün. Kein eigener Test für die Punkte 11 und 13 (kein Verhalten).
- Punkt 4 mit echten Altständen geprüft: 23 frühere Stände der Prompts, jeweils mit dem damaligen Code in eine leere Datenbank geschrieben, danach der neue Start. 22 enden mit den Texten der Dateien, ein zweiter Start schreibt nichts; bei dreien davon weicht nur die Reihenfolge der Aufgaben ab. Der 23. (a0c6451) scheitert an einer Migration, die vor dem Merge umbenannt wurde; so war er nie auf `main`.
- Punkt 7 im Spiel geprüft (nachgestelltes Modell, 12 Züge, Abstand 5): Jeder frühere Zug kommt wörtlich oder in einem Absatz an. Bei 0 und 21 startet das Backend nicht und nennt Datei, Einstellung und Grenzen.
- Punkte 1 und 3 im Browser (Chromium) geprüft: Eingabefeld behält die Höhe; alle sieben Reiter passen bei 360 und 420 px, auch aufgeklappt. `min-width: 0` reichte nicht, nötig war `width: 100%` unter 900 px.
- Nicht geprüft: echtes Modell, echtes Handy, Safari, Firefox, Start mit Docker Compose.

Weitere Funde, nicht geändert:

- Punkt 4 erneuert nur Texte. Ändert eine Datei die vorausgewählte Option oder die Aufgaben einer Direktive, kommt das in einer bestehenden Datenbank nicht an. Verlegt ein Update die Vorauswahl auf eine neu hinzugefügte Option, hätte die Kategorie dort zwei Vorauswahlen, und das Laden der Prompts scheitert (`packaging.py`, aus dem Code geschlossen). Das galt schon vorher und kam bisher nicht vor.
- Bei 360 px bricht „Story Engine“ in der Kopfleiste auf zwei Zeilen um.
- `StoredSummaryPolicy` prüft beim Standardwert nur die Untergrenze. Ohne Folgen, weil `app_config` beide Grenzen prüft.
- `rewind` in `store.py` liest den Stand direkt, meldet einen beschädigten Stand aber schon richtig.

### Decided

- Nichts Neues.

### Open

- Freigabe für `main`.

## 2026-12-26 — Auf `main`

### Discussed

- Merge ed1d893, danach Release Backend 0.9.5 (43dd79a) und Frontend 0.7.11 (db20f70).

### Decided

- Auf `main` bringen (Owner).

### Open

- Bestätigung des Abschlusses.

## 2026-12-26 — Abschluss

### Decided

- Als erledigt abgeschlossen (Owner).

### Open

- Nichts.
