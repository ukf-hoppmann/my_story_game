# NEW-stabile-welt — Spezifikation

## Ziel

Jede Figur, jeder Ort und jeder Gegenstand steht genau einmal in der Welt.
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
- Relevanz (was überhaupt gespeichert wird) gehört zu `STORY-022`.

## Regeln

- `story-turn` Regel 4 (Umleitung) und `llm-integration` §6 sind ergänzt
  (2026-12-24) und gelten für die Umsetzung. Bis `NEW-namenssperre` fertig ist,
  weicht der Code davon ab.
- `story-turn` Regel 2: Auswahl bleibt ohne Modellaufruf und setzt bei Kürzung
  `truncated`.
- `llm-integration` §6: Jeder ansprechbare Eintrag hat ein kurzes Handle, das
  nur für diesen einen Zug gilt.

## Bausteine

### Kennzahlen (`NEW-dubletten-kennzahlen`)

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

## Reihenfolge

1. Stand von `TASK-055` als Basis.
2. Kennzahlen und Ausgangswert; die Namenssperre kann parallel entstehen, weil
   sie ohne Modell testbar ist.
3. Ausschnitt mit Register, messen.
4. Entscheidung über `same_as`.

## Abnahme

Kriterien der Story. Die Messungen mit echtem Modell macht der Owner, weil LM
Studio nur auf seinem Rechner läuft.
