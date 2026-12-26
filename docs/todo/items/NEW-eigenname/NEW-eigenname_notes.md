# NEW-eigenname — Figur bekommt ihren Eigennamen, statt doppelt angelegt zu werden

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.9.2, Frontend 0.7.6). Mit echtem Modell nicht geprüft. (2026-12-26)
- Next step: Im nächsten Spiel ansehen, ob das Modell `new_name` füllt (`TASK-104`). (2026-12-26)
- Open:
  - Füllt Gemma 4 E4B `new_name` am Update der vorhandenen Figur, und nennt es dort nur Eigennamen? Zeigt erst ein Spiel (2026-12-26)
  - Bei getrennten Aufrufen: Sprechen Beziehungen und Fakten eine gerade benannte Figur mit dem neuen Namen an, fallen sie weg. Eine Ausnahme bräuchte eine Regeländerung in `llm-integration` §6; Empfehlung: erst beobachten (2026-12-26)
- Decided:
  - Task abgeschlossen (Owner, 2026-12-26)
  - Merge nach `main` und Versionen setzen (Owner, 2026-12-26)
  - Alle drei Schritte umsetzen, dazu der Satz in `story-turn` Regel 4 (Owner, 2026-12-26)
  - `persistence` Regel 3: Beim Zurückspulen bleiben auch Name und Aliase einer bearbeiteten Figur (Owner, 2026-12-26)
- References: Spec NEW-eigenname_spec.md; STORY-024, TASK-104 (Befund), TASK-125, TASK-107, TASK-100, TASK-055

State confirmed after entry 2026-12-26 — Abgeschlossen (df90a844f50d)

## 2026-12-26 — Umsetzung

### Discussed

- Befund, Vorschläge N1 bis N4 und die verworfenen Wege stehen in `TASK-104`, Eintrag „Doppelte Figur im zweiten Testspiel“.

**Wo steht der Name im Antwortschema?**

| Option | Für | Gegen |
|---|---|---|
| Eigenes Feld `new_name` am Update (gewählt) | gibt es nur dort, wo es gebraucht wird; steht direkt nach dem Handle, also vor den Zuständen | ein Feld mehr im Schema |
| Feld im Steckbrief | ein Ort für alles Feste | der Steckbrief gilt auch am Spielstart und für neue Figuren, dort wäre der Name doppelt zur Bezeichnung |

**Woran erkennt das Backend, dass eine Figur ihren Namen schon hat?**

- Ein Kennzeichen `name_settled` neben dem Steckbrief. Gesetzt wird es durch einen Zug, der den Namen gibt, und durch den Nutzer. An der Bezeichnung selbst lässt es sich nicht zuverlässig ablesen.
- Folge: In vorhandenen Spielen steht noch kein Name fest. Ein Zug kann dort auch eine Figur einmal umbenennen, die schon einen richtigen Namen trägt. Der alte Name bleibt Alias, und der Nutzer kann es berichtigen.

**Getrennte Aufrufe**

- Der Owner spielt mit drei Aufrufen. Beziehungen und Fakten dürfen nur neue Figuren mit Namen ansprechen, vorhandene nur mit Handle.
- Im Zug mit der doppelten Figur haben beide Aufrufe die Figur immer mit Handle genannt (alle 2 Beziehungen und 10 Fakten des Zugs nutzten Handles). Deshalb keine Ausnahme von der Regel, nur ein offener Punkt.

**Geprüft**

- Backend, Tools und Frontend mit allen Tests, PostgreSQL 16. 16 absichtliche Fehler in Kopien; zwei blieben zuerst unentdeckt, dafür kamen Tests dazu.
- Die Form von Zug 11 mit der echten Freigabe: Aus Update mit `new_name` und neuer Figur wird eine einzige Figur mit dem neuen Namen und den alten Bezeichnungen als Aliasen.
- Der ganze Weg im Browser mit nachgestellten Modellantworten: Figur wird im Zug benannt, der Nutzer benennt sie um; 1280 und 390 px.
- Nicht geprüft: ein Lauf mit echtem Modell.

### Decided

- Siehe Kopf.

### Open

- Siehe Kopf.

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner hat den Task bestätigt, ohne dass ein Spiel mit echtem Modell gelaufen ist. Die beiden offenen Punkte aus dem Kopf zeigt erst so ein Spiel, sie stehen deshalb auch bei `TASK-104`.

### Decided

- Merge nach `main`, Backend 0.9.2 und Frontend 0.7.6 (Owner, 2026-12-26).
- Erledigt (Owner, 2026-12-26).

### Open

- Siehe Kopf.
