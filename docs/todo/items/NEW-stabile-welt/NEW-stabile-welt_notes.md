# NEW-stabile-welt — Stabile Welt: Figuren, Orte und Gegenstände nur einmal

## State

- Goal/Status: Story und Tasks angelegt, Regel eingetragen, Spec steht; nichts umgesetzt. (2026-12-24)
- Next step: Owner bestätigt die neue Reihenfolge (Eintrag vom 2026-12-25, zweiter); danach `TASK-055` übernehmen und Plan für Namensliste, Auszüge und Namenssperre vorlegen. (2026-12-25)
- Open:
  - Zählung im Vergleichs-Tool zurückstellen (nicht erforderlich, keine Voraussetzung mehr)? Vorschlag: ja (2026-12-25)
  - Wie der Stand von `TASK-055` zur Basis wird: erst nach `main` mergen oder in den Arbeitsbranch übernehmen (2026-12-24)
  - Namenssperre: Gelten auch allgemeine Namen („Wache“) als dieselbe Figur? Vorschlag: ja (2026-12-25)
  - Namenssperre: Zwei gleichnamige neue Entitäten im selben Vorschlag, auch bei Spielbeginn, zu einer machen? Vorschlag: ja, braucht Ergänzung der Regel (2026-12-24)
  - Namenssperre: Figur und Kreatur beim Vergleich als gleiche Art behandeln? Vorschlag: ja, braucht Ergänzung der Regel (2026-12-25)
  - Welche Teilaufrufe außer den Namen welche vollen Zeilen bekommen, siehe Eintrag vom 2026-12-25 (2026-12-25)
  - Soll das Vergleichs-Tool Züge aus einem Export-ZIP lesen? Ohne das ist die Messung nach dem Leeren der Datenbank nicht wiederholbar (2026-12-24)
- Decided:
  - Stabilität geht vor Steckbrief und Charakterentwicklung (Owner, 2026-12-24)
  - Namensregel freigegeben und in `story-turn` Regel 4 und `llm-integration` §6 eingetragen (Owner, 2026-12-24)
  - Kein Zusammenführen vorhandener Dubletten: Das Spiel ist im Aufbau, die Datenbank kann geleert werden (Owner, 2026-12-24)
  - `same_as` nur, wenn die Messung nach dem Register noch Dubletten zeigt (2026-12-24)
- References: Spec NEW-stabile-welt_spec.md; TASK-083 (Befunde und Vorschläge M1 bis M4), STORY-020, STORY-022, TASK-055, TASK-079

State confirmed after entry 2026-12-25 — Was hilft wogegen, und neue Reihenfolge (4be2f076e45d)

## 2026-12-24 — Anlage aus TASK-083

### Discussed

- Befunde und Ursachen stehen in `TASK-083` (Eintrag „Dubletten und Belangloses“ vom 2026-12-24) und werden hier nicht wiederholt. Kurz: Vorhandenes fehlt im Weltausschnitt der Extraktion, und die Freigabe legt Gleichnamiges ungeprüft an.
- Zuordnung: M1 = `NEW-ausschnitt-register`, M2 und M4 = `NEW-namenssperre`, M3 = `NEW-same-as`, Messung = `NEW-dubletten-kennzahlen`. Paket 2 (M5 bis M8) liegt bei `STORY-022`.
- Automatisches Zusammenführen nach Ähnlichkeit ist verworfen: Ein gleiches Hauptwort erkannte zwar alle fünf Lampen-Dubletten, schlägt aber auch bei Verschiedenem an. Es dient nur als Verdachtszahl in der Messung.
- Die geloggten Antworten des ausgewerteten Laufs enthalten Story-Text. Für Tests werden daraus erfundene Beispiele gleicher Form gebaut; der Text selbst kommt nicht ins Repository.

### Decided

