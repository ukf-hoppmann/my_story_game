# STORY-026 — Ziele im Spiel erkennen, anzeigen und abschließen

## State

- Goal/Status: `TASK-130` bis `TASK-133`, `TASK-135` und `TASK-136` sind in `main` und bestätigt. Offen ist nur das Testspiel `TASK-134`. (2026-12-30)
- Next step: Owner spielt und bewertet das Testspiel `TASK-134`. (2026-12-30)
- Open: Nichts. (2026-12-27)
- Decided:
  - Etappentexte sind in der Oberfläche überall fest und werden ganz angezeigt; „Etappe ergänzen“ entfällt; ersetzt für die Texte „änderbar im Wizard und unter ‚Ziele‘“ aus `TASK-135` (Owner, 2026-12-30)
  - Nach dem Ende einer Hauptquest fragt das Spiel, eine neue startet der Spieler; ersetzt „die KI leitet automatisch die nächste ab“ (Owner, 2026-12-27)
  - Quests bekommen ein bis drei Etappen mit fester Anzahl; das Spiel zählt (Owner, 2026-12-27)
  - `TASK-130` bis `TASK-133` bestätigt (Owner, 2026-12-27)
  - Nach `main` mergen, sobald alles getestet ist, ohne weitere Rückfrage (Owner, 2026-12-27)
  - Pläne für `TASK-131`, `TASK-132` und `TASK-133` freigegeben (Owner, 2026-12-27)
  - Quests sind ein optionales Feature: je Spiel ein- und ausschaltbar (Owner, 2026-12-27)
  - Regeltexte, fünf Tasks und das Streichen der Abhängigkeit von `STORY-024` freigegeben (Owner, 2026-12-27); laufende Spiele ohne Hauptquest bekommen inzwischen den Knopf statt einer automatischen
  - Umsetzung in neuen Sessions mit Sonnet (Owner, 2026-12-27)
  - Mehrere Spielerfiguren teilen sich eine Hauptquest (Owner, 2026-12-27)
  - Der Wizard zeigt die Hauptquest vor dem Start; Titel und Beschreibung sind dort änderbar (Owner, 2026-12-27)
  - Jetzt beginnen, nicht auf den Abschluss von `STORY-024` warten; ersetzt die Entscheidung vom 2026-12-26 (Owner, 2026-12-27)
  - Neuer Wortlaut für Ziel und Kriterien der Story (Owner, 2026-12-27)
  - Zuerst nur die Hauptquest; Nebenquests nur vorbereiten und erst beginnen, wenn die Hauptquest stabil läuft (Owner, 2026-12-27)
  - Speichern, wem ein Ziel gehört, für ein mögliches Spiel mit mehreren Spielern (Owner, 2026-12-27)
  - Auch die Regie hat Spieler; Ziele gibt es dort genauso (Owner, 2026-12-27)
  - Übersieht die KI ein Ende, fordert der Spieler sie zum erneuten Prüfen auf; selbst als erledigt markieren vorerst nicht (Owner, 2026-12-27)
  - Nur Ziele der Spielerfigur, nie die von NPCs (Owner, 2026-12-27)
  - Ziele entstehen nur aus der Erzählung, der Spieler legt keine an (Owner, 2026-12-27)
  - Erledigt und gescheitert setzt das Spiel, wenn die Erzählung es zeigt; aufgegeben nur der Spieler; er kann ein Ziel wieder öffnen (Owner, 2026-12-27)
  - Das Hauptziel bestimmt die KI; eigener Modellaufruf im Zug (Owner, 2026-12-27)
  - Beim Spielstart entsteht nur die Hauptquest, sinnvoll abgeleitet (Owner, 2026-12-27)
- References: Spec STORY-026_spec.md; TASK-130, TASK-131, TASK-132, TASK-133, TASK-134, TASK-135, TASK-136; TASK-127, STORY-024, TASK-049, TASK-080

State confirmed after entry 2026-12-30 — Etappentexte fest statt änderbar (5a6f738bc9bb)

