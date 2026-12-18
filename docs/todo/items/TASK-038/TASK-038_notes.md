# TASK-038 — WorldState (Figurenaussehen, Ort) in den Szenenbild-Prompt aufnehmen

## State

- Goal/Status: Umgesetzt (Backend), getestet und vom Eigentümer bestätigt; abgeschlossen (2026-12-18). Kein Lauf mit echtem LLM.
- Next step: Mit einer echten Geschichte prüfen, ob die Figurenbeschreibungen Aussehen und Alter enthalten; bei Bedarf Extraktion anpassen (mit `TASK-041` möglich).
- Open:
  - Gesteuerte Figur ohne Namensnennung (Ich-/Du-Perspektive) wird noch nicht automatisch aufgenommen (2026-12-17)
  - Ob Tageszeit, Genre/Ton oder Nebenfiguren ohne Entität zusätzlich ins Bild sollen (2026-12-17)
  - Obergrenze 6 Figuren ist fest im Code, nicht konfigurierbar (2026-12-17)
- Decided:
  - Der Bildprompt bekommt zusätzlich die aktuell wichtigen Figuren aus dem WorldState (2026-12-17)
  - Die Geschichte hat Vorrang: bei Widerspruch gewinnt der Zugtext, im Abschnitt `[world]` selbst und im Systemprompt verankert (2026-12-17)
  - Auswahl über Namen und Aliase in den Zügen, jüngster Zug zuerst, höchstens 6; Auflösung aus der Kontextauswahl wiederverwendet (2026-12-17)
  - Kein Wissen, keine Ziele, keine Regeln, keine versteckten Fakten im Bildprompt (2026-12-17)
- References: Spec TASK-038_spec.md; STORY-012; TASK-025; TASK-040

State confirmed after entry 2026-12-18 — Bestätigung (748cebeb1dfa)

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

## 2026-12-18 — Bestätigung

### Discussed

- Im Code geprüft: Leaf `SelectSceneImageWorld`, `SceneImageJob.world`, Abschnitt `[world]` im Wire, Doku in `operations/szenenbilder.md`; 9 Tests in `test_select_scene_image_world.py` grün, Backend-Suite 1114 Tests grün.

### Decided

- Task vom Eigentümer bestätigt, abgeschlossen. Die offenen Punkte im Kopf bleiben als Hinweise für spätere Arbeit stehen.
