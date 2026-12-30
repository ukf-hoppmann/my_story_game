# TASK-096 — Wissen einer Figur vergessen

## State

- Goal/Status: Eine Figur kann Wissen vergessen; geplant, wartet auf Freigabe. (2026-12-30)
- Next step: Owner gibt Plan und zwei Regeltexte frei, danach Umsetzung. (2026-12-30)
- Open:
  - Freigabe von Plan und Regeltexten (2026-12-30)
  - Vorschlag: erneutes Lernen macht den alten Eintrag ab dem neuen Zug wieder gültig (2026-12-30)
  - Vorschlag: Sichtbarkeit eines Geheimnisses wird nach dem Vergessen neu berechnet (2026-12-30)
- Decided:
  - Das Vergessen liegt vollständig hier, `TASK-049` legt Wissen nur an (Owner, 2026-12-26)
- References: Spec TASK-096_spec.md; TASK-049, TASK-080, STORY-022

State confirmed after entry 2026-12-30 — Planung (d5817dc39c24)

## 2026-12-30 — Planung

### Discussed

- Codebefund: `forgotten_at` gibt es in Domäne, Datenbank, API und Welt-Ansicht, nichts setzt es. `active_knowledge` beachtet es nicht; `DeriveFactVisibility` bekommt schon nur, wer den Fakt noch kennt. Je Figur und Fakt ist ein Eintrag erlaubt (Domäne und Primärschlüssel).
- Wann gilt etwas als vergessen? Möglich: nach einer Zahl von Zügen oder nur, wenn die Erzählung es zeigt. Empfehlung: nur die Erzählung. Von selbst zu vergessen würde Figuren Wichtiges nehmen; gegen zu viele Fakten hilft schon die Auswahl.
- Erneutes Lernen: (a) derselbe Eintrag gilt ab dem neuen Zug wieder; keine Migration, aber die frühere Zeitspanne fehlt in der Welt-Ansicht. (b) mehrere Einträge je Figur und Fakt; volle Geschichte, braucht aber Migration und Änderungen an der Oberfläche. Empfehlung: (a), der Fall ist selten.
- Sichtbarkeit eines Geheimnisses: neu berechnen oder stehen lassen. Neu berechnen folgt der Regel aus `TASK-049` (abgeleitet aus denen, die es wissen); dafür kann ein Geheimnis, das der Spieler schon gelesen hat, wieder als `director_only` gelten. Empfehlung: neu berechnen, die Oberfläche filtert nicht danach.
- Wissende im Weltausschnitt der Extraktion: Ohne sie müsste das Modell raten, wer etwas vergessen kann. Kosten: etwas längerer Prompt. Empfehlung: zeigen.

### Open

- Siehe Kopf.