## 2026-12-26 — Anlage

### Discussed

- Anlass ist Punkt 2 in `TASK-127`: „Ziele“ in der Navigation hat keine Funktion, und das Feld „Ziele“ neben der Geschichte bleibt immer leer. Der Owner lässt beides als Platzhalter stehen, weil Ziele zu den nächsten Aufgaben gehören.
- Stand im Code (Backend 0.9.3): Datenmodell, Speicherung und der Kontext für die Erzählung kennen Ziele. Weder Spielstart noch Züge legen welche an.
- `llm-integration` §6a verlangt heute, dass die erste Extraktion keine Ziele liefert. Sollen Ziele schon beim Spielstart entstehen, braucht das eine Regeländerung mit Freigabe des Owners.
- Sichtbarkeit: Für verdeckte Ziele gibt es das Feld `Visibility`; das Befüllen ist Thema von `TASK-049`.

### Decided

- Story unter `EPIC-002`, nicht erforderlich, abhängig von `STORY-024` (Owner).

### Open

- Siehe Kopf.

## 2026-12-26 — Vorschlag: Entstehen, Enden, Anzeige

### Discussed

- Anlass: Der Owner fragt nach Ideen für die Umsetzung.
- Themen: Wessen Ziele, Entstehen, Enden, Hauptziel, Modellaufruf, Erzählung, Reihenfolge. Zu keinem gibt es schon eine Entscheidung.

Stand im Code (Backend 0.9.6):

- `Goal` hat Art (Haupt-/Nebenziel), Titel, Beschreibung, Status (offen, erledigt, gescheitert) und verknüpfte Einträge. Speicherung, API und das Feld neben der Geschichte sind da. Es fehlen: wem das Ziel gehört, der Status „aufgegeben“ und der Zug von Beginn und Ende.
- Korrektur zum Eintrag „Anlage“: `Goal` hat kein Feld `Visibility`. `story-turn` Regel 1 nennt trotzdem verdeckte Ziele.
- Der Erzähl-Prompt listet Ziele auf, sagt aber nicht, was damit zu tun ist, und nennt die Figur nicht.
- Ist ein verknüpfter Gegenstand nicht mehr aktiv, fällt das Ziel ohne Hinweis aus dem Prompt, auch ein offenes Hauptziel; `truncated` bleibt falsch (`ApplySelectionBudget`, mit einem kleinen Skript nachgestellt).
- `SelectReferencedFactsKnowledgeGoals` prüft den Status nicht: Erledigte Ziele können weiter in den Prompt kommen (aus dem Code).

Wie entstehen Ziele?

| Weg | Für | Gegen |
|---|---|---|
| Nur aus der Erzählung | kein Aufwand für den Spieler | Fehler des Modells bleiben stehen |
| Nur vom Spieler | zuverlässig, kein Modellaufruf | erfüllt das Ziel der Story nicht |
| Beides (Empfehlung) | Fehler sofort korrigierbar | mehr Oberfläche |

- Gegen zu viele Ziele: nur was über die Szene hinausreicht, höchstens ein neues je Zug, Abgleich mit den offenen Zielen über Handles.
- Wessen Ziele: alle benannten Figuren, die eigene zuerst. Erkannt wird nur, was in der Erzählung steht; die Anzeige verrät also nichts, was der Spieler nicht gelesen hat. Geheime Pläne wären eine spätere Story.
- Enden: automatisch nur, wenn die Erzählung es zeigt. Fehlende Erwähnung beendet kein Ziel. Alternative ist eine Rückfrage beim Spieler: sicherer, unterbricht aber das Spiel.
- Hauptziel: legt der Spieler fest; es steht als „Aktuelles Ziel“ oben, wie im Mockup `Web_UI.png`.
- Erzählung: Ziele geben eine Richtung, keinen Zwang. Andere Figuren verfolgen ihre selbst, die Spielerfigur nur auf Eingabe. Einer der Vorschläge zum Weiterspielen führt zu einem offenen Ziel.

