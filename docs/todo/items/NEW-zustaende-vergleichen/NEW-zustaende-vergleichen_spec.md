# NEW-zustaende-vergleichen — Spezifikation: Zustände und Aliase

Freigegeben durch den Owner am 2026-12-25. Der Alias-Teil (zweiter Satz der
Regel, Verhalten 3) ist zurückgestellt: Der Befund dahinter war falsch, siehe
Notizen.

## Regeltext

`story-turn` Regel 4, „What is not stored“, nach dem Satz „A turn never changes
the description of an existing entity; it adds or ends single conditions.“:

> A condition equals one the entity already has also when only one of the two
> names carries an addition in parentheses. The name of a condition is not
> added as an alias.

## Verhalten

1. **Vergleich:** Zwei Zustände sind gleich, wenn ihre Namen ohne Groß- und
   Kleinschreibung und Satzzeichen gleich sind (wie bisher) oder wenn genau
   einer einen Zusatz in Klammern am Ende hat und der Rest gleich ist. Der
   vorhandene Name bleibt stehen.
2. **Beenden:** Zuerst zählt der genau gleiche Name. Gibt es ihn nicht, endet
   der Zustand, der nach Punkt 1 gleich ist.
3. **Alias:** Ein vorgeschlagener Alias entfällt, wenn er gleich heißt wie ein
   Zustand, den eine Entität hat oder der im selben Vorschlag genannt ist, auch
   ein momentaner. Schon gespeicherte Aliase bleiben.

## Grenzen

- Aliase der Form „Name (Zusatz)“ bleiben erlaubt.
- Schon doppelt gespeicherte Zustände werden nicht zusammengeführt.

## Prüfung

- „fester Griff“ und „fester Griff (rechts)“ in beiden Reihenfolgen → einer.
- „gebrochener Arm (links)“ und „gebrochener Arm (rechts)“ → zwei.
- Beenden mit und ohne Zusatz.
- Zustandsname als Alias in einem Update und in einem neuen Eintrag → entfällt.
