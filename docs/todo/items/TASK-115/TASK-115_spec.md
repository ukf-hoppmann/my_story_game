# TASK-115 — Zugriffsprüfung in die Operationen holen und nur einmal bauen (Spec)

## Ziel

Jede Operation, die ein Spiel im Auftrag eines Nutzers liest oder ändert, prüft die Mitgliedschaft selbst, mit einer gemeinsamen Prüfung.

## Aufbau

- Eine gemeinsame Mitgliedsprüfung neben `RunAccessDenied` in `application/game_state/`; Meldung wie heute.
- Benutzt von `LoadGame`, `LoadPlayerInput`, `LoadOpenPlayerInput`, `SubmitStoryTurn`, `ReplayStoryInput`, `RewindStoryToInput`.
- Neu geprüft in `UpdateGameConfiguration` und `EditRunCharacter`: Die Anfragen enthalten den `RunInitiator`, die Operationen bekommen einen `GameRunReader`.
- Der Router zum Ändern einer Figur lädt das Spiel nicht mehr; der für die Einstellungen weiterhin, weil er die aktuellen Werte braucht.

## Regel

Neue Regel 12 in `architecture.md`, freigegeben vom Owner am 2026-12-26:

> ## 12. Access to a run
>
> An operation that reads or changes a run on behalf of a caller MUST take the caller's identity in its request and check the membership itself, with the shared membership check. A router or another caller MUST NOT be the only guard. Operations that run only inside such an operation are exempt.

Ein Test dafür entsteht mit `TASK-118`.

## Unverändert

Status- und Fehlercodes der API, Fehlermeldungen.