Eigener Modellaufruf?

| Weg | Für | Gegen |
|---|---|---|
| Eigener Aufruf neben Figuren, Beziehungen, Fakten (Empfehlung) | eine kurze Frage, leichter für kleine Modelle | ein Aufruf mehr je Zug |
| Teil des Aufrufs für Fakten | kein weiterer Aufruf | längerer Prompt, mehr Fehler zu erwarten |

- Reihenfolge: (1) Ziele von Hand, Seite „Ziele“ und Erzähl-Prompt, (2) Erkennen im Zug, (3) Erkennen beim Spielstart, (4) Testspiel. Schritt 1 braucht die stabile Welt nicht und zeigt früh, ob Ziele die Geschichte besser machen.

### Decided

- Nichts.

### Open

- Alle Fragen im Kopf.

## 2026-12-27 — Entscheidungen und Bestand

### Discussed

- Der Owner hat sechs der sieben Fragen beantwortet, zwei davon anders als empfohlen: keine Ziele von NPCs, keine frei angelegten Ziele. Das Hauptziel bestimmt die KI statt des Spielers. Zur Reihenfolge gibt es noch keine Antwort.
- Folge: Der vorgeschlagene erste Schritt „Ziele von Hand“ entfällt. Ein Feld, wem ein Ziel gehört, wird nicht gebraucht.

Bestand (Backend 0.9.6, Frontend 0.7.12):

| Teil | Stand |
|---|---|
| Modell, Speicherung, API | da: Haupt- und Nebenziel, Titel, Text, offen/erledigt/gescheitert. Es fehlen „aufgegeben“ und der Zug von Beginn und Ende |
| Neu erzählen | da: Ziele gehören zum Weltstand jeder Revision und gehen beim Zurückspulen mit (aus dem Code) |
| Feld neben der Geschichte | da, mit Test; bleibt leer |
| Erzähl-Prompt | listet Ziele auf, offene Hauptziele immer; ohne Anweisung, was damit zu tun ist |
| Spielstart | fehlt; `llm-integration` §6a verbietet Ziele |
| Bestätigen im Wizard | verwirft Ziele: `_apply_decisions` baut die Welt ohne `goals` neu auf (mit einem kleinen Skript nachgestellt). Muss geändert werden, sonst geht die Hauptquest verloren |
| Erkennen im Zug | fehlt: Aufruf, Prompt in allen sechs Dateien, Freigabe. Nutzbar sind parallele Aufrufe (`TurnCallPool`), Handles, Belege und Logs |
| Seite „Ziele“, Aufgeben und Wieder öffnen | fehlt; Vorbild ist das Ändern einer Figur (`EditRunCharacter`) |

Hauptquest ableiten:

| Weg | Für | Gegen |
|---|---|---|
| Zusammen mit der Eröffnung (Empfehlung) | kennt Prämisse und Genre, Eröffnung und Quest passen zusammen, kein weiterer Aufruf, läuft mit dem Modell für die Story | die Eröffnung liefert ein Feld mehr |
| In der ersten Extraktion | kein weiterer Aufruf | sieht nur die Eröffnung (§6a), kann also nichts aus der Prämisse ableiten |
| Eigener Aufruf nach der Eröffnung | einfache, kurze Aufgabe | Spielstart dauert länger |

Weitere Vorschläge für die Spec:

- Alle offenen Ziele kommen in den Erzähl-Prompt, beendete nicht. Ziele werden nicht mehr mit Einträgen der Welt verknüpft; damit entfällt der Fehler, dass ein Ziel mit einem verbrauchten Gegenstand verschwindet.
- Der Aufruf im Zug bekommt nur die neue Erzählung und die offenen Ziele, nicht die ganze Welt.
- Scheitert dieser Aufruf auch beim zweiten Versuch, bleibt der Zug gültig und die Ziele bleiben, wie sie sind (wie bei der Zusammenfassung).
- Bei ausgeschalteter Weltverfolgung entsteht nur die Hauptquest; im Zug wird nichts erkannt.
- Laufende Spiele bekommen keine Hauptquest nachträglich.

