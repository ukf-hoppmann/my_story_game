# TASK-129 — Mehrere Modal-Konten für Szenenbilder, Auswahl in der Oberfläche

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt; in `main`. (2026-12-30)
- Next step: Keiner. (2026-12-30)
- Open:
  - Mit echten Modal-Konten ist nichts getestet; das kostet Geld und braucht die Freigabe des Owners. (2026-12-26)
- Decided:
  - Ausnahme für Bildkonten in `llm-integration` §3 (Owner, 2026-12-30)
  - Abschluss bestätigt, Kriterium 5 angepasst (Owner, 2026-12-30)
  - Konten lassen sich auch in der Oberfläche anlegen und ändern, Adresse und Token liegen dann verschlüsselt in der Datenbank; ersetzt „nur in der Datei“ (Owner, 2026-12-30)
  - Fehlt das gewählte Konto, wird abgelehnt; kein automatischer Wechsel (Owner, 2026-12-26)
- References: STORY-012, TASK-041, Techdocs „Szenenbilder betreiben“ (Abschnitt Modal-Konten)

State confirmed after entry 2026-12-30 — Regel ergänzt (bae6c382da80)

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

## 2026-12-30 — Konten in der Oberfläche anlegen

### Discussed

- Wunsch des Owners: Konto mit Name und Schlüssel in der Oberfläche anlegen und ändern, und prüfen, ob die Zugangsdaten stimmen. Widerspricht der Entscheidung vom 2026-12-26 und dem Abschlusskriterium 5.
- Ablage: verschlüsselt in der Datenbank (empfohlen) oder Schreiben in die Secrets-Datei (bräuchte beschreibbare `configs`, Tokens unverschlüsselt).

### Decided

- Verschlüsselt in der Datenbank, Schlüssel aus `STORY_GAME_SECRET_KEY`; Konten der Datei bleiben, nur lesbar (Owner: „Plan so umsetzen“).

### Open

- Abschlusskriterium 5 passt nicht mehr; Änderung braucht die Zustimmung des Owners.
- Ob die Prüfung bei Modal den Bilddienst startet und Kosten auslöst, ist ungeklärt (Doku nicht erreichbar, kein echtes Konto getestet).
- Löschen von Konten gibt es nicht.

## 2026-12-30 — Bestätigt

### Discussed

- Alle Kriterien am Code und mit den Tests geprüft. Erfüllt; nur der Text von Kriterium 5 stammte noch aus der Zeit, als Konten nur in der Datei standen.
- Beim Prüfen aufgefallen: Key und Secret gehen beim Anlegen durch eine Anfrage der Application, `llm-integration` §3 verbietet das. Vorschlag: Ausnahme nur für das Anlegen und Ändern eines Bildkontos durch einen Admin, gespeichert nur verschlüsselt.

### Decided

- Kriterium 5 lautet jetzt: nur verschlüsselt in der Datenbank, nie zurück an den Browser. Die Aufgabe ist abgeschlossen (Owner).

### Open

- Ausnahme in `llm-integration` §3.
- Test mit echtem Modal-Konto; kann Kosten verursachen.

## 2026-12-30 — Regel ergänzt

### Decided

- `llm-integration` §3 erlaubt Zugangsdaten in der Anfrage nur, wenn ein Admin ein Bildkonto anlegt oder ändert; gespeichert nur verschlüsselt, nie zurückgegeben (Owner).

### Open

- Test mit echtem Modal-Konto; kann Kosten verursachen.
