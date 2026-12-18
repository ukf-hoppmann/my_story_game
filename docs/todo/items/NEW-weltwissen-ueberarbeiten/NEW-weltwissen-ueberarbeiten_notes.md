# NEW-weltwissen-ueberarbeiten — Weltwissen überarbeiten: Wünsche sammeln und Verbesserung planen

## State

- Goal/Status: Sammelstelle für Wünsche zum WorldState; Planung noch nicht begonnen. (2026-12-18)
- Next step: Wünsche des Owners sammeln; Planung erst auf Zuruf starten. (2026-12-18)
- Open:
  - Soll veraltetes Anfangswissen aus dem Prompt verschwinden, aus dem WorldState entfernt oder nur archiviert werden? (2026-12-18)
- Decided:
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
- References: TASK-049, TASK-025, TASK-018, TASK-055, TASK-028

State confirmed after entry 2026-12-18 — Start der Sammlung (26e4e5fc708b)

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
