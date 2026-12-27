# STORY-024 — Spezifikation: Gegenstände mit festem Verbleib

Inhalt freigegeben durch den Owner am 2026-12-27 (Punkte 1 bis 6 samt Änderung
von `story-turn` Regel 4 und `llm-integration` §6a). Befund: `TASK-104`,
Eintrag vom 2026-12-27.

## Ziel

Jeder aktive Gegenstand ist bei jemandem oder an einem Ort. Was verbraucht oder
liegengelassen wurde, verschwindet aus Liste und Prompts und bleibt als Verlauf.
Unnötiges wird nicht gespeichert.

**Verbleib** heißt: Besitzer (`possesses`), Ort (`located_in`) oder Behälter
(`contains`). **Brauchbar** ist ein vorgeschlagener Verbleib, wenn beide
Verweise auflösbar sind und die Arten zur Beziehung passen.

## Verhalten

### 1. Besitz bleibt

- Der alte Verbleib eines Gegenstands wird nur zusammen mit einem brauchbaren
  neuen entfernt. Sonst fällt die Entfernung weg und der alte bleibt, auch wenn
  der neue einen unbekannten Verweis nennt oder ganz fehlt.
- `KeepLastLocation` gilt damit auch für Gegenstände, für `possesses` und
  `located_in`. Grund weiter `location_without_successor`, Erklärung angepasst.

### 2. Löschen gilt

Eine Stilllegung fällt nur weg (`still_in_use`), wenn derselbe Vorschlag den
Gegenstand mit etwas Speicherbarem ändert oder verknüpft:

- ein Update, von dem nach Abzug momentaner Zustände etwas bleibt (anhaltender
  neuer Zustand, beendeter vorhandener Zustand, neuer Alias);
- eine brauchbare Beziehung, auch eine nach Punkt 3 übersetzte.

### 3. Genau ein Verbleib

- Nennt ein Vorschlag mehrere brauchbare Besitzer, gilt der letzte. Bei mehreren
  Orten gilt ebenso der letzte. Besitzer geht vor Ort. Die übrigen fallen weg,
  neuer Grund `superseded`.
- Ein neuer Besitzer ersetzt alten Besitzer und alten Ort, auch wenn der
  Vorschlag das Entfernen vergisst.
- Ein neuer Ort ersetzt den alten Ort ebenso. Einen Besitz beendet er nur, wenn
  der Vorschlag diesen Besitz entfernt; sonst fällt der Ort weg (`superseded`).
  Grund: „Der Dolch ist in der Schenke“ darf Jorin den Dolch nicht wegnehmen.
- `located_in` von Gegenstand auf Gegenstand („Becher auf der Truhe“) übernimmt
  den Verbleib des anderen: seinen Besitzer, sonst seinen Ort, sonst den
  Haupt-Schauplatz vor dem Zug, sonst den danach.
- Ein neuer Gegenstand ohne brauchbaren Verbleib, der nicht nach Punkt 6
  wegfällt, liegt am Haupt-Schauplatz nach dem Zug (sonst an dem davor).
- Übersetzte und ergänzte Orte meldet ein neuer `CleanCause` `placed_in_scene`.
- Gibt es gar keinen Schauplatz, bleibt der Gegenstand ohne Verbleib.

### 4. Startort

- Beim Spielstart passt ein Eintrag in `scene_refs` auch über Name oder Alias
  eines vorgeschlagenen Orts.
- Führt danach kein Eintrag zu einem Ort, wird der erste unbekannte Eintrag in
  Namensform als neuer Ort mit genau diesem Namen angelegt und ist der
  Schauplatz. Namensform: laut `ref_shape` weder `handle` noch `local`, ohne
  Unterstrich, mindestens drei Buchstaben.
- Ein Eintrag, der auf eine Figur oder einen Gegenstand zeigt, fällt wie bisher
  weg.
- Gilt nur beim Spielstart, nicht im Zug.

### 5. Liegengelassenes

