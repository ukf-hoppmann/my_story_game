# NEW-modal-konten — Mehrere Modal-Konten für Szenenbilder, Auswahl in der Oberfläche

## State

- Goal/Status: In `main` (Backend 0.9.6, Frontend 0.7.12), mit zwei nachgestellten Konten geprüft; wartet auf die Bestätigung des Owners. (2026-12-26)
- Next step: Owner trägt sein zweites Konto in `scene_image.secrets.toml` ein und probiert die Auswahl mit einem echten Bild aus. (2026-12-26)
- Open:
  - Mit echten Modal-Konten ist nichts getestet; das kostet Geld und braucht die Freigabe des Owners. (2026-12-26)
- Decided:
  - Konten samt Token stehen nur in der Datei auf dem Server, die Oberfläche wählt nur aus (Owner, 2026-12-26)
  - Fehlt das gewählte Konto, wird abgelehnt; kein automatischer Wechsel (Owner, 2026-12-26)
- References: STORY-012, TASK-041, Techdocs „Szenenbilder betreiben“ (Abschnitt Modal-Konten)

State confirmed after entry 2026-12-26 — Anlage und Umsetzung (ab8b37e5361b)

## 2026-12-26 — Anlage und Umsetzung

### Discussed

- Anlass: Der Owner möchte mehrere Modal-Konten verbinden und in der Oberfläche wählen, welches die Bilder rendert. Bisher gab es genau ein Konto: Adresse in `app.toml`, Token in `scene_image.secrets.toml`.
- Wo stehen die Tokens?
  - Datei auf dem Server (empfohlen): passt zu `llm-integration` §3 (Geheimnisse nur in der Infrastruktur, nie in Datenbank oder Anfragen). Nachteil: Ein neues Konto trägt man auf dem Server ein, nicht im Browser.
  - Eingabe in der Oberfläche: bequemer, aber Tokens lägen in der Datenbank und gingen durch den Browser; dafür wären eine Regeländerung und eine Verschlüsselung nötig.
- Was passiert, wenn das gewählte Konto fehlt?
  - Ablehnen mit Meldung (empfohlen): Es entstehen nie Kosten auf einem Konto, das niemand gewählt hat.
  - Auf das erste Konto ausweichen: Bilder laufen weiter, aber unbemerkt über das falsche Konto.
- Geltung: für alle Spiele ab dem nächsten Bild. Das Konto gehört zum gespeicherten Plan des Bildes, damit ein Wechsel kein Bild in Arbeit trifft.

### Decided

- Plan mit Datei, Auswahl in der Oberfläche und ohne automatischen Wechsel (Owner: „Kontoauswahl umsetzen“).
- Das bisherige `[modal]` bleibt gültig und erscheint als „Standard“; ohne Auswahl gilt es, sonst das erste Konto der Datei.

### Open

- Test mit echten Konten. Voraussetzung: In jedem Konto läuft der Bilddienst mit den Modellen und LoRAs aus dem Bildkatalog.
