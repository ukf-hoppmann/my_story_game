# STORY-024 — Stabile Welt: alles nur einmal, nichts Unnötiges, Figuren mit festem Kern

## State

- Goal/Status: Schritt 1 und 2, die Verbesserungen aus dem ersten Testspiel und der Steckbrief sind in `main` und bestätigt (Backend und Frontend 0.7.0). Die Korrektur am Steckbrief (`TASK-125`) ist in `main` und bestätigt (Backend 0.9.0, Frontend 0.7.3). Eine Figur, die ihren Namen nennt, wird nicht mehr doppelt angelegt (`TASK-126`, in `main` und bestätigt, Backend 0.9.2, Frontend 0.7.6). Es fehlen die Auswertung des zweiten Testspiels (`TASK-104`), die Bewertung von `TASK-108` und die Entwicklung der Charakterzüge (`TASK-107`). (2026-12-26)
- Next step: Neues Testspiel mit leerer Datenbank; Gegenstände und Quest-Etappen sind in `main` (Backend 0.12.0, Frontend 0.10.0) (`TASK-104`, `TASK-134`). (2026-12-27)
- Open:
  - Falscher Schauplatzwechsel und fehlende dauerhafte Fakten aus dem dritten Testspiel: eigene Aufgaben daraus machen? (2026-12-27)
  - Soll das Vergleichs-Tool Züge aus einem Export-ZIP lesen? Ohne das ist die Messung nach dem Leeren der Datenbank nicht wiederholbar (2026-12-24)
- Decided:
  - Gegenstände mit festem Verbleib zusammen mit den Quest-Etappen nach `main` (Owner, 2026-12-27)
  - Auslegungen der Umsetzung „Gegenstände mit festem Verbleib“ bestätigt, samt Randfall beim Löschen (Owner, 2026-12-27)
  - Gegenstände mit festem Verbleib: Plan mit sechs Punkten samt Änderung von `story-turn` Regel 4 und `llm-integration` §6a freigegeben; Umsetzung in einer neuen Session mit Sonnet (Owner, 2026-12-27)
  - `TASK-097` (Zählung im Vergleichs-Tool) abgelehnt (Owner, 2026-12-26)
  - `TASK-126` abgeschlossen (Owner, 2026-12-26)
  - Doppelte Figur aus dem zweiten Testspiel: Eigenname einmal als Bezeichnung, Namen aus Updates zählen beim Wiedererkennen, Name und Aliase von Hand änderbar (`TASK-126`) (Owner, 2026-12-26)
  - Steckbrief nachbessern: Geschlecht als Auswahl, keine Spielrolle und keine Stimmungen in den Feldern (`TASK-125`) (Owner, 2026-12-26)
  - `TASK-098`, `TASK-099`, `TASK-100`, `TASK-105`, `TASK-106`, `TASK-109`, `TASK-110` und `TASK-111` abgeschlossen (Owner, 2026-12-26)
  - Steckbrief vor dem zweiten Testspiel nach `main` (Owner, 2026-12-26)
  - Plan und Regelsätze für die vier Tasks freigegeben, Umsetzung in dieser Session (Owner, 2026-12-25)
  - Aus dem ersten Testspiel vier Tasks anlegen und planen: `TASK-108`, `TASK-109`, `TASK-110`, `TASK-111` (Owner, 2026-12-25)
  - Von zwei parallelen Umsetzungen von Schritt 2 bleibt die bessere (Owner, 2026-12-25)
  - Schritt 2 nach `main` (Owner, 2026-12-25)
  - Plan und Regeltext für Schritt 2 freigegeben; Umsetzung nacheinander in neuen Sessions mit Sonnet (Owner, 2026-12-25)
  - Schritt 1 nach `main` (Owner, 2026-12-25)
  - Plan für Schritt 1 und Regeltext (`story-turn` Regeln 3 und 4) freigegeben; Umsetzung in neuen Sessions mit Sonnet (Owner, 2026-12-25)
  - Reihenfolge: Wiedererkennen, nichts Unnötiges, Testspiel, Steckbrief, Entwicklung; alles in dieser Story (Owner, 2026-12-25)
  - Stabilität geht vor Steckbrief und Charakterentwicklung (Owner, 2026-12-24)
  - Namensregel freigegeben und in `story-turn` Regel 4 und `llm-integration` §6 eingetragen (Owner, 2026-12-24)
  - Kein Zusammenführen vorhandener Dubletten: Das Spiel ist im Aufbau, die Datenbank kann geleert werden (Owner, 2026-12-24)
  - `same_as` gehört zu Schritt 1 (Owner, 2026-12-25)
  - Der Stand von `TASK-055` kommt nach `main` und ist die Basis (Owner, 2026-12-25)
