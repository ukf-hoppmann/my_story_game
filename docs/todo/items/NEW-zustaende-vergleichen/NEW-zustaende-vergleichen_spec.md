# NEW-zustaende-vergleichen — Spezifikation: Zustände vergleichen

Freigegeben durch den Owner am 2026-12-25. Die Alias-Regel hat der Owner am
selben Tag gestrichen; der Grund steht in den Notizen.

## Regeltext

`story-turn` Regel 4, „What is not stored“, nach dem Satz „A turn never changes
the description of an existing entity; it adds or ends single conditions.“:

> A condition equals one the entity already has also when only one of the two
> names carries an addition in parentheses.

## Verhalten

1. **Vergleich:** Zwei Zustände sind gleich, wenn ihre Namen ohne Groß- und
   Kleinschreibung und Satzzeichen gleich sind (wie bisher) oder wenn genau
   einer einen Zusatz in Klammern am Ende hat und der Rest gleich ist. Der
   vorhandene Name bleibt stehen.
2. **Beenden:** Zuerst zählt der genau gleiche Name. Gibt es ihn nicht, endet
   der Zustand, der nach Punkt 1 gleich ist.

## Grenzen

- Aliase bleiben, wie sie sind, auch in der Form „Name (Zusatz)“.
- Schon doppelt gespeicherte Zustände werden nicht zusammengeführt.

## Prüfung

- „fester Griff“ und „fester Griff (rechts)“ in beiden Reihenfolgen → einer.
- „gebrochener Arm (links)“ und „gebrochener Arm (rechts)“ → zwei.
- Beenden mit und ohne Zusatz.
