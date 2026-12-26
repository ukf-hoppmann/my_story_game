# NEW-ziele — Ziele im Spiel erkennen, anzeigen und abschließen

## State

- Goal/Status: Angelegt, noch nichts umgesetzt. Ein Vorschlag für Entstehen, Enden, Anzeige und Reihenfolge liegt vor; die Entscheidungen des Owners fehlen. (2026-12-26)
- Next step: Die offenen Fragen mit dem Owner klären, danach die Spec schreiben. (2026-12-26)
- Open:
  - Ziele von Hand, Seite „Ziele“ und Erzähl-Prompt vor dem Abschluss von `STORY-024` umsetzen? Empfehlung: ja (2026-12-26)
  - Wessen Ziele? Empfehlung: alle benannten Figuren, die eigene zuerst (2026-12-26)
  - Wie entstehen Ziele? Empfehlung: aus der Erzählung erkannt und zusätzlich vom Spieler angelegt, geändert und geschlossen (2026-12-26)
  - Wann endet ein Ziel? Empfehlung: erledigt oder gescheitert automatisch, nur wenn die Erzählung es zeigt; aufgegeben nur durch den Spieler; er kann ein Ziel wieder öffnen (2026-12-26)
  - Wer bestimmt das Hauptziel? Empfehlung: nur der Spieler (2026-12-26)
  - Eigener Modellaufruf für Ziele oder Teil des Aufrufs für Fakten? Empfehlung: eigener Aufruf (2026-12-26)
  - Ziele schon beim Spielstart: braucht eine Änderung von `llm-integration` §6a mit Freigabe des Owners (2026-12-26)
- Decided:
  - Story anlegen; umgesetzt wird sie, sobald die Welt stabil ist (Owner, 2026-12-26)
- References: TASK-127, STORY-024, TASK-049, TASK-080

State confirmed after entry 2026-12-26 — Vorschlag: Entstehen, Enden, Anzeige (48f78c6454d9)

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