Backlog-Stand: Auf `main` heißt die Story `STORY-026`. `TODO.md` und `archive.md` enthalten dort seit c79cfe6 Konfliktmarker; diese Notizen liegen deshalb auf dem Arbeitsbranch noch unter dem Platzhalter.

### Decided

- Nur Ziele der Spielerfigur, nie die von NPCs (Owner).
- Ziele entstehen nur aus der Erzählung; der Spieler legt keine an (Owner).
- Enden wie vorgeschlagen (Owner).
- Das Hauptziel bestimmt die KI (Owner).
- Eigener Modellaufruf für das Erkennen (Owner).
- Beim Spielstart nur die Hauptquest, sinnvoll abgeleitet (Owner).

### Open

- Alle Fragen im Kopf. Offen vom 2026-12-26 (wessen Ziele, Entstehen, Enden, Hauptziel, Modellaufruf, Spielstart) sind damit entschieden.

## 2026-12-27 — Hauptquest zuerst, Besitz und erneutes Prüfen

### Discussed

- Die Konfliktmarker auf `main` hat der Owner aufgelöst (9f95fb6). Geprüft: keine Marker, keine Fehler im Backlog, die Story steht nur noch als `STORY-026` darin.
- Wem ein Ziel gehört: gespeichert an der Figur statt am Konto. Welches Konto eine Figur steuert, steht schon in der Mitgliedschaft; wechselt der Spieler, bleibt das Ziel bei der Figur. Ein Ziel kann mehreren Figuren gehören. Ersetzt die Folgerung vom selben Tag, das Feld werde nicht gebraucht.
- Regie: Der Wizard lässt auch dort Figuren als Spieler markieren, es darf aber auch keine sein. Dann gehört die Hauptquest niemandem und gilt für die Geschichte.
- Erneut prüfen statt selbst als erledigt markieren. Damit das mehr findet als die Prüfung im Zug, liest die KI alle Züge seit Beginn der Quest, höchstens die letzten 20.
- Nebenquests: Die Frage nach Aufträgen von NPCs betraf sie und ist damit zurückgestellt. Das Datenmodell kennt sie, angelegt werden keine.
- Korrektur zum vorigen Eintrag: Kommt die Hauptquest aus der Eröffnung, muss `llm-integration` §6a nicht geändert werden. Es verbietet Ziele nur der ersten Extraktion.
- Nächste Hauptquest: Die Prüfung im Zug sieht nur die neue Erzählung und kann keine sinnvolle ableiten. Vorschlag: ein eigener Aufruf mit dem Story-Modell, nur wenn eine Quest endet.
- Mehrere Spielerfiguren:

| Weg | Für | Gegen |
|---|---|---|
| Eine gemeinsame Hauptquest (Empfehlung) | hält die Geschichte zusammen, ein Aufruf je Zug | Figuren mit eigenen Wegen passen schlechter |
| Eine je Figur | mehr Eigenleben je Spieler | mehr zu prüfen, die Erzählung muss mehreres verfolgen |

### Decided

- Speichern, wem ein Ziel gehört (Owner).
- Auch die Regie hat Spieler (Owner).
- Erneutes Prüfen durch die KI statt eigenem Häkchen (Owner).
- Nebenquests nur vorbereiten, bis die Hauptquest stabil läuft (Owner).

### Open

- Gemeinsame Hauptquest, Anzeige im Wizard, Folgequest, Beginn, Wortlaut der Story und Regeltexte, siehe Kopf.

## 2026-12-27 — Empfehlungen angenommen, Regeltexte und Aufteilung

### Discussed