- Wechselt der Schauplatz (gleiche Bedingung wie `SceneFactExpiryPolicy`), wird
  jeder Gegenstand ohne Besitzer stillgelegt, dessen Ort vor dem Zug zur Szene
  gehörte und danach nicht mehr. Maßgeblich ist der Stand nach allen
  freigegebenen Änderungen: Im selben Zug Abgelegtes zählt mit,
  Mitgenommenes nicht. Was nur in einem solchen Gegenstand steckt (`contains`),
  geht mit.
- Gegenstände an anderen Orten bleiben unberührt.
- Wie bei den Szenen-Fakten ist das eine feste Regel ohne Modell. Die
  Stilllegungen sind keine Einträge des Vorschlags und werden mit den
  abgelaufenen Fakten übergeben.
- **Rückkehr:** Nennt ein neuer Gegenstand Name oder Alias eines stillgelegten,
  dessen `located_in`-Ort vor oder nach dem Zug zur Szene gehört, wird nichts
  neu angelegt. Der alte wird wieder aktiv (`ReactivateEntity`), und alles, was
  auf den neuen zeigt, zeigt auf ihn. Neuer Grund `returned`, gemeldet wie eine
  Umleitung. Ein aktiver Treffer geht vor. Was derselbe Vorschlag stilllegt,
  kommt nicht zurück. Ohne neuen Verbleib liegt der Gegenstand dort, wo er lag.

### 6. Weniger Unnötiges

- `item_type` gibt es auch beim Spielstart, mit denselben Werten und derselben
  Wirkung wie im Zug (`TASK-110`; dessen Grenze „nur Zug“ entfällt).
- Ein neuer Gegenstand ohne brauchbaren Verbleib, der nur in wörtlicher Rede
  vorkommt, wird nicht gespeichert, neuer Grund `only_mentioned`. Geprüft wird
  ohne Modell in dieser Reihenfolge:
  1. Der Beleg steht in der Erzählung (Vergleich wie `normalize_quote`): Er muss
     ganz in wörtlicher Rede liegen.
  2. Sonst: Name oder Alias kommt vor, und jedes Vorkommen liegt in Rede.
  3. Kommt nichts davon vor, gilt der Gegenstand als vorhanden.
- Wörtliche Rede: `„…“`, `„…"`, `"…"`, `“…”`, `»…«`, `«…»`, je Absatz
  ausgewertet; ohne schließendes Zeichen bis zum Absatzende. Einfache
  Anführungszeichen zählen nicht.
- Die Freigabe bekommt dafür die Erzählung in ihrer Anfrage, im Zug und beim
  Spielstart. Ohne Erzählung entfällt die Prüfung. Kein Text gelangt ins
  Betriebs- oder Analyse-Log.

## Regeltext

`story-turn` Regel 4:

- „Dependents and pairs“: Der Satz „Likewise handing over or putting down an
  item …“ entfällt. „When two items of the same proposal contradict each other,
  both are dropped“ bekommt den Zusatz „, except for two whereabouts of the same
  item (below)“. Der letzte Satz lautet neu:

  > The deactivation of an item is dropped when the same proposal updates or
  > links that item with something that can itself be stored.

- Neuer Punkt danach:

  > **Whereabouts of items:** An item has one whereabouts: an owner
  > (`possesses`), a place (`located_in`) or a container (`contains`). The old
  > one is removed only together with a usable new one; otherwise it stays. Of
  > several owners or places in one proposal the last usable one counts, and an
  > owner outweighs a place. A new owner replaces the old owner or place even
  > when the proposal does not remove it; a new place ends an ownership only
  > when the proposal removes it. An item put on or into another item takes over
  > the whereabouts of that item, else the main scene location. A new item
  > without a usable whereabouts is placed at the main scene location.

- „What is not stored“: „A new item that turn extraction classifies …“ wird „A
  new item that the extraction classifies …“. Dahinter:

  > A new item without a usable whereabouts that the narration only mentions in
  > direct speech is dropped.

- „Scene“, am Ende:

  > On such a change every item without an owner whose place was in the scene
  > before the turn and no longer is, is marked inactive by a fixed policy, with
  > what only it contains. A later new item that carries the name of an inactive
  > item is not created when the place of that item is in the scene before or
  > after the turn: the inactive item becomes active again. This is reported
  > like a redirect.

`llm-integration` §6a, nach „a reference that is unknown, duplicated, or not a
location is dropped (§6).“:

