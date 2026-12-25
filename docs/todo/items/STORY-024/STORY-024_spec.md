# STORY-024 — Spezifikation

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

- Nur die Zug-Extraktion. Die Initial-Extraktion bleibt unverändert; über die
  gemeinsame Freigabe gilt dort nur die Namenssperre im selben Vorschlag.
- Der Ausschnitt für die Erzählung bleibt unverändert.
- Kein Zusammenführen vorhandener Dubletten, keine Migration alter Spiele.
- Keine Ähnlichkeitssuche, die selbst entscheidet.
- Vergessen, Verlieren und die Lebensdauer von Fakten gehören zu `STORY-022`.
- Die Abgrenzungen zur Initial-Extraktion und zur Erzählung gelten für die
  Schritte 1 und 2. Der Steckbrief (Schritt 4) ändert beide.

## Regeln

- `story-turn` Regel 3 (eigener Ausschnitt) und Regel 4 (Umleitung) sowie
  `llm-integration` §6 sind ergänzt und freigegeben (2026-12-25). Bis Schritt 1
  fertig ist, weicht der Code davon ab.
- `story-turn` Regel 2: Auswahl bleibt ohne Modellaufruf und setzt bei Kürzung
  `truncated`.
- `llm-integration` §6: Jeder ansprechbare Eintrag hat ein kurzes Handle, das
  nur für diesen einen Zug gilt.

## Bausteine

### Kennzahlen (`TASK-097`, zurückgestellt)

- `tools/extraction_bench/`: `changes.py`, `bench.py`, `report.py`.
- Sichere Dublette: gleiche Art, Name oder Alias gleich ohne Groß- und
  Kleinschreibung. Verdacht: gleiches Hauptwort, auch als Wortende einer
  Zusammensetzung.
- Zwei Wege: ohne Modell aus den gespeicherten Revisionen eines Spiels und
  beim Nachspielen je Variante.
- Ausgabe textfrei: nur Zahlen, Arten und Handles.

### Wiedererkennen (Schritt 1)

Einzelheiten stehen in den Specs der Tasks:

- Namenssperre in der Freigabe: [TASK-098_spec.md](../TASK-098/TASK-098_spec.md)
- Ausschnitt nach der Erzählung mit Register:
  [TASK-099_spec.md](../TASK-099/TASK-099_spec.md)
- „Gibt es das schon?“: [TASK-100_spec.md](../TASK-100/TASK-100_spec.md)

Was jeweils hilft: Der Name fängt gleichnamige Figuren sicher ab. Das Register
zeigt dem Modell, was es sonst nicht sähe. `same_as` fängt abweichende Namen ab.

### Beschreibung und Prüfregeln (Schritt 2)

- `TASK-101`: `entity_updates` trägt keine Beschreibung mehr;
  Momentanes steht in `conditions`.
- `TASK-102`: Regeln in `ApproveWorldChanges`, die Kriterien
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
1. Wiedererkennen: `TASK-098` und `TASK-099` unabhängig voneinander, danach
   `TASK-100`. Zum Schluss die geloggten Antworten des ausgewerteten Spiels
   ohne Modell durch die neue Freigabe schicken.
2. Nichts Unnötiges: `TASK-101`, `TASK-102`.
3. `TASK-104`; danach Entscheidung über
   `TASK-097`.
4. `TASK-105`, `TASK-106`.
5. `TASK-107`.

## Abnahme

Kriterien der Story. Das Testspiel macht der Owner, weil LM Studio nur auf
seinem Rechner läuft.