- Der Owner nimmt alle vier Empfehlungen und den neuen Wortlaut an. Ziel, Kriterien und Zusammenfassung in `TODO.md` sind angepasst.
- Beim Ausarbeiten festgelegt, Einzelheiten in der Spec:
  - `related_entity_ids` wird umbenannt und trägt künftig die Figuren, denen ein Ziel gehört. Ein zweites Feld daneben hätte keinen Nutzen, weil bisher nichts Ziele anlegt.
  - Eine neue Hauptquest entsteht immer dann, wenn nach einem Zug keine offen ist. Damit sind Ende, Aufgeben und eine fehlende Quest aus der Eröffnung mit einer Regel abgedeckt.
  - Ob der Beleg wörtlich in der Erzählung steht, wird nur protokolliert. Es zur Bedingung zu machen, würde bei kleinen Modellen echte Enden verwerfen; das Testspiel zeigt, ob es nötig ist.
  - Höchstens eine offene Hauptquest im Spiel statt je Figur: folgt daraus, dass sich die Figuren eine teilen.
- Laufende Spiele: Der angenommene Entwurf nahm sie aus. Mit der Regel „keine offen, also ableiten“ bekämen sie ohne Mehraufwand eine Hauptquest; sie auszunehmen, bräuchte eine eigene Bedingung. Empfehlung: einschließen. Offen.
- Aufteilung (Vorschlag, je eine Session):

| Task | Ergebnis | Braucht |
|---|---|---|
| 1. Hauptquest beim Spielstart | Quest aus der Eröffnung, im Wizard änderbar, gespeichert, neben der Geschichte sichtbar | – |
| 2. Erzählung verfolgt die Hauptquest | offene Ziele immer im Prompt, neuer Absatz, passender Vorschlag | 1 |
| 3. Ende erkennen und nächste Quest ableiten | Prüfung und Ableitung im Zug | 1 |
| 4. Seite „Ziele“ | Übersicht, noch mal prüfen, aufgeben, wieder öffnen | 3 |
| 5. Testspiel | Owner bewertet, ob die Quest passt und richtig endet | 2, 3, 4 |

- Befund auf `main`: 81b824d hat `story.base/1.toml` und vier der fünf Prompt-Sätze nach `others/` verschoben. Den Ordner lädt der Code nicht. Ohne `1.toml` startet das Backend nicht, 377 Tests scheitern (ohne die Persistenz-Tests). Mit zurückgelegter `1.toml` bleiben 18 Tests rot, die die verschobenen Sätze erwarten.

### Decided

- Alle vier Empfehlungen und der neue Wortlaut der Story (Owner).

### Open

- Regeltexte, laufende Spiele, Tasks samt Abhängigkeit und `1.toml`, siehe Kopf.

## 2026-12-27 — Freigabe, Quests als Option

### Discussed

- Der Owner gibt Regeltexte, Aufteilung und den ersten Task frei und möchte Quests ein- und ausschalten können, je nachdem, wie man spielen will.
- Wo der Schalter sitzt:

| Möglichkeit | Dafür | Dagegen |
|---|---|---|
| je Spiel, in der Spielkonfiguration | passt zu „je nachdem, wie man spielen möchte“; Weg über Wizard und Einstellungen gibt es schon | – |
| global durch den Admin, wie die Weltverfolgung | ein Schalter für alles | gilt für alle Spieler und Spiele zugleich |

- Gewählt: je Spiel, jederzeit änderbar, Vorgabe an. Ausgeschaltet bleiben gespeicherte Ziele erhalten, wirken aber nirgends. Die freigegebenen Regeltexte bekommen dafür je einen Satz.
- `main` hat sich geändert: `gemini_combined` ist jetzt der Standard-Prompt, es gibt keine weiteren Sätze mehr, und das Backend startet wieder. Der Lauf auf GitHub war trotzdem rot, weil ein Vergleichstest ohne Sätze übersprungen wurde; behoben auf dem Arbeitsbranch.

### Decided

- Quests sind je Spiel abschaltbar; der Rest wie vorgeschlagen (Owner).

### Open

- Pläne für die folgenden Tasks.

## 2026-12-27 — Plan für Erzählung, Ende und Seite „Ziele“

