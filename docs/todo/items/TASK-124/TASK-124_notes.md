# TASK-124 — Weiter-Knopf: die Geschichte ohne eigene Eingabe fortsetzen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` (Backend 0.8.0; Frontend 0.7.2 ein Knopf, 0.7.4 gemeinsame Box). (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt: Strich deutlich genug, „Weitererzählen“ bringt die Szene auch mehrmals hintereinander voran (Owner, 2026-12-26)
  - Weitererzähltes steht in der Box des Textes davor; dünne Linie mit kleinem „Neu erzählen“ (Variante A; Owner, 2026-12-26)
  - Ein Knopf, dessen Text mit dem Feld wechselt (Variante A); Kriterium 1 angepasst (Owner, 2026-12-26)
  - Plan, Wortlaut der Anweisung und beide Regeltexte freigegeben; Umsetzung in einer neuen Session mit Sonnet (Owner, 2026-12-26)
  - Die eigene Figur darf beim Weitererzählen Kleinigkeiten tun (Owner, 2026-12-26)
  - Task anlegen und planen (Owner, 2026-12-26)
- References: Spec TASK-124_spec.md; TASK-108 (Anlass), TASK-104, STORY-016, STORY-017

State confirmed after entry 2026-12-26 — Abschluss (29d1bbc772c5)

## 2026-12-26 — Anlage und Planung

### Discussed

Anlass: Im zweiten Testspiel endete ein Abschnitt mit der Frage der Spielerfigur (`TASK-108`). Der Owner möchte in so einem Fall einfach weitererzählen lassen.

**Wie ein Zug ohne Eingabe dargestellt wird**

| Weg | Für | Gegen |
|---|---|---|
| Eigener Zug ohne Eingabe (Empfehlung) | keine erfundene Aussage im Verlauf, eigene Anweisung an das Modell | Domäne, Datenbank, API und Oberfläche ändern sich |
| Fester Text „Erzähl weiter“ | nur Oberfläche | steht als Aussage des Spielers im Verlauf, in späteren Zügen und in der Zusammenfassung |

**Wie „keine Eingabe“ gespeichert wird**

| Weg | Für | Gegen |
|---|---|---|
| `NULL` (Empfehlung) | vorhandene Prüfung auf nichtleeren Text bleibt, ein versehentlich leerer Text bleibt ein Fehler | jeder Leser muss den Fall kennen |
| Leerer Text | keine neue Art von Wert | nicht von einem Versehen zu unterscheiden |
| Eigene Spalte für die Art der Eingabe | ausdrücklich | zwei Felder, die zusammenpassen müssen |

**Wo die Anweisung steht:** als eigener Prompt-Eintrag, damit sie in den Einstellungen bearbeitbar ist und beim Start in vorhandene Datenbanken nachgetragen wird. Ein zweiter vollständiger Erzähl-Prompt ist verworfen: Er würde den Text in sechs Dateien verdoppeln.

**Spielerfreiheit:** Die Vorgabe `strict` verbietet jede Handlung ohne Eingabe. Der Owner erlaubt Kleinigkeiten, die Anweisung nennt deshalb die Ausnahme ausdrücklich. Vorschlag für die Grenze: höchstens ein kurzes Wort, keine Entscheidung, nichts Neues.

### Decided

