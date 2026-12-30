# TASK-096 — Wissen einer Figur vergessen

## State

- Goal/Status: Neu ausgerichtet: Unwichtig Gewordenes soll wieder verschwinden, nicht nur Vergessen durch die Handlung. Der bisherige Plan ist nicht freigegeben. (2026-12-30)
- Next step: Owner entscheidet über das Aufräumen; danach Ziel, Kriterien und Spec anpassen. (2026-12-30)
- Open:
  - Vorschlag: regelmäßiges Aufräumen per Modellaufruf im Takt der Zusammenfassung, mit festen Schutzregeln (2026-12-30)
  - Ob Vergessen durch die Handlung (bisherige Spec) mitkommt oder ein eigener Task wird (2026-12-30)
- Decided:
  - Gemeint ist: Fakten, Geheimnisse, Wissen und Gegenstände sollen wieder weggehen, damit sich nicht alles ansammelt (Owner, 2026-12-30)
  - Das Vergessen liegt vollständig hier, `TASK-049` legt Wissen nur an (Owner, 2026-12-26)
- References: Spec TASK-096_spec.md; TASK-049, TASK-080, STORY-022

State confirmed after entry 2026-12-30 — Gemeint ist Aufräumen, nicht ein Vergessenszauber (c13079f92cc4)

## 2026-12-30 — Planung

### Discussed

- Codebefund: `forgotten_at` gibt es in Domäne, Datenbank, API und Welt-Ansicht, nichts setzt es. `active_knowledge` beachtet es nicht; `DeriveFactVisibility` bekommt schon nur, wer den Fakt noch kennt. Je Figur und Fakt ist ein Eintrag erlaubt (Domäne und Primärschlüssel).
- Wann gilt etwas als vergessen? Möglich: nach einer Zahl von Zügen oder nur, wenn die Erzählung es zeigt. Empfehlung: nur die Erzählung. Von selbst zu vergessen würde Figuren Wichtiges nehmen; gegen zu viele Fakten hilft schon die Auswahl.
- Erneutes Lernen: (a) derselbe Eintrag gilt ab dem neuen Zug wieder; keine Migration, aber die frühere Zeitspanne fehlt in der Welt-Ansicht. (b) mehrere Einträge je Figur und Fakt; volle Geschichte, braucht aber Migration und Änderungen an der Oberfläche. Empfehlung: (a), der Fall ist selten.
- Sichtbarkeit eines Geheimnisses: neu berechnen oder stehen lassen. Neu berechnen folgt der Regel aus `TASK-049` (abgeleitet aus denen, die es wissen); dafür kann ein Geheimnis, das der Spieler schon gelesen hat, wieder als `director_only` gelten. Empfehlung: neu berechnen, die Oberfläche filtert nicht danach.
- Wissende im Weltausschnitt der Extraktion: Ohne sie müsste das Modell raten, wer etwas vergessen kann. Kosten: etwas längerer Prompt. Empfehlung: zeigen.

### Open

- Siehe Kopf.

## 2026-12-30 — Gemeint ist Aufräumen, nicht ein Vergessenszauber

### Discussed

- Owner: Fakten sollen nicht dauerhaft gespeichert bleiben, auch Geheimnisse, Wissen und Gegenstände müssen irgendwann wieder weggehen; sonst sammelt sich alles an. Der bisherige Aufbau taugt zusätzlich für Vergessen durch einen Zauber.
- Codebefund: Weg gehen heute momentane Fakten (nie gespeichert), Szenen-Fakten und herrenlose Gegenstände beim Szenenwechsel, Verbrauchtes und Widerlegtes. Dauerhafte Fakten bleiben, bis die Erzählung sie widerlegt; Gegenstände im Besitz bleiben ebenso. Wissen verschwindet mit seinem Fakt aus den Prompts (`active_knowledge`).
- Folge: `ApplySelectionBudget` behält bei mehr als 20 passenden Fakten die ersten der Liste, also die ältesten. Neue Fakten fallen dann aus dem Story-Prompt.
- Möglichkeiten: (a) feste Frist nach Zügen; einfach und ohne Modell, trifft aber auch Wichtiges wie ein lange ruhendes Geheimnis. (b) Das Modell prüft im Takt der Zusammenfassung die älteren Einträge und nennt, was erledigt oder bedeutungslos ist; trifft gezielter, kostet alle x Züge einen Aufruf und kann sich irren. (c) alte Fakten verdichten; verliert Einzelheiten und ist aufwendig. Empfehlung: (b) mit festen Schutzregeln (Neues bleibt, begrenzte Zahl je Durchgang, nichts wird gelöscht, nur als nicht mehr aktiv markiert).
- (b) ist das am 2026-12-21 zurückgestellte „Ausmisten per Modellaufruf“ (`STORY-022`).

### Open

- Siehe Kopf.
