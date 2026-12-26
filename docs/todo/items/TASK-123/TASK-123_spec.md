# TASK-123 — Spec: Gemeinsame Verlaufsliste

## Verhalten

- Prompts, Modelle und Bildeinstellungen zeigen ihren Verlauf wie bisher; Aussehen und Texte sind unverändert.
- Während des Ladens erscheint der Ladehinweis, bei einem Fehler die Fehlermeldung.
- Je Version: Herkunft (nur, wenn die Version eine hat), Datum mit Uhrzeit, Bearbeiter (ohne Bearbeiter „System“), Kennzeichen „aktuell“ bei der aktiven Version, darunter die Textzeile.
- Textzeile: Prompttext; Modell mit Optionen; Bildmodell mit Anzahl LoRAs.

## Aufbau

- Eine Komponente `VersionHistory` unter `components/` zeigt Ladezustand, Fehler und Versionen. Sie kennt keine Abfrage und keine Ansicht.
- Die drei Stellen geben ihre Daten und die Textzeile je Version hinein.
- Das Datum kommt aus `utils/formatDateTime.ts`.
- Nicht Teil: weitere Änderungen an den Einstellungen (z. B. „Wiederherstellen“), die Kopie von `formatDateTime` in `GameSettings.tsx` (`TASK-117`).