- Kleinigkeiten sind erlaubt (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Freigabe

### Discussed

- Plan, Wortlaut der Anweisung samt „höchstens ein kurzes Wort“ und die Ergänzungen von `story-turn` Regel 7 und `llm-integration` §5 vorgelegt.

### Decided

- Alles freigegeben, Umsetzung in einer neuen Session mit Sonnet (Owner, 2026-12-26). Die Regeltexte sind eingetragen.

### Open

- Siehe Kopf.

## 2026-12-26 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec: Migration 022, Prompt-Aufgabe `story_continuation` in `1.toml` und den fünf Sätzen, Teil `[continue]`, gemeinsamer Baustein `exchange_text` für die Zeile „Spieler: …“, API, Knopf „Weiter“.
- Nur Leerzeichen im Textfeld zählen als leer: „Weiter“ bleibt aktiv.
- Zusätzlich zur Spec: Die Eingabezeile lief bei 420 px schon vor dem neuen Knopf über den Rand; sie bricht jetzt um.
- Geprüft: Backend mit PostgreSQL, Tools, Frontend, Play-Screen im Browser. Eine mit dem Stand davor gefüllte Datenbank läuft nach Migration und Seed weiter, die neue Aufgabe steht danach im Standard und in allen Sätzen.
- Nicht geprüft: ein Lauf mit echtem Modell.

### Decided

- Nichts Neues entschieden.

### Open

- Siehe Kopf.

## 2026-12-26 — Prüfung und Zusammenführung

### Discussed

- Code, Tests und Doku gegen Spec und Kriterien gelesen; keine Abweichung gefunden.
- Alle Tests auf dem zusammengeführten Stand erneut gelaufen: Backend mit PostgreSQL 2325 bestanden, 10 übersprungen (Live-LM-Studio); Tools 187; Vitest 365; `tsc` ohne Fehler.
- Neun absichtlich eingebaute Fehler in Kopien (Datenbank-Leser, Zeile „Spieler: …“, Teil `[continue]`, falsche Aufgabe, API-Pflichtfeld, Knopf-Zustände, Sprechblase) wurden alle von Tests gefunden.
- Play-Screen im Browser bei 1280 und 420 px, Fließtext und Chat: Der Knopf ist nur bei leerem Feld aktiv, während eines Zugs und beim Neu-Erzählen aus; ein Doppelklick löst nur einen Zug aus.

### Decided

- Nichts Neues entschieden.

### Open

- Siehe Kopf.

## 2026-12-26 — Merge nach `main`

### Discussed

- Einstufung der Versionen: Backend Minor, weil die API bei Eingaben jetzt auch `null` liefert; Frontend Patch, weil der Knopf eine Teilfunktion der Spielansicht ist.

### Decided

- Merge nach `main` freigegeben (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Form der Knöpfe

### Discussed

Dem Owner gefallen zwei Knöpfe nebeneinander nicht. Seine Ideen: ein Knopf, der bei leerem Feld „Handlung erweitern“ und sonst „Handlung ausführen“ heißt, oder beide als Icons. Varianten im Stil der App gezeigt:

| Variante | Für | Gegen |
|---|---|---|
| A: ein Knopf, Text wechselt mit dem Feld (Empfehlung) | erklärt sich selbst, nie ein toter Knopf; „Neu erzählen“ wechselt schon heute im selben Knopf | auf dem Handy eigene Zeile |
| B: ein Icon im Feld | am aufgeräumtesten, auch auf dem Handy eine Zeile | „Weiter“ als Icon muss man kennen; auch „Neu erzählen“ braucht ein Icon |
| C: zwei Icons neben dem Feld | wenig Platz | weiter zwei Knöpfe, einer davon immer aus; zwei ähnliche Pfeile |

Vorschläge für A und B: Beschriftung „Weitererzählen“ statt „Handlung erweitern“, weil „Handlung“ sonst einmal die eigene Tat und einmal die Geschichte meint. Enter bei leerem Feld tut nichts, damit kein Zug aus Versehen startet. Gleiche Breite in jedem Zustand, damit nichts springt.

### Decided

- Noch nichts.

### Open

- Welche Variante; danach Kriterium 1 anpassen, das heute einen Knopf „Weiter“ neben dem Absenden verlangt.

## 2026-12-26 — Ein Knopf statt zwei

### Discussed

- Umgesetzt: ein Knopf „Weitererzählen“ / „Handlung ausführen“ / „Neu erzählen“, gleiche Breite in jedem Zustand, auf schmalen Bildschirmen über die ganze Zeile. Enter sendet nur mit Text.
- Geprüft: Vitest 366 bestanden, `tsc` ohne Fehler; im Browser bei 1280 und 420 px, Fließtext und Chat: Lage und Breite bleiben gleich, ein Doppelklick startet nur einen Zug.

### Decided

- Variante A mit den Vorschlägen zu Text, Farbe, Enter und Breite (Owner, 2026-12-26). Damit gilt Kriterium 1 in der neuen Fassung.
- Abgelehnt: B (ein Icon im Feld) und C (zwei Icons), siehe Eintrag „Form der Knöpfe“.

### Open

- Siehe Kopf.

## 2026-12-26 — Der eine Knopf in `main`

### Discussed

- Frontend 0.7.2, Patch, weil eine vorhandene Funktion verbessert wird; Backend unverändert.

### Decided

- Merge nach `main` freigegeben (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Weitererzähltes in derselben Box

### Discussed

Wunsch des Owners nach dem ersten Ausprobieren: Ein weitererzählter Abschnitt ist nur eine Verlängerung des letzten Textes. Er soll in derselben Box stehen, ein schmaler Strich zeigt den neuen Text. Eigene Knöpfe für Bild und Neu-Erzählen braucht es dazwischen nicht. Zwei Varianten im Stil der App gezeigt:

| Variante | Für | Gegen |
|---|---|---|
| A: Strich mit einem kleinen, blassen „Neu erzählen“ am Ende (Empfehlung) | der Abschnitt darüber, also auch die letzte eigene Eingabe, bleibt neu erzählbar | ein kleines Icon je Strich |
| B: nur ein Strich | am ruhigsten | nach „Weitererzählen“ lässt sich nur noch der neueste Abschnitt neu erzählen, die eigene Eingabe davor nicht mehr |

Für beide gilt: Bild und Neu-Erzählen stehen einmal unter der Box und gelten für den neuesten Abschnitt. Ein Bild bezieht die Abschnitte davor ohnehin mit ein; vorhandene Bilder bleiben an ihrer Stelle. „wird erzählt…“ und ein Fehler erscheinen in derselben Box unter dem Strich. Es gilt in Chat und Fließtext und auch direkt nach der Eröffnung. Nur die Darstellung ändert sich: Jeder Abschnitt bleibt ein eigener Zug, Speicherung, Modellanfragen und Zugzähler bleiben gleich.

Beobachtung aus dem Screenshot des Owners (ein Zug): Der Abschnitt schließt direkt an den letzten Satz an, die anderen Figuren handeln, die eigene Figur entscheidet nichts, am Ende steht eine Frage an sie.

### Decided

- Noch nichts.

### Open

- Variante A oder B; danach Kriterium 3 um die Darstellung ergänzen.

## 2026-12-26 — Gemeinsame Box umgesetzt

### Discussed

Der Owner hat Variante A gewählt. Umgesetzt nur im Frontend: Eine reine Funktion fasst die Züge zu Boxen zusammen, ein gemeinsamer Baustein zeichnet sie in beiden Ansichten. Backend, Daten, Modellanfragen und Zugzähler sind unverändert; auch ältere weitererzählte Abschnitte erscheinen dadurch zusammengefasst.

Dabei festgelegt:

- Unter der Eröffnung trägt die Linie kein Icon, weil die Eröffnung kein Zug ist und sich nicht neu erzählen lässt.
- Scheitert eine Fortsetzung, wiederholt der Knopf unter der Box den gescheiterten Zug; der Text darüber bleibt über das Icon auf der Linie neu erzählbar.
- Die Linie hat eine feste Höhe, damit der Text nicht rutscht, wenn die Icons während eines laufenden Zugs verschwinden.

Geprüft: Tests zuerst rot (9), danach Vitest, Typen und Lint; acht absichtliche Fehler in Kopien werden alle gefunden. Browser bei 1280 und 420 px in Chat und Fließtext mit Bildern, laufendem und gescheitertem Zug. Backend nicht erneut geprüft, weil unverändert.

### Decided

- Variante A: Linie mit kleinem „Neu erzählen“ (Owner). Variante B verworfen, weil sich nach „Weitererzählen“ die eigene Eingabe davor nicht mehr neu erzählen ließe.
- Die Abschlusskriterien bleiben unverändert; die Darstellung steht in der Spec.

### Open

- Ausprobieren im Spiel. Der Merge nach `main` ist erledigt (d1684ab, Frontend 0.7.4).

## 2026-12-26 — Abschluss

### Discussed

Zwei Fragen waren nach dem Merge noch offen: ob der Strich deutlich genug ist und ob „Weitererzählen“ die Szene auch beim zweiten oder dritten Mal hintereinander voranbringt. Der Owner hat beides im Spiel ausprobiert, es passt. Das ist sein Eindruck aus dem Spiel, keine Messung.

### Decided

- `TASK-124` ist abgeschlossen (Owner).

### Open

- Nichts.
