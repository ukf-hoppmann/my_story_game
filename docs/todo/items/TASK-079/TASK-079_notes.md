# TASK-079 — Weltwissen überarbeiten: Wünsche sammeln und Verbesserung planen

## State

- Goal/Status: Sammelstelle für Wünsche zum WorldState; Planung noch nicht begonnen. (2026-12-18)
- Next step: Wünsche des Owners sammeln; Planung erst auf Zuruf starten. (2026-12-18)
- Open:
  - Ob `TASK-049` vor oder innerhalb der Überarbeitung umgesetzt wird (2026-12-18)
  - Soll veraltetes Anfangswissen aus dem Prompt verschwinden, aus dem WorldState entfernt oder nur archiviert werden? (2026-12-18)
  - Wie stellt man sicher, dass nur relevante Dinge in die Welt kommen (wichtige Fakten, Orte, Gegenstände mit Zukunft), nicht alles Erwähnte? (2026-12-21)
- Decided:
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
  - Leeres Wissen in der Welt-Ansicht ist Umfang von `TASK-049`, hier nur als Wunsch notiert. (2026-12-18)
- References: TASK-049, TASK-025, TASK-018, TASK-055, TASK-028

State confirmed after entry 2026-12-21 — Nur Relevantes extrahieren (bf9d82bc8f45)

## 2026-12-18 — Start der Sammlung

### Discussed

- Beobachtung des Owners: Das Wissen vom Spielanfang steckt weiter im Spiel, auch wenn es nicht mehr relevant ist.
- Codebefund: Weltwissen geht nicht verloren. Entitäten werden nie gelöscht (es gibt kein RemoveEntity), jede Revision ist ein vollständiger Snapshot, alte Revisionen bleiben erhalten. Entfernt werden können nur Fakten (`RemoveFact`) und Beziehungen (`RemoveLink`).
- Der Prompt bekommt nur einen budgetierten Ausschnitt (Standard: 15 Entitäten, 20 Fakten, 10 Ziele; Immer-Rahmen plus ein Hop um Erwähntes). Was nicht erwähnt oder verknüpft ist, fällt aus dem Prompt, bleibt aber im Zustand und in der Welt-Ansicht.
- Verwandte Einträge: `TASK-049` (Wissen/Vergessen/Sichtbarkeit befüllen), `TASK-025` (historische Daten im Kontext), `TASK-018` (verdecktes Wissen im Prompt), `TASK-055` (spezialisierte Extraktion), `TASK-028` (Entitäts-Relevanz bei Initial-Extraction).

### Decided

- Der Eintrag dient als Sammelstelle für Wünsche zum Worldstate, bis die Planung beginnt.

### Open

- Wie mit veraltetem Anfangswissen umzugehen ist (ausblenden, archivieren, entfernen).

## Gesammelte Wünsche

- Veraltetes Anfangswissen soll nicht dauerhaft im Weltzustand bleiben, wenn es nicht mehr relevant ist (Owner, 2026-12-18).
- Die Welt-Ansicht zeigt im Abschnitt „Wissen“ immer „0 gewusst · 0 vergessen“ / „Noch kein Wissen erfasst“, weil das Backend keine Wissenseinträge anlegt. Siehe `TASK-049` (Owner, 2026-12-18).

## 2026-12-18 — Wissen bleibt leer, Bezug zu TASK-049

### Discussed

- Owner sah in der Welt-Ansicht den Abschnitt „Wissen“ dauerhaft leer („0 gewusst · 0 vergessen“).
- Codebefund: `GrantKnowledge` wird außerhalb der Domäne nirgends erzeugt; es gibt keine Vergessen-Operation; neue Fakten sind pauschal `public`. Das ist der Umfang von `TASK-049` (Status Open, Priorität Normal). Die Welt-Ansicht zeigt bewusst bis dahin den Leer-Hinweis.

### Decided

- Die Beobachtung wird hier als Wunsch gesammelt; die Umsetzung gehört zu `TASK-049`, nicht zu diesem Sammel-Task.

### Open

- Ob `TASK-049` in die Überarbeitung des Weltwissens einfließt oder davor einzeln umgesetzt wird (nicht entschieden).

## 2026-12-21 — Nur Relevantes extrahieren

### Discussed

- Beobachtung des Owners bei der Klärung von `TASK-090`: Die Extraktion erfasst zu viel. Beispiel: Wer sich mit einem Brotmesser ein Brot schmiert, besitzt das Messer deshalb nicht, solange er es nicht einpackt. In den Logs vom 2026-12-21 legte das Modell etwa ein Hakenmesser einer Händlerin als Besitz an.
- Gewünscht: nur wichtige Fakten, Orte und Gegenstände, die später tatsächlich eine Rolle spielen können.

### Decided

- Owner: Gehört nicht in `TASK-090`, sondern hier in die Sammlung.

### Open

- Wie man Relevanz bestimmt (Prompt-Regeln, Kriterien wie „mitgenommen, erworben, wiederkehrend“, zweiter Prüfschritt). Kandidat für eine Variante im Vergleichs-Tool (`STORY-020`).
