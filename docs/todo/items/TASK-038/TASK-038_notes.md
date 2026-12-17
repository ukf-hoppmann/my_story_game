# TASK-038 — WorldState (Figurenaussehen, Ort) in den Szenenbild-Prompt aufnehmen

## State

- Goal/Status: Konzept abgestimmt, Spec aktuell, noch nicht geplant oder umgesetzt.
- Next step: Implementierungsplan vorlegen und freigeben lassen.
- Open:
  - Obergrenze der Figuren und Umgang mit fehlendem Aussehen (2026-12-17)
  - Ob zusätzlich Tageszeit, Genre/Ton oder Nebenfiguren aufgenommen werden (2026-12-17)
- Decided:
  - Der Bildprompt bekommt zusätzlich die aktuell wichtigen Figuren aus dem WorldState (2026-12-17)
  - Die Geschichte hat Vorrang: bei Widerspruch gewinnt der Zugtext (2026-12-17)
  - Auswahl nur anwesender Figuren, vorhandene Auflösung aus der Kontextauswahl wiederverwenden (2026-12-17)
- References: Spec TASK-038_spec.md; STORY-012; TASK-025; TASK-040

State confirmed after entry 2026-12-17 — Figuren und Vorrang der Geschichte (cc199d107a24)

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
