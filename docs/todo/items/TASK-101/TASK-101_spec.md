# TASK-101 — Spezifikation

## Ziel

Die Beschreibung sagt, wer oder was etwas ist, und kein Zug ändert sie.
Zustände halten nur Anhaltendes fest und bleiben, bis sie enden.

## Verhalten

**Beschreibung**

- `entity_updates` hat im Antwortschema, im Vertrag und in der Freigabe keine
  Beschreibung mehr.
- Prompts: Die Beschreibung einer neuen Entität sagt, wer oder was sie ist,
  nicht, was sie gerade tut. Das gilt für die Zug-Extraktion (gemeinsam und
  geteilt) und die Initial-Extraktion.

**Zustände**

- Jeder neue Zustand hat ein Pflichtfeld `lifetime` mit „momentan“ oder
  „anhaltend“, bei neuen Entitäten, bei Updates und beim Spielstart. Ohne das
  Feld beim Spielstart bliebe dort eine Haltung für immer stehen.
- Momentanes wird verworfen. Besteht ein Update danach aus nichts mehr, wird das
  ganze Update verworfen.
- Updates ersetzen die Liste nicht mehr: `added_conditions` ergänzt,
  `ended_conditions` nennt Zustände, die vorbei sind, mit dem Namen aus dem
  Ausschnitt. Vergleich über `normalize_name`.
- Ein Zustand mit schon vorhandenem Namen wird nicht doppelt angelegt, seine
  neue Beschreibung gilt. Ein unbekannter Name in `ended_conditions` wird
  übergangen und geloggt.
- Mehrere Updates derselben Entität im selben Vorschlag werden zusammengeführt
  (wie bei den Aliasen), statt dass das letzte gewinnt.

**Log**

- Verworfene Updates: `ProposalItemDropped` mit eigenem Code. Bereinigte Teile
  eines sonst übernommenen Eintrags: eigenes textfreies Ereignis mit Bereich,
  Position, Code und Anzahl. `TASK-102` benutzt dasselbe Ereignis.

## Abgrenzung

- Keine Lebensdauer „Szene“ für Zustände, keine neue Spalte: In der Domäne
  bleibt `Condition` unverändert.
- Langsame Entwicklung einer Figur gehört zu `TASK-107`.
- Kriterium 4 (Dauer und Antwortlänge) misst der Owner im Testspiel
  (`TASK-104`); Vergleichswerte stehen in `TASK-083` (2026-12-24).