- Der Owner hat Story, Tasks und Namensregel beauftragt (2026-12-24).
- Paket 3 (vorhandene Dubletten zusammenführen) entfällt (Owner, 2026-12-24).

### Open

- Siehe Kopf.

## 2026-12-25 — Was heute mitgeht und was die Messung kann

### Discussed

**Messung**

- Das Vergleichs-Tool zählt noch keine Dubletten. Es spielt gespeicherte Züge mit dem Modell nach, ohne in die Datenbank zu schreiben, und misst Dauer, Token, Änderungen je Art, Ablehnungen und Übereinstimmung.
- Es liest die Züge aus der Inhalts- und Analysedatei und die Welt aus der Datenbank. Aus dem ausgewerteten Spiel sind deshalb nur die geloggten Züge 5 bis 10 nachspielbar.
- Die geteilte Extraktion ist als Variante V4 nur im Stand von `TASK-055` enthalten.
- Vorschlag: Die Zählung bekommt zwei Wege. Erstens ohne Modell aus den gespeicherten Revisionen eines Spiels, zweitens beim Nachspielen je Variante.
- Von Hand gezählter Ausgangswert dieses Spiels: 14 neue Entitäten in 11 gespielten Zügen, davon 11 falsch (`TASK-083`).

**Was heute an die Extraktion geht**

- Gezielte Auszüge je Teilaufruf gibt es seit `TASK-055` schon: Entitäten bekommt Entitäten; Beziehungen bekommt Szene, Entitäten und Beziehungen; Fakten bekommt Entitäten und Fakten.
- Die Lücke ist die Vollständigkeit. Aktive Entitäten, die im Ausschnitt standen: Zug 5 6 von 9, Zug 6 5 von 10, Zug 7 5 von 11, Zug 8 6 von 13, Zug 9 6 von 14, Zug 10 8 von 16. Die Obergrenze (15 Entitäten) war nicht der Grund; die Auswahl hat sie nicht gefunden, und nichts weist das Modell darauf hin, dass etwas fehlt.
- Fakten und Beziehungen gingen in allen diesen Zügen vollständig mit. Doppelte Fakten entstanden trotzdem; dagegen hilft keine Liste, sondern die Prüfregel (`NEW-pruefregeln-freigabe`).
- Auch die Namenslisten der Varianten V2 und V3 entstehen aus dem gekürzten Ausschnitt. Sie hätten die Lampe ebenfalls nicht enthalten.
- Größe: Alle Namen mit Handle und Art brauchen 200 bis 370 Zeichen, der heutige Ausschnitt 1.900 bis 3.600. Die ganze Welt mit Beschreibungen wäre bei 16 Einträgen noch machbar, wächst aber mit jedem Zug.

**Vorschlag: Namen immer alle, Einzelheiten nur in Auszügen**

- Alle drei Aufrufe: Name, Art und Aliase aller aktiven Einträge.
- Entitäten zusätzlich: Beschreibung und Zustände der in der neuen Erzählung Genannten, der Spielerfigur und des Schauplatzes.
- Beziehungen zusätzlich: Szene und Beziehungen dieser Einträge; Beschreibungen braucht der Aufruf vermutlich nicht.
- Fakten zusätzlich: Fakten zu diesen Einträgen; Beschreibungen vermutlich auch nicht.
- Ob das Weglassen der Beschreibungen schadet, zeigt die Messung.

**Namenssperre, noch zu klären**

