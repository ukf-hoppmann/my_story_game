# TASK-038 — WorldState (Figurenaussehen, Ort) in den Szenenbild-Prompt aufnehmen

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-21 bestätigt; Backend umgesetzt und getestet, kein Lauf mit echtem LLM. (2026-12-25)
- Next step: Keiner; feste Felder für Aussehen und Alter plant `TASK-105`, den Lauf mit echtem LLM `TASK-041`. (2026-12-25)
- Open:
  - Gesteuerte Figur ohne Namensnennung (Ich-/Du-Perspektive) wird weiterhin nicht automatisch aufgenommen (2026-12-17)
  - Ob Tageszeit, Genre/Ton oder Nebenfiguren ohne Entität zusätzlich in `[world]` sollen; der Bildstil des Genres kommt inzwischen über `image_style` in den Systemprompt (`TASK-067`) (2026-12-25)
  - Obergrenze 6 Figuren ist fest im Code, nicht konfigurierbar (2026-12-17)
- Decided:
  - Der Bildprompt bekommt zusätzlich die aktuell wichtigen Figuren und den Schauplatz aus dem WorldState (2026-12-17)
  - Die Geschichte hat Vorrang: bei Widerspruch gewinnt der Zugtext, im Abschnitt `[world]` selbst und im Systemprompt verankert (2026-12-17)
  - Auswahl über Namen und Aliase in den Zügen, jüngster Zug zuerst, höchstens 6; Auflösung aus der Kontextauswahl wiederverwendet (2026-12-17)
  - Nur aktive Einträge zählen (`TASK-093`); bei einem Bild zu einem früheren Abschnitt gilt der Weltzustand dieses Zugs (2026-12-25)
  - Kein Wissen, keine Ziele, keine Regeln, keine versteckten Fakten im Bildprompt (2026-12-17)
- References: Spec TASK-038_spec.md; STORY-012; TASK-041; TASK-067; TASK-093; TASK-105; `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (70698bce0801)

## 2026-12-17 — Figuren und Vorrang der Geschichte

### Discussed

- Heute fließen nur Sprache und die letzten Züge (Spielereingabe, Erzählung)
  in den Bildprompt, keine Figurendaten. Dadurch sieht dieselbe Figur auf
  verschiedenen Bildern anders aus.
- Der WorldState kennt je Figur Label, Beschreibung, Zustände, Aliase und
  Besitz-Links. Alter und Aussehen sind keine eigenen Felder, sondern stehen
  nur, soweit die Extraktion sie in die Beschreibung geschrieben hat.
- Die Kontextauswahl eines Storyzugs (Namenserkennung im Text, Szenenort)
  lässt sich für „wer ist gerade in der Szene“ wiederverwenden.
- Risiko: Der WorldState kann dem Text widersprechen (Hemd abgelegt, im
  WorldState noch vorhanden).

### Decided

- Figuren mit Aussehen, Alter, Zuständen und Besitz werden als eigener
  Abschnitt zusätzlich zu den Zügen übergeben, nur die in der Szene
  relevanten.
- Die Geschichte hat Vorrang vor dem WorldState; der Systemprompt sagt das
  ausdrücklich.

### Open

- Obergrenze der Figuren; Umgang mit fehlendem Aussehen.
- Weitere Informationen (Tageszeit, Genre/Ton, Nebenfiguren).

## 2026-12-17 — Umsetzung

### Discussed

- Der gespeicherte Systemprompt einer bestehenden Datenbank wird beim Start nicht
  überschrieben; die Anpassung der ausgelieferten TOML wirkt dort erst nach
  einem Zurücksetzen. Deshalb steht die Vorrang-Regel zusätzlich im Abschnitt
  `[world]` des Aufrufs (Code, nicht editierbar).
- `WorldState.inventory` verlangt einen Akteur; Kreaturen ohne Akteursprofil
  haben daher keine Gegenstände.

### Decided

- Umgesetzt als Leaf `SelectSceneImageWorld`, Vertragstypen im LLM-Scope,
  `SceneImageJob.world`, Abschnitt `[world]` im Wire; Status
  `Awaiting confirmation`.

### Open

- Gesteuerte Figur ohne Namensnennung, weitere Informationen und die Obergrenze
  bleiben offen (siehe Kopf).

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf wartete noch auf Bestätigung.
- Seitdem geändert: Bilder entstehen zu jedem Abschnitt (318e32a), nicht aktive Einträge bleiben außen vor (232cfba), und auch die Aufgabe für Stichwort-Modelle kennt `[world]` (61d7576).
- Die Beschreibung einer Figur bleibt seit `TASK-101` stehen; ob sie Aussehen und Alter enthält, hängt weiter von der Extraktion ab.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