- References: Spec STORY-024_spec.md, STORY-024_spec_gegenstaende.md; TASK-083 (Befunde und Vorschläge M1 bis M4), STORY-020, STORY-022, TASK-055, TASK-079

State confirmed after entry 2026-12-27 — Gegenstände in `main` (4d4e20be7625)

## 2026-12-24 — Anlage aus TASK-083

### Discussed

- Befunde und Ursachen stehen in `TASK-083` (Eintrag „Dubletten und Belangloses“ vom 2026-12-24) und werden hier nicht wiederholt. Kurz: Vorhandenes fehlt im Weltausschnitt der Extraktion, und die Freigabe legt Gleichnamiges ungeprüft an.
- Zuordnung: M1 = `TASK-099`, M2 und M4 = `TASK-098`, M3 = `TASK-100`, Messung = `TASK-097`. Paket 2 (M5 bis M8) liegt bei `STORY-022`.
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
- Fakten und Beziehungen gingen in allen diesen Zügen vollständig mit. Doppelte Fakten entstanden trotzdem; dagegen hilft keine Liste, sondern die Prüfregel (`TASK-102`).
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
| Lampe unter anderem Namen, stand im Ausschnitt (Zug 9, verworfener Versuch) | 1 | keines von beiden sicher; notfalls `TASK-100` |
| Körperteil oder Griff einer Figur als Gegenstand | 3 | Prüfregel (`TASK-102`) |

- Die Zählung verbessert die Extraktion nicht, sie zeigt nur, ob eine Änderung geholfen hat. Bei 11 von 14 falschen Einträgen genügt dafür ein Testspiel mit Export. Nützlich wird sie beim späteren Feinschliff der Prompts, wenn Unterschiede klein sind und das Modell schwankt. Als erster Schritt war sie falsch eingeordnet.
- Zusatz in Klammern bei Figuren („Name (Hand)“): Die Sperre vergleicht nur ganze Namen und ließe das durch. Vorschlag: bei Figuren den Klammerzusatz für den Vergleich weglassen. Bei Gegenständen nicht, weil er dort echte Unterschiede tragen kann (zwei Schlüssel).
- Prüfregel für Körperteile: Der Figurenname im Gegenstand reicht nicht als Merkmal, sonst fiele auch das Buch einer Figur weg. Es braucht eine Wortliste für Körperteile.
- Feste und veränderliche Figurendaten helfen nicht gegen Dubletten, aber gegen das Überschreiben. Da die Datenbank geleert werden kann, braucht der Umbau keine Übernahme alter Spiele.

**Vorgeschlagene Reihenfolge**

1. `TASK-055` übernehmen, dann `TASK-099` und `TASK-098` zusammen.
2. `TASK-101` und `TASK-102`.
3. Testspiel des Owners mit Export, Auswertung; danach Entscheidung über `TASK-100`.
4. Steckbrief: feste Angaben als eigene Felder (`TASK-079`).
5. Langsame Veränderung aus gesammelten Taten (`TASK-079`).

### Decided

- Noch nichts; Reihenfolge und Zurückstellen der Zählung liegen beim Owner.

### Open

- Bei Zustimmung anzupassen: `TASK-097` nicht mehr erforderlich und nicht mehr Voraussetzung für `TASK-099`; Kriterium 1 der Story und Kriterium 5 des Registers auf Testspiel und Auswertung umstellen.