- Allgemeine Namen: Eine zweite „Wache“ würde zur ersten. Erkennen lässt sich der Unterschied ohne Modell nicht. Vorschlag: so lassen; der Prompt verlangt für eine weitere Figur einen unterscheidbaren Namen.
- Zwei gleichnamige neue Entitäten im selben Vorschlag, auch bei Spielbeginn: Vorschlag, die erste zu behalten und die zweite darauf umzuleiten.
- Figur und Kreatur: Ein Drache kann einmal als Figur und einmal als Kreatur kommen. Vorschlag: für den Vergleich gleich behandeln.
- Ohne Rückfrage festgelegt: Beschreibung und Zustände der Dublette entfallen, denn als die beiden doppelten Figuren entstanden, enthielt derselbe Vorschlag auch Updates für die Originale. Ein stillgelegter Eintrag mit gleichem Namen sperrt nicht, es entsteht ein neuer.
- Grenze: Abweichende Namen wie „Meister X“ statt „X“ erkennt die Sperre nicht. Dafür sind Namensliste und gegebenenfalls `same_as` da.

### Decided

- Noch nichts Neues; die Vorschläge liegen beim Owner.

### Open

- Siehe Kopf.

## 2026-12-25 — Was hilft wogegen, und neue Reihenfolge

### Discussed

- Der Owner fragt, wozu die Zählung dient, und sieht die passenden Auszüge als den wichtigeren Ansatz, die Namenssperre als kleinen Zusatz. Beides trifft zu.
- Nachgeprüft an den 11 falschen Einträgen des ausgewerteten Spiels:

| Falsche Einträge | Anzahl | Was sie abfängt |
|---|---|---|
| Doppelte Figuren mit exakt gleichem Namen | 3 | Namenssperre, sicher. Zwei davon standen im Ausschnitt; die Liste allein hätte sie nicht verhindert |
| Lampe unter wechselnden Namen, fehlte im Ausschnitt (Züge 5 bis 8) | 4 | Namensliste und Auszüge, wahrscheinlich |
| Lampe unter anderem Namen, stand im Ausschnitt (Zug 9, verworfener Versuch) | 1 | keines von beiden sicher; notfalls `NEW-same-as` |
| Körperteil oder Griff einer Figur als Gegenstand | 3 | Prüfregel (`NEW-pruefregeln-freigabe`) |

- Die Zählung verbessert die Extraktion nicht, sie zeigt nur, ob eine Änderung geholfen hat. Bei 11 von 14 falschen Einträgen genügt dafür ein Testspiel mit Export. Nützlich wird sie beim späteren Feinschliff der Prompts, wenn Unterschiede klein sind und das Modell schwankt. Als erster Schritt war sie falsch eingeordnet.
- Zusatz in Klammern bei Figuren („Name (Hand)“): Die Sperre vergleicht nur ganze Namen und ließe das durch. Vorschlag: bei Figuren den Klammerzusatz für den Vergleich weglassen. Bei Gegenständen nicht, weil er dort echte Unterschiede tragen kann (zwei Schlüssel).
- Prüfregel für Körperteile: Der Figurenname im Gegenstand reicht nicht als Merkmal, sonst fiele auch das Buch einer Figur weg. Es braucht eine Wortliste für Körperteile.
- Feste und veränderliche Figurendaten helfen nicht gegen Dubletten, aber gegen das Überschreiben. Da die Datenbank geleert werden kann, braucht der Umbau keine Übernahme alter Spiele.

**Vorgeschlagene Reihenfolge**

1. `TASK-055` übernehmen, dann `NEW-ausschnitt-register` und `NEW-namenssperre` zusammen.
2. `NEW-beschreibung-schuetzen` und `NEW-pruefregeln-freigabe`.
3. Testspiel des Owners mit Export, Auswertung; danach Entscheidung über `NEW-same-as`.
4. Steckbrief: feste Angaben als eigene Felder (`TASK-079`).
5. Langsame Veränderung aus gesammelten Taten (`TASK-079`).

### Decided

- Noch nichts; Reihenfolge und Zurückstellen der Zählung liegen beim Owner.

### Open

- Bei Zustimmung anzupassen: `NEW-dubletten-kennzahlen` nicht mehr erforderlich und nicht mehr Voraussetzung für `NEW-ausschnitt-register`; Kriterium 1 der Story und Kriterium 5 des Registers auf Testspiel und Auswertung umstellen.
