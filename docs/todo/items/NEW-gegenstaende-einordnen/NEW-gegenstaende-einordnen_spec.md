# NEW-gegenstaende-einordnen — Spezifikation: Gegenstände einordnen

Freigegeben durch den Owner am 2026-12-25.

## Regeltext

`story-turn` Regel 4, „What is not stored“, nach dem Satz zu Körperteilen und
Gesten:

> A new item that turn extraction classifies as not a thing of its own (a part
> of something, an effect, a gesture, scenery) is dropped, unless it is
> redirected to an existing entity.

## Verhalten

1. **Neues Pflichtfeld** `item_type` je neuem Eintrag in der Zug-Extraktion,
   gleich nach `same_as`. Werte wie bei `lifetime` als deutsche Wörter:

   | Wert | Bedeutung |
   |---|---|
   | `ding` | eigenständiges Ding, das jemand mitnehmen kann |
   | `teil` | Teil oder Inhalt von etwas anderem (Seiten, Einband, Klinge) |
   | `wirkung` | Geruch, Geräusch, Licht, Kraft |
   | `geste` | Berührung, Blick, Körperteil |
   | `kulisse` | steht nur da und spielt keine Rolle |
   | `null` | der Eintrag ist kein Gegenstand |

2. **Prompt-Text** (Figuren und Orte sowie gemeinsamer Aufruf, in allen Sets
   gleich): „Ordne jeden neuen Gegenstand in item_type ein: „ding“ ist ein
   eigenständiges Ding, das jemand mitnehmen kann; „teil“ gehört zu etwas
   anderem, etwa die Seiten oder der Einband eines Buchs; „wirkung“ ist ein
   Geruch, ein Geräusch, Licht oder eine Kraft; „geste“ ist eine Berührung,
   ein Blick oder ein Körperteil; „kulisse“ steht nur da und spielt keine
   Rolle. Eine herausgerissene Seite ist ein „ding“. Für alles, was kein item
   ist, ist item_type null.“
3. **Freigabe:** zuerst Umleitung nach Name und `same_as` wie bisher. Ein
   übrig gebliebener neuer Gegenstand mit `teil`, `wirkung`, `geste` oder
   `kulisse` fällt mit allem weg, was an ihm hängt. Grund `not_a_thing`.
   Fehlt der Wert, wird der Gegenstand gespeichert. Bei anderen Arten wird das
   Feld ignoriert.
4. Ein aussortierter Gegenstand ist kein Ziel für die Umleitung eines späteren
   neuen Eintrags mit gleichem Namen.
5. **Wortliste:** Ein Name aus mit Bindestrich verbundenen Wörtern, die alle in
   der Liste der Körperteile und Gesten stehen („Hand-Berührung“), gilt als
   Geste, auch mit Besitzer. „Hand-Spiegel“ bleibt. Grund wie bisher
   `body_part`.

## Grenzen

- Nur Zug-Extraktion; der Spielstart bekommt das Feld nicht.
- Vorhandene Gegenstände werden nicht nachträglich aussortiert.
- Keine Änderung an Domäne, Datenbank, API und Oberfläche.

## Prüfung

- Je Wert ein Test in der Freigabe; Abhängiges fällt mit.
- `teil` mit gültigem `same_as` und `teil` mit vorhandenem Namen → Umleitung.
- Zwei neue gleichen Namens, der erste `teil`, der zweite `ding` → der zweite
  wird angelegt.
- Schema verlangt das Feld; der Prompt nennt genau die Werte des Schemas.