## 2026-12-25 — Alles in einer Story, und was `same_as` bringt

### Discussed

**Aufteilung**

- Der Owner will die ganze Reihenfolge in dieser Story haben. Schritt 1: `TASK-099`, `TASK-098`. Schritt 2: `TASK-101`, `TASK-102` (bisher unter `STORY-022`). Schritt 3: `TASK-104`. Schritt 4: `TASK-105`, `TASK-106`. Schritt 5: `TASK-107`.
- Nicht erforderlich: `TASK-100`, `TASK-097`. `TASK-103` und `TASK-095` bleiben unter `STORY-022`.

**Schafft ein kleines Modell den Abgleich?**

- Frage des Owners: Kann das Modell die Welt als JSON bekommen und Änderungen anhand dessen angeben, ohne zu lange zu denken?
- Im Kern geschieht das schon: Eingabe ist eine Liste mit Handles, Antwort ist JSON mit Änderungen zu diesen Handles. Im ausgewerteten Spiel nannte das Modell rund 150 Handles, 7 davon waren unbekannt oder verwechselt. Alle 21 Extraktionsaufrufe liefen ohne Denken.
- JSON als Eingabe bringt keine zusätzliche Information, ist aber länger: Die Namensliste dieses Spiels hat 379 Zeichen als Zeilen und 972 als JSON. Ob ein Modell JSON besser liest, ist nicht gemessen. Vorschlag: bei Zeilen bleiben.
- Das lange Denken trat mit einem anderen, größeren Modell auf, das jeden Eintrag mehrfach durchging (`TASK-083`, 2026-12-18). Auch deshalb sollen Einzelheiten nur in Auszügen mitgehen.

**Wirkung von `same_as`**

- Neuer Befund: Bei beiden doppelten Nebenfiguren schrieb das Modell in die Beschreibung der neuen Figur sinngemäß, dass die vorhandene mit ihrem Handle hier erneut genannt wird. Es hatte sie also erkannt, konnte das im Antwortformat aber nicht ausdrücken.
- Das spricht dafür, das Feld gleich mitzubauen: ein kurzes Feld je neuem Eintrag, kein zusätzlicher Aufruf, dieselbe Umleitung wie bei der Namenssperre. Es ist außerdem der einzige Weg, der eine Dublette mit anderem Namen auffängt, wenn das Modell die Liste sieht.
- Nicht belegt: wie oft das Modell richtig antwortet. Gefahr ist eine falsche Umleitung, bei der ein echter neuer Gegenstand fehlt. Deshalb bekommt jede Umleitung im Log ihren eigenen Grund (Name oder `same_as`), damit das Testspiel beides getrennt zeigt.

### Decided

- Reihenfolge und Aufteilung (Owner, 2026-12-25). Open from 2026-12-25 (Reihenfolge, Zurückstellen der Zählung) resolved.

### Open

- Ob `TASK-100` in Schritt 1 vorgezogen wird; bis dahin bleibt der Task nach dem Testspiel eingeordnet.

## 2026-12-25 — `same_as` in Schritt 1, Basis ist `main`

### Discussed

- `TASK-100` ist jetzt erforderlich und nicht mehr an das Testspiel gebunden. Das Testspiel zeigt danach getrennt, wie oft über den Namen und wie oft über das Feld umgeleitet wurde.

### Decided

- `same_as` wird mit eingeplant (Owner, 2026-12-25). Open from 2026-12-25 (`same_as` vorziehen) resolved.
- `claude/busy-archimedes-cizwge` (`TASK-055`) wird nach `main` gemergt (Owner, 2026-12-25). Open from 2026-12-24 (Basis) resolved.

### Open

- Siehe Kopf.

## 2026-12-25 — Plan für Schritt 1 freigegeben

### Discussed

