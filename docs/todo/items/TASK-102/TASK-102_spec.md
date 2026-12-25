# TASK-102 — Spezifikation: feste Regeln gegen Unnötiges und Widersprüche

Freigegeben durch den Owner am 2026-12-25. Baut auf `TASK-101`
auf (Ereignis „bereinigt“, Bedeutung eines Updates).

## Ziel

Die gemeinsame Freigabe verwirft oder bereinigt ohne Modell, was sicher falsch
ist. Sie gilt für Züge und Spielstart.

## Regeln

`story-turn` Regel 4 und `llm-integration` §6a sind ergänzt und freigegeben
(2026-12-25). Regel 4 ist dabei in Unterpunkte gegliedert, der übrige Wortlaut
ist unverändert. Momentane Zustände und die unveränderte Beschreibung setzt
`TASK-101` um, alles andere dieser Task.

## Verhalten

In dieser Reihenfolge, jeweils in einem eigenen Baustein statt in
`ApproveWorldChanges` (Architektur Regel 1):

1. **Handles im Text:** Ein `e`-Handle dieses Aufrufs, das allein steht, wird in
   allen zu speichernden Texten durch den Namen ersetzt. `<Handle>:` am Anfang
   entfällt. Steht der Name direkt davor oder in Klammern dahinter, entfällt das
   Handle samt Klammer. „<Handle>'s“ wird zum Namen mit Genitiv-s. Unbekannte
   Handles bleiben stehen.
   Das Kürzel eines neuen Eintrags zählt wie ein Handle, wenn es eine Ziffer oder
   einen Unterstrich enthält und nur einmal vergeben ist. Handles von Beziehungen
   und Fakten haben keinen Namen und entfallen; ein Pflichttext wird dabei nie leer.
   Meldung: bereinigt, `handle_in_text`.
2. **Körperteile:** Eine neue Entität der Art `item` fällt weg, wenn ihr ganzer
   Name so aufgebaut ist: Name oder Alias einer Figur im Genitiv oder ein
   besitzanzeigendes Fürwort, höchstens zwei kleingeschriebene Wörter, dann ein
   Wort der Liste. Die Liste nennt Körperteile und Gesten (Hand, Arm, Schulter,
   Griff, Blick, Lächeln, Stimme …) deutsch und englisch. „Brins linke Hand“
   fällt weg, „Brins Buch“, „Brins Handschuh“ und „Auge des Drachen“ bleiben.
   Ebenso fällt „Hand von Brin“ weg. Ohne Figurennamen fällt nur ein eindeutiges
   Körperteil weg, höchstens mit Artikel und einem Wort wie „linke“ oder „beide“;
   „abgetrennte Hand“, „Goldener Zahn“ und Gesten allein bleiben.
   Abhängiges fällt mit. Grund `body_part`.
3. **Widersprüchliches Stilllegen:** Nennt `entity_updates` oder `added_links`
   das Handle des Gegenstands, bleibt er aktiv. Grund `still_in_use`.
4. **Verbraucht und neu:** Gegenstände, deren Stilllegung danach gültig ist,
   sind für die Umleitung nicht vorhanden, weder über den Namen noch über
   `same_as`. Ein gleichnamiger neuer wird angelegt.
5. **Aufenthaltsort:** Ein entferntes `located_in` einer Figur oder Kreatur ohne
   genehmigten neuen Ort fällt weg; der alte Ort bleibt. Grund
   `location_without_successor`. Für Gegenstände gilt das nicht.
6. **Gleiches:** Verglichen wird mit dem, was nach den Entfernungen noch aktiv
   ist, und mit früheren Einträgen desselben Vorschlags. Grund `duplicate`.
   - Fakt: gleicher Text ohne Groß- und Kleinschreibung und Satzzeichen, nach
     Schritt 1, und gleiches Subjekt oder nur bei einem eines angegeben.
   - Ein vorhandener Szenen-Fakt gilt nicht als gleich, wenn der neue dauerhaft ist:
     Der dauerhafte wird angelegt, der alte endet mit der Szene.
   - Beziehung: gleiche Enden und Art; bei `related_to` auch gleiche
     Beschreibung.
   - Nennt der Zug einen Szenen-Fakt noch einmal als Szenen-Fakt und wechselt zugleich der
     Schauplatz, läuft der vorhandene nicht ab, denn er gilt laut Vorschlag
     weiter.

Nur gleicher Text zählt. Ähnliche Fakten bleiben, weil eine Ähnlichkeitssuche
auch Verschiedenes träfe.

## Grenzen

- Geht eine Figur mit unbekanntem Ziel, bleibt ihr letzter bekannter Ort stehen.
- Bekommt ein verbrauchter Gegenstand im selben Zug ein Update, etwa den Zustand
  „leer“, bleibt er aktiv. Ein fälschlich verschwundener Gegenstand wäre der
  größere Schaden.

## Tests

- Erst der Test, dann der Code; erfundene Beispiele gleicher Form wie im
  ausgewerteten Spiel.
- Je Regel ein Treffer und der nächstliegende Nicht-Treffer.
- Zusammenspiel: Stilllegen, Update und gleichnamiger neuer Gegenstand;
  Fakt entfernt und gleich neu angelegt; Szenen-Fakt beim Schauplatzwechsel;
  zwei neue Orte für eine Figur.
- Jede Regel erscheint mit eigenem Grund und ohne Modelltext im Log.
- Danach die geloggten Antworten ohne Modell durch die Freigabe schicken.

## Dokumentation

`llm-integration.md` (Interface), `catalog-application.md`, `docs/techdocs/operations/logging.md`,
`tools/content_log_glossary.py` und `tools/content_log_overview.py`, jeweils nur
betroffene Stellen.
