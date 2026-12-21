# TASK-091 — Ungültige Einträge einzeln verwerfen und protokollieren statt den ganzen Zug

## State

- Goal/Status: Umgesetzt auf Branch `claude/task-091-teilfreigabe`; wartet auf Bestätigung des Owners. (2026-12-21)
- Next step: Owner prüft und bestätigt; danach Merge, Version und Tagesbericht durch den Owner-Ablauf. (2026-12-21)
- Open:
- Decided:
  - Ein ungültiger Eintrag verwirft nicht mehr den ganzen Zug; verworfene Einträge kommen ins Log. (2026-12-21)
  - Architekturregel `story-turn` Nr. 4 (Alles-oder-nichts) wird geändert. (2026-12-21)
  - Fällt eine neue Entität weg, fällt alles mit weg, was sich auf sie bezieht (Beziehungen, Fakten, Szene). (2026-12-21)
  - Ortswechsel (alten Aufenthalt entfernen, neuen anlegen) werden als Paar behandelt. (2026-12-21)
  - Widersprechen sich zwei Einträge, fallen beide weg. (2026-12-21)
  - Keine Grenze: immer das Gültige übernehmen; scheitert die Szene, bleibt die alte. (2026-12-21)
  - Entwickler-Anzeige: im Log-Viewer (Abschnitt „Verworfen“ je Zug) und eine Warnzeile mit Anzahl im Betriebslog; nichts im Spiel. Ausbau des Viewers in eigener Story `STORY-021`. (2026-12-21)
- References: `TASK-081` (Befund Lauf `0973acad`), `TASK-090`, `STORY-021` (2026-12-21)

State confirmed after entry 2026-12-21 — Umsetzung (cf12cb5bdbca)


## 2026-12-21 — Anlage

### Discussed

- Heute verwirft ein ungültiger Eintrag den ganzen Änderungsvorschlag. In den Logs vom 2026-12-21 gingen so zweimal alle übrigen, plausiblen Einträge verloren.

### Decided

- Owner: Nicht mehr alles ablehnen, wenn ein Eintrag scheitert. Die gescheiterten Einträge sollen ins Log, damit nachvollziehbar wird, was schiefging. Textfrei in der Analysedatei, Text nur in der Inhaltsdatei (Logging-Regel des Owners).

### Open

- Abhängige Einträge und Architekturregeln, siehe Head.

## 2026-12-21 — Grundsatz und Abhängigkeiten

### Discussed

- Architekturregel `story-turn` Nr. 4 schreibt heute Alles-oder-nichts vor; einzige Ausnahme sind unbekannte Referenzen.
- Was mit einem verworfenen Eintrag wegfällt; Ortswechsel; widersprüchliche Einträge.
- Grenze für „zu viel gescheitert“; ob der Spieler etwas sieht.

### Decided

- Owner: Wird umgebaut, die Architektur wird angepasst.
- Owner: Abhängigkeiten wie vorgeschlagen (neue Entität mit allem, was an ihr hängt; Ortswechsel als Paar; Widersprüche beide weg).
- Owner zur Anzeige: Der spätere Spieler braucht nichts zu sehen, der Owner möchte die Information beim Entwickeln haben.

### Open

- Grenze: Owner fragt, was sinnvoll ist. Vorschlag: immer das Gültige übernehmen, weil eine Grenze die Welt nicht richtiger macht, sondern nur mehr Züge verwirft; scheitert die Szene, bleibt die alte.
- Anzeige für die Entwicklung: Vorschlag (a) Inhaltslog-Ansicht zeigt je Zug die verworfenen Einträge mit Regel und Text, dazu eine Warnzeile mit Anzahl im Betriebslog; keine Änderung am Spiel. Alternative (b) ein Hinweis im Spiel, nur im Debug-Modus. Entscheidung offen.

## 2026-12-21 — Grenze und Entwickler-Anzeige

### Discussed

- Grenze: Eine Grenze („ab X % gescheitert alles ablehnen“) macht die Welt nicht richtiger, sie verwirft nur zusätzlich gültige Einträge. Häufiges Scheitern zeigt sich im Log.
- Anzeige: (a) Log-Viewer und Warnzeile im Betriebslog, keine Änderung am Spiel; (b) Hinweis im Spiel nur im Debug-Modus, braucht Frontend-Änderung.

### Decided

- Owner: Keine Grenze, passt so.
- Owner: (a) Log-Viewer. Der Viewer soll dafür insgesamt verbessert werden; dazu eine eigene Story `STORY-021`. Für diesen Task reicht der Abschnitt „Verworfen“ je Zug und die Warnzeile.

### Open

- Keine.

## 2026-12-21 — Umsetzung

### Discussed

- Architekturregel `story-turn` Nr. 4 ist auf Einzelfreigabe umgestellt (Wortlaut vom Owner freigegeben); Folgetexte in `llm-integration` (§6, §8), Interface-Doku, Katalog und Techdocs angepasst. Spielstart (Initial-Welt) bleibt Alles-oder-nichts.
- `ApproveStoryTurnChanges` baut Einheiten (neue Entität mit Abhängigen, Ortswechsel als Paar, Einzeleinträge), wendet sie der Reihe nach auf eine Arbeitskopie des `GameState` an und verwirft Fehlschläge samt Abhängigen. Ein Widerspruch zu einem Eintrag desselben Vorschlags (zwei Orte, zwei Besitzer) verwirft beide, danach läuft die Faltung neu (begrenzt). Die Szene gilt zuletzt; bleibt nichts übrig, bleibt die alte Szene.
- Eine unbrauchbare lokale Referenz (doppelt oder gleich einem Handle) verwirft alle neuen Entitäten damit und alles, was sie nennt. Ein Vorschlag, der ganz ungültig ist, ergibt `Success` mit leerer Änderungsmenge; der Zug wird erzählt und gespeichert.
- Logging: `ProposalItemDropped` mit `code`, `index`, `cause`, Abhängigkeit, Arten und `content_id`; je Zug eine WARNING-Zeile `proposal_partially_approved` mit Zählern. Texte nur in der Inhaltsdatei.
- Log-Viewer: Abschnitt „Verworfen“ je Versuch. Bench: `dropped`/`dropped_codes` je Lauf, Bericht zeigt teilweise freigegebene Züge.

### Decided

- Nur `located_in`-Ortswechsel sind Paare (wie beschlossen); ein Besitzwechsel (alter Besitz entfernt, neuer scheitert) wird nicht gepaart. Das könnte eine Folgeentscheidung sein.

### Open

- Besitzwechsel als Paar behandeln? Nicht beschlossen, daher nicht umgesetzt.