- Fünf Teile: Namenssperre (`TASK-098`), Ausschnitt mit Register samt Anpassung des Vergleichs-Tools (`TASK-099`), Rückfrage (`TASK-100`), Gesamtprüfung mit den geloggten Antworten ohne Modell.
- `TASK-098` und `TASK-099` berühren verschiedene Dateien und laufen gleichzeitig; `TASK-100` baut auf beiden auf.
- Hauptwort-Treffer für die Auswahl nachgerechnet: Die Lampe wird damit in allen geloggten Zügen (5 bis 10) in der neuen Erzählung gefunden, mit dem heutigen Abgleich erst ab Zug 9.
- `same_as` steht direkt nach dem Namen statt davor, damit das Modell etwas Benanntes vergleicht.
- Geänderte Prompts kommen nur in eine leere Datenbank. Vor dem Testspiel muss sie geleert werden.

### Decided

- Plan und Regeltext (Owner, 2026-12-25). Open from 2026-12-25 (allgemeine Namen, gleicher Vorschlag, Figur und Kreatur, Zeilen je Teilaufruf) resolved: wie vorgeschlagen.
- Umsetzung in neuen Sessions mit Sonnet (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Schritt 1 in `main`

### Discussed

- `main` hatte inzwischen `TASK-095` (Lebensdauer von Fakten, Backend 0.6.3). Beide änderten Freigabe, Prompts, Antwortschema und `story-turn` Regel 4 an denselben Stellen; beide Seiten sind vollständig übernommen, die Regeltexte unverändert nebeneinander.
- Zusammenspiel geprüft und mit einem Test abgesichert: Wird der bisherige Schauplatz noch einmal als neu vorgeschlagen und umgeleitet, zählt das nicht als Szenenwechsel, Szenen-Fakten bleiben.
- Ergebnis: Backend mit PostgreSQL 16 1840 bestanden, 10 übersprungen (Live-LM-Studio); Tools 186 bestanden. Durchlauf mit den geloggten Antworten unverändert (7 statt 9 neue Einträge).

### Decided

- Merge nach `main` (Owner, 2026-12-25). Version 0.6.4 statt der vorgeschlagenen 0.6.3, weil 0.6.3 schon vergeben war.

### Open

- Siehe Kopf.

## 2026-12-25 — Schritt 2 geplant

### Discussed

- Entwürfe der Specs von `TASK-101` und `TASK-102`, geprüft an den geloggten Antworten des ausgewerteten Spiels. Befunde, Optionen und Empfehlungen stehen in den Notizen der beiden Tasks.
- Reihenfolge: `TASK-101` zuerst, weil `TASK-102` auf der neuen Bedeutung eines Updates und dem Ereignis „bereinigt“ aufbaut. Beide ändern dieselbe Freigabe und laufen deshalb nacheinander.
- Die Abgrenzung der Spec („Initial-Extraktion bleibt unverändert“) passt nicht zu Kriterium 3 von `TASK-101`. Mit der Freigabe wird sie angepasst: Prompt und Zustände am Spielstart ändern sich.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-25 — Schritt 2 freigegeben

### Discussed

- Einzelheiten stehen in den Notizen von `TASK-101` und `TASK-102`.

### Decided

- Plan, Regeltext und alle vier Empfehlungen (Owner, 2026-12-25). Open from 2026-12-25 (verbrauchter Gegenstand mit gleichnamigem neuen) resolved: neu anlegen.
- `story-turn` Regel 4 und `llm-integration` §6a sind ergänzt. Die Abgrenzung der Spec zur Initial-Extraktion ist angepasst.

### Open

- Siehe Kopf.

## 2026-12-25 — Schritt 2 in `main`, Fassung ausgewählt

### Discussed

- Zwei Sessions haben Schritt 2 gleichzeitig geplant und umgesetzt. Vergleich und verbleibende Lücken stehen in `TASK-102`.

### Decided

- Die bessere Fassung bleibt, die andere (Backend 0.6.5) ist zurückgenommen (Owner, 2026-12-25).
- `TASK-101` und `TASK-102` sind abgeschlossen (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-26 — Steckbrief in `main`

### Discussed

- Der Owner lässt den Steckbrief schon vor dem zweiten Testspiel nach `main` mergen. Damit gilt die frühere Reihenfolge (erst Testspiel, dann `main`) nicht mehr.
- Folge: Das zweite Testspiel prüft die vier Verbesserungen aus dem ersten und den Steckbrief zusammen.

### Decided

- Merge nach `main`, Backend und Frontend 0.7.0 (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Acht Tasks bestätigt

### Discussed

- Der Owner bestätigt vor dem zweiten Testspiel alles, was auf Bestätigung wartete. `TASK-108` gehört nicht dazu: Sein Kriterium 4 verlangt die Bewertung im Testspiel.

### Decided

- Acht Tasks abgeschlossen, siehe Kopf (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Steckbrief nachgebessert

### Discussed

- Im Spiel standen unbrauchbare Werte dauerhaft im Steckbrief. Befund, Optionen und Umsetzung stehen in `TASK-125`.
- Folge für `TASK-104`: Das zweite Testspiel zeigt auch, ob noch Stimmungen in den Charakterzügen landen.

### Decided

- Nachbessern vor dem zweiten Testspiel (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Doppelte Figur im zweiten Testspiel

### Discussed

- Kriterium 5 ist im zweiten Testspiel nicht erfüllt: Eine Nebenfigur stand zweimal in der Welt, nachdem sie ihren Namen genannt hatte. Befund in `TASK-104`, Umsetzung in `TASK-126`.
- Folge: Kriterium 5 braucht ein weiteres Spiel mit dem neuen Stand.

### Decided

- Siehe Kopf.

### Open

- Siehe Kopf.

## 2026-12-26 — Zählung im Vergleichs-Tool abgelehnt

### Discussed

- `TASK-097` war seit 2026-12-25 zurückgestellt und nicht erforderlich. Die Auswertung der Testspiele kam ohne die Zählung aus.

### Decided

- `TASK-097` ablehnen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-27 — Gegenstände mit festem Verbleib

### Discussed

- Anlass: Im dritten Testspiel wurde kein Gegenstand gelöscht, 7 von 8 hatten am Ende keinen Verbleib. Befund in `TASK-104`.
- Kernfrage 1: Was geschieht mit Liegengelassenem? Sofort beim Ortswechsel stilllegen und bei erneuter Nennung zurückholen (empfohlen), erst nach einigen Zügen (braucht einen neuen Zähler) oder nur Alltägliches (hängt an der Einordnung des Modells). Der Owner erwartet, dass ein abgelegter Becher beim Verlassen verschwindet.
- Kernfrage 2: Zwei Besitzer im selben Vorschlag: beide verwerfen (bisher) oder der letzte gilt (empfohlen). Das Modell nennt sie in der Reihenfolge der Erzählung.
- Kernfrage 3: Besitz endet ohne neues Ziel: an den Schauplatz legen oder behalten (empfohlen). Das kleine Modell entfernt auch Beziehungen, die laut seiner eigenen Begründung bleiben sollen.
- Einordnung als Regeländerung: Punkt 1 war schon Regel und nur nicht erfüllt, Punkte 2 bis 6 ändern `story-turn` Regel 4 oder `llm-integration` §6a. Der genaue Wortlaut steht in der Spec.
- Verworfen: „nur Besitz und Löschen reparieren“. Dann bliebe alles Unnötige und Liegengelassene stehen.

### Decided

- Alle sechs Punkte samt Regeländerungen umsetzen, in einer neuen Session mit Sonnet (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Umsetzung „Gegenstände mit festem Verbleib“

### Discussed

**Stand**

- Alle sechs Punkte der Spec sind samt Regeltext umgesetzt, auf dem Branch `claude/gegenstaende-verbleib`. Nichts davon ist in `main`, keine Version geändert.
- Geprüft: Backend-Tests (3055 grün, 153 ohne PostgreSQL übersprungen), Architekturtests, mypy, Tests unter `tools/tests`. Der Durchlauf aus der Spec läuft als Test durch die echte Freigabe.
- Nicht geprüft: PostgreSQL-Tests und ein Lauf mit LM Studio. Ob das Modell die geänderten Prompts befolgt, zeigt erst das Testspiel.
- Die Grenze „nur Zug“ von `TASK-110` ist entfallen: `item_type` gibt es auch beim Spielstart.
- Ältere Tests wurden bewusst angepasst, wo sie das alte Verhalten erwarteten (Gegenstand verliert seinen Ort, zwei Besitzer fallen beide, neuer Besitzer ohne Entfernen scheitert, neuer Gegenstand bleibt ohne Ort).

**Auslegungen, wo die Spec nichts sagt**

1. Behälter (`contains`): Sein Entfernen braucht wie Besitz und Ort einen neuen Verbleib (so der Regeltext, die Spec nennt an einer Stelle nur `possesses` und `located_in`). Unter mehreren Verbleiben eines Vorschlags zählt er wie ein Ort.
2. Ein Behälter ist für eine Figur kein neuer Ort; sie behält ihren alten.
3. Rückkehr: Weitere Namen des neuen Gegenstands werden Aliase des alten, wie bei einer Umleitung.
4. Wörtliche Rede „je Absatz“: Jeder Zeilenumbruch beginnt einen Absatz.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-27 — Korrektur „Löschen gilt“ und verbleibender Randfall

### Discussed

- Die Gegenprüfung fand, dass eine Beziehung, die selbst wegfällt (überstimmt, doppelt), eine Stilllegung trotzdem verhinderte. Behoben in `b5a7cc3`: Entschieden wird jetzt beim Anwenden, nur wirklich Übernommenes hält den Gegenstand.
- Randfall: Derselbe Vorschlag legt einen Gegenstand still, nennt ihn in einer wegfallenden Beziehung und schlägt einen neuen gleichnamigen vor. Der neue wird auf den alten umgeleitet, der alte dann stillgelegt, es bleibt keiner. Das weicht von `story-turn` Regel 4 ab („does not count as existing“).
- Möglichkeiten: ein zweiter Durchlauf der Freigabe (schließt die Lücke, mehr Aufwand in der Freigabe) oder so lassen (sehr unwahrscheinliche Kombination).

### Decided

- Randfall so lassen (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Gegenprüfung und Auslegungen

### Discussed

- Gegenprüfung in der Planungs-Session: 3063 Backend-Tests, 153 PostgreSQL-Tests und 189 Tools-Tests grün. Die geloggten Modellantworten des dritten Testspiels liefen durch die neue Freigabe: Am Ende sind vier Gegenstände aktiv, jeder mit Verbleib; der abgelegte ist stillgelegt.
- Dabei gefunden und behoben (b5a7cc3): Eine Stilllegung fiel auch dann weg, wenn die Beziehung, die den Gegenstand nennt, selbst nicht gespeichert wurde (`superseded`, `duplicate`).
- Randfall, der bleibt: Ein Vorschlag legt einen Gegenstand still, nennt ihn in einer Beziehung, die wegfällt, und schlägt zugleich einen neuen mit gleichem Namen vor. Der neue wird auf den alten umgeleitet, dann wird der alte stillgelegt; es bleibt keiner. Beheben hieße, die Freigabe zweimal zu durchlaufen. Die nächste Erwähnung bringt den Gegenstand wieder. Empfehlung: so lassen.

### Decided

- Die vier Auslegungen aus dem Eintrag „Umsetzung“ gelten, der Randfall bleibt (Owner, 2026-12-27).

### Open

- Siehe Kopf.

## 2026-12-27 — Gegenstände in `main`

### Discussed

- Zusammengeführt mit `NEW-quest-etappen`, Merge 81fe6ab, Backend 0.12.0 und Frontend 0.10.0. Auf diesem Stand: 3187 Backend-Tests, 156 PostgreSQL-Tests, 193 Tools-Tests, mypy, Typen, Lint und Build grün.
- Ein echtes Modell ist mit den neuen Prompts nicht gelaufen.

### Decided

- Übernahme nach `main` (Owner, 2026-12-27).

### Open

- Siehe Kopf.