> When no scene reference leads to a location, the first unknown reference that
> has the form of a name becomes a new location with that name.

## Prompts

Nur `Backend/prompts/story.base/1.toml`; `backup/` bleibt.

- Zug (gemeinsamer Aufruf und Entitäten): „Nur wenn sie mitgenommen, erworben,
  übergeben, versprochen, gesucht oder erkennbar wichtig werden.“ wird „Nur wenn
  sie mitgenommen, erworben, übergeben oder erkennbar wichtig werden. Wovon nur
  gesprochen wird, was jemand verspricht oder plant, ist noch kein Gegenstand.“
- Spielstart: „… etwa wenn sie mitgeführt, erworben, versprochen oder gesucht
  werden“ wird „… etwa wenn sie mitgeführt oder erworben werden“, dazu derselbe
  Satz „Wovon nur gesprochen wird, …“, der Absatz zu `item_type` und: „Jeder Ort
  in scene_refs steht auch als location in entities.“
- `item_type` überall: „„kulisse“ steht nur da und spielt keine Rolle, etwa
  Möbel und feste Einrichtung (Tisch, Bett, Tresen).“
- Beziehungen (und gemeinsamer Aufruf), beim Punkt Gegenstände: „Was jemand
  besitzt und in der Hand hält oder am Körper trägt, bleibt sein Besitz: nichts
  entfernen, keinen Ort angeben. Entferne Besitz oder Ort eines Gegenstands nur
  zusammen mit dem neuen. Steht etwas auf einem Tisch oder in einem Schrank, ist
  der Ort der Raum, nicht das Möbelstück.“

## Grenzen

- Keine Änderung an Domäne, Datenbank, API und Oberfläche. Die Domäne kennt
  `DeactivateEntity` und `ReactivateEntity` schon.
- Vorhandene Spiele werden nicht nachträglich aufgeräumt.
- Ein vom Modell fälschlich genannter Schauplatzwechsel legt auch Gegenstände
  still. Das fängt nur die Rückkehr ab; der Fehler selbst ist nicht Teil davon.
- Ein zerstörter Gegenstand, der an einem Ort lag, kann über die Rückkehr mit
  seinen alten Zuständen wiederkommen. Das ist hingenommen.
- Nicht enthalten: Auftrag und Lohn als dauerhafte Fakten, falsch entfernte
  `knows`-Beziehungen.

## Prüfung

Je Verhalten ein Test, zuerst rot. Vorhandene Tests, die einen Gegenstand ohne
Verbleib oder zwei verworfene Besitzer erwarten, werden bewusst angepasst. Dazu
ein Durchlauf durch die echte Freigabe mit erfundenen Namen:

| Schritt | Vorschlag | Erwartet |
|---|---|---|
| Start | Becher und Dolch bei Jorin; Liste bei Wirt und Händlerin; Tisch als `kulisse`; `scene_refs` „Die Schenke“ und Tisch, kein Ort vorgeschlagen | Ort „Die Schenke“ ist Schauplatz; Liste bei der Händlerin; kein Tisch |
| Zug 1 | Besitz von Becher und Dolch entfernt, neue Orte mit unbekannten Verweisen | beide weiter bei Jorin |
| Zug 2 | Becher abgelegt und stillgelegt, dazu ein momentaner Zustand; Szene wechselt zur Gilde | Becher nicht mehr aktiv, Dolch bei Jorin |
| Zug 3 | neuer Beutel, Beleg im Erzähltext, Besitz mit falschen Verweisen; Brot nur in Rede | Beutel liegt in der Gilde, kein Brot |
| Zug 4 | Beutel erst bei Jorin, dann beim Wirt, nichts entfernt | Beutel beim Wirt |
| Zug 5 | Szene wieder die Schenke, neuer Gegenstand „Becher“ | derselbe Becher ist wieder aktiv und liegt dort |

Nach jedem Schritt hat jeder aktive Gegenstand genau einen Verbleib.

Angepasst werden auch Interface-Docs und Katalog, Techdocs
(`operations/logging.md`) und die Erklärungen im Log-Tool samt Tests
(`tools/content_log_glossary.py`, `tools/content_log_overview.py`).