### Discussed

- Die drei Pläne stehen als Vorschlag in den Specs von `TASK-131`, `TASK-132` und `TASK-133`.
- Aufteilung: Eine Session baut das Backend der drei Tasks nacheinander, weil sie dieselben Dateien berühren. Eine zweite baut gleichzeitig die Seite „Ziele“ gegen die festgelegte Schnittstelle. Danach gemeinsame Prüfung wie beim ersten Task.
- Kosten: ein kurzer Modellaufruf mehr je Zug, ein zweiter nur, wenn keine Hauptquest offen ist.
- Empfehlung: erst nach diesen drei Tasks nach `main`, dann das Testspiel.

### Decided

- Nichts.

### Open

- Freigabe der drei Pläne (Owner).

## 2026-12-27 — Erster Task in main

### Discussed

- Der erste Task geht vor den übrigen nach `main`; Einzelheiten in den Notizen von `TASK-130`.

### Decided

- Erst mergen, danach fragt Claude noch einmal nach der Freigabe der drei Pläne (Owner).

### Open

- Freigabe der drei Pläne (Owner).

## 2026-12-27 — Freigabe der drei Pläne

### Discussed

- Eine Session baut das Backend von `TASK-131`, `TASK-132` und `TASK-133` nacheinander, eine zweite gleichzeitig die Seite „Ziele“. Die Schnittstelle dafür steht in der Spec von `TASK-133`.
- Der Standard für gleichzeitige Modellaufrufe steigt auf 4 (Notizen von `TASK-055`). Mit der Prüfung der Hauptquest sind bis zu fünf Aufrufe möglich, der fünfte wartet.

### Decided

- Die drei Pläne sind freigegeben, umgesetzt wird in neuen Sessions mit Sonnet (Owner).
- Sobald alles getestet ist, geht es nach `main` (Owner).

### Open

- Nichts.

## 2026-12-27 — Alle Teile gebaut und geprüft

### Discussed

- `TASK-131`, `TASK-132` und `TASK-133` sind fertig; Einzelheiten stehen dort in den Notizen.
- Mit einem echten Modell ist nichts davon geprüft. Ob die Quest zur Geschichte passt und richtig endet, zeigt erst `TASK-134`.

### Decided

- Merge nach `main` nach bestandenem Test (Owner).

### Open

- Nichts.

## 2026-12-27 — Tasks bestätigt

### Decided

- `TASK-130` bis `TASK-133` sind abgeschlossen (Owner). Die Story bleibt offen, bis das Testspiel `TASK-134` gespielt und bewertet ist (Kriterium 6).

## 2026-12-27 — Vorschlag: nach dem Ende einer Hauptquest fragen

### Discussed

- Anlass: Der Owner nahm an, dass nach einer fertigen Quest noch keine neue beginnt, und schlägt eine Frage vor, etwa „Hauptquest abgeschlossen, neue starten“.
- Stand: Die nächste Quest entsteht schon automatisch im selben Zug. In der Geschichte weist nichts auf das Ende oder die neue Quest hin; das Feld neben der Geschichte zeigt einfach die neue.
- Möglichkeiten:
  - A: automatisch lassen und nur einen Hinweis zeigen. Kleinster Aufwand, aber keine Wahl, und die neue Quest beginnt mitten in der Schlussszene.
  - B: fragen. Unter dem Abschnitt, der die Quest beendet, steht das Ergebnis mit „Neue Hauptquest starten“. Wer weiterspielt, spielt ohne Quest; der Knopf bleibt auf der Seite „Ziele“. Die Karte erscheint nur nach dem Zug, der die Quest beendet, deshalb muss kein „Später“ gespeichert werden.
  - C: je Spiel einstellbar, automatisch oder fragen. Mehr Einstellungen ohne erkennbaren Bedarf.
