# NEW-stabile-welt — Spezifikation

## Ziel

Figuren, Orte und Gegenstände bleiben stabil: Jeder Eintrag steht genau einmal
in der Welt, Unnötiges wird nicht gespeichert, und Figuren haben einen festen
Kern, der sich nur langsam verändert.
Anlass: In einem Spiel mit 10 Zügen entstanden 17 Einträge statt etwa 7
(`TASK-083`, 2026-12-24).

## Ursachen

1. **Nicht gezeigt:** `SelectStoryTurnContext` wählt vor der Erzählung nach
   Eingabe und voriger Erzählung aus. Derselbe Ausschnitt geht in die
   Extraktion. `ResolveMentionedEntities` verlangt den ganzen Namen am Stück;
   beschreibende Namen treffen nie. Gegenstände ohne Beziehung sind auch über
   Nachbarn nicht erreichbar.
2. **Gezeigt, trotzdem neu angelegt:** `ApproveWorldChanges` prüft nur
   Invarianten. Gleiche Namen erkennt bisher nur die Diagnose
   (`proposal_trace.same_name`).

## Abgrenzung

- Nur die Zug-Extraktion. Die Initial-Extraktion bleibt unverändert.
- Der Ausschnitt für die Erzählung bleibt unverändert.
- Kein Zusammenführen vorhandener Dubletten, keine Migration alter Spiele.
- Keine Ähnlichkeitssuche, die selbst entscheidet.
- Vergessen, Verlieren und die Lebensdauer von Fakten gehören zu `STORY-022`.
- Die Abgrenzungen zur Initial-Extraktion und zur Erzählung gelten für die
  Schritte 1 und 2. Der Steckbrief (Schritt 4) ändert beide.

## Regeln

- `story-turn` Regel 4 (Umleitung) und `llm-integration` §6 sind ergänzt
  (2026-12-24) und gelten für die Umsetzung. Bis `NEW-namenssperre` fertig ist,
  weicht der Code davon ab.
- `story-turn` Regel 2: Auswahl bleibt ohne Modellaufruf und setzt bei Kürzung
  `truncated`.
- `llm-integration` §6: Jeder ansprechbare Eintrag hat ein kurzes Handle, das
  nur für diesen einen Zug gilt.

## Bausteine

### Kennzahlen (`NEW-dubletten-kennzahlen`, zurückgestellt)

- `tools/extraction_bench/`: `changes.py`, `bench.py`, `report.py`.
- Sichere Dublette: gleiche Art, Name oder Alias gleich ohne Groß- und
  Kleinschreibung. Verdacht: gleiches Hauptwort, auch als Wortende einer
  Zusammensetzung.
- Zwei Wege: ohne Modell aus den gespeicherten Revisionen eines Spiels und
  beim Nachspielen je Variante.
- Ausgabe textfrei: nur Zahlen, Arten und Handles.

### Namenssperre (`NEW-namenssperre`)

- `application/approve_world_changes.py`: vor dem Anlegen prüfen. Die
  `local_ref` zeigt dann auf die vorhandene ID, sodass Beziehungen, Fakten und
  Szene ohne Sonderfall folgen.
- Vergleich gegen alle aktiven Entitäten der Welt, nicht nur gegen den
  Ausschnitt.
- Gegenstand: umleiten, außer der vorhandene hat einen Besitzer und der
  Vorschlag gibt dem neuen einen anderen.
- Mehrere Treffer: auf den ältesten Eintrag umleiten.
- Beschreibung und Zustände der Dublette werden verworfen, ihre Namen werden
  Aliase.
- `CandidateEntityUpdate.aliases`: ergänzen statt ersetzen. Heute schickt das
  Modell immer eine leere Liste und löscht damit alles.
- Eigener `DropCause` für die Umleitung; Logzeile ohne Modelltext.

### Ausschnitt mit Register (`NEW-ausschnitt-register`)

- `application/extract_story_turn_changes.py` und
  `application/story_prompt_sections.py` (`extraction_projection`); die Welt
  kommt aus dem geladenen `GameState`, die Auswahl nach der neuen Erzählung.
- Register: eine Zeile je aktiver Entität mit Handle, Art, Name und Aliasen.
  16 Einträge brauchten im Beispiel rund 400 Zeichen.
- Volle Zeilen: Spielerfigur, Schauplatz, Genanntes, direkte Nachbarn.
- Vorarbeit im Vergleichs-Tool: `register.py` und `excerpt.py` (V2, V3). Deren
  Listen entstehen aus dem gekürzten Ausschnitt; hier muss die Quelle die
  ganze Welt sein.
- Geteilte Extraktion (`TASK-055`): alle Teile bekommen das Register und
  dieselben Handles.

### Rückfrage (`NEW-same-as`, nur bei Bedarf)

- Pflichtfeld `same_as` je neuer Entität vor dem Namen; Handle oder „keins“.
- Umleitung über denselben Weg wie die Namenssperre.

### Beschreibung und Prüfregeln (Schritt 2)

- `NEW-beschreibung-schuetzen`: `entity_updates` trägt keine Beschreibung mehr;
  Momentanes steht in `conditions`.
- `NEW-pruefregeln-freigabe`: Regeln in `ApproveWorldChanges`, die Kriterien
  stehen am Task. Körperteile über eine Wortliste erkennen; der Figurenname im
  Gegenstand allein reicht nicht.
- Beide ändern `story-turn` Regel 4 oder das Antwortschema; der Regeltext wird
  vor der Umsetzung vorgelegt.

### Steckbrief und Entwicklung (Schritte 4 und 5)

- Drei Ebenen: fest, langsam veränderlich, momentan. Eigenschaften in Worten.
- Alte Spiele werden nicht übernommen, die Datenbank kann geleert werden.
- Felder, Auslöser und Bestätigung sind offen; Vorarbeit in `TASK-079`.

## Reihenfolge

0. Stand von `TASK-055` als Basis.
1. Wiedererkennen: `NEW-ausschnitt-register`, `NEW-namenssperre`.
2. Nichts Unnötiges: `NEW-beschreibung-schuetzen`, `NEW-pruefregeln-freigabe`.
3. `NEW-testspiel-auswerten`; danach Entscheidung über `NEW-same-as`, falls es
   nicht vorgezogen wird, und über `NEW-dubletten-kennzahlen`.
4. `NEW-steckbrief-felder`, `NEW-steckbrief-spielstart`.
5. `NEW-figuren-entwicklung`.

## Abnahme

Kriterien der Story. Das Testspiel macht der Owner, weil LM Studio nur auf
seinem Rechner läuft.