- Empfehlung: B. Nach dem Klick zeigt die KI einen Vorschlag wie im letzten Schritt des Startdialogs, Titel und Beschreibung änderbar, mit „Starten“ und „Anderer Vorschlag“. Gespeichert wird erst beim Starten.
- Folgen von B: Der Modellaufruf für die nächste Quest entfällt im Zug und läuft nur auf Klick. Laufende Spiele ohne Quest und aufgegebene Quests bekommen denselben Knopf statt einer automatischen Quest. `story-turn` Regeln 4 und 9 ändern sich, das braucht die Freigabe des Owners. Keine Migration. Umfang: ein Task mit Backend und Frontend.

### Open

- Entscheidung des Owners über B, einen neuen Task und die Regeländerung. B ersetzt zwei Entscheidungen vom 2026-12-27: die nächste Quest leitet die KI automatisch ab, und laufende Spiele bekommen automatisch eine.

## 2026-12-27 — Neue Hauptquest auf Knopfdruck

### Decided

- Möglichkeit B aus dem Vorschlag: fragen statt automatisch ableiten, umgesetzt in einer neuen Session mit Sonnet (Owner). Task `TASK-136` unter dieser Story, dort stehen die Einzelheiten.
- Damit entfallen zwei Entscheidungen vom 2026-12-27: Die nächste Quest entsteht nicht mehr automatisch, und laufende Spiele ohne Quest bekommen den Knopf.
- `story-turn` Regeln 4 und 9 und `llm-integration` §6d und §8 sind angepasst.

## 2026-12-27 — Etappen mit Anzahl

### Discussed

- Anlass ist das erste Testspiel (`TASK-134`): Eine Quest hatte keinen Zwischenstand und endete nach dem ersten Auftrag.
- Folge für den Umfang der Story: Der bisher ausgeschlossene Fortschritt kommt als Zählung dazu, Balken bleiben draußen. Ob eine Quest erledigt ist, entscheidet nicht mehr das Modell.

### Decided

- Etappen mit Anzahl für alle Quests, Aufgabe `TASK-135` (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Etappen und neue Hauptquest zusammengeführt

### Discussed

- Beide Änderungen entstanden gleichzeitig auf verschiedenen Branches und ändern dieselben Regeln. Sie widersprechen sich nicht: Das Spiel zählt die Etappen und beendet die Quest, eine neue startet der Spieler. Der Vorschlag bringt Etappen mit, die er vor dem Starten ändern kann, wie im Wizard.
- `story-turn` Regeln 4 und 9 und `llm-integration` §6d und §8 enthalten jetzt beides.

## 2026-12-30 — `TASK-135` und `TASK-136` bestätigt

### Decided

- Beide abgeschlossen (Auftrag des Owners: prüfen und bei Abschluss bestätigen); Einzelheiten dort.

### Open

- Kriterium 6 der Story: Testspiel `TASK-134`.

## 2026-12-30 — Etappentexte fest statt änderbar

### Discussed

- Wunsch des Owners: Etappentexte sollen nicht änderbar sein, und zu lange Texte sollen erkennbar und lesbar sein, etwa mit „…“ und Hovertext.
- Abgewogen: „…“ mit Hovertext bleibt einzeilig, geht aber nicht auf Handy und Tablet und schlecht mit der Tastatur. Umbrechen braucht mehr Höhe, zeigt aber alles sofort. Empfohlen: umbrechen.
- Folge: Eine neue Etappe bräuchte ein Textfeld, deshalb entfällt „Etappe ergänzen“. Eine unpassende Etappe lässt sich nur noch entfernen.

### Decided

- An allen drei Stellen (Wizard, „Neue Hauptquest starten“, „Etappen ändern“) fester, umbrechender Text; Anzahl und „Entfernen“ bleiben, ebenso Titel und Beschreibung als Felder (Owner). Ersetzt für die Texte die Entscheidung vom 2026-12-27 in `TASK-135`.
- Nur die Oberfläche ist geändert; die Schnittstelle nimmt weiterhin geänderte und neue Etappen an.

### Open

- Kriterium 6 der Story: Testspiel `TASK-134`.
