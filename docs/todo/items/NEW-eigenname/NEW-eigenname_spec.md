# NEW-eigenname — Spezifikation

Freigegeben durch den Owner am 2026-12-26. Befund und verworfene Wege stehen in
den Notizen von `TASK-104` (Eintrag „Doppelte Figur im zweiten Testspiel“).

## Name durch einen Zug

- Das Modell nennt den Eigennamen am Update der vorhandenen Figur, im Feld
  `new_name` direkt nach `handle`. Bei neuen Einträgen und am Spielstart gibt es
  das Feld nicht, dort ist die Bezeichnung schon der Name.
- Geprüft wird in dieser Reihenfolge, ohne Modell:

| Vorgeschlagener Name | Folge |
|---|---|
| leer oder schon Bezeichnung oder Alias der Figur | nichts, keine Meldung |
| kein Eigenname: Fürwort, Platzhalter, Spielrolle, beginnt mit Artikel oder klein, länger als 100 Zeichen | nicht gespeichert, im Log als `unusable_name` |
| gehört schon einer anderen aktiven Figur oder Kreatur, oder derselbe Name für zwei Figuren im selben Zug | ebenso |
| am Gegenstand, Ort oder an einer Fraktion | ebenso |
| Name der Figur steht schon fest, oder es ist eine Kreatur | wird Alias |
| sonst | wird Bezeichnung, die alte wird erster Alias, der Name steht damit fest |

- Der Name steht fest, wenn ein Zug ihn gegeben hat oder der Nutzer ihn gesetzt
  hat, beim Spielstart oder in der Welt-Ansicht. Gespeichert als `name_settled`
  im Steckbrief-Feld der Datenbank, deshalb keine Migration. In vorhandenen
  Spielen steht noch kein Name fest.
- Die Domain lehnt jede andere Änderung der Bezeichnung durch einen Zug ab.

## Wiedererkennen

Namen und Aliase aus den Updates eines Zugs zählen beim Vergleich neuer Einträge
mit, für jede Art. Die Regeln für Gegenstände (Besitz) bleiben.

## Ändern durch den Nutzer

- Welt-Ansicht, „Figur bearbeiten“: zwei neue Felder, Name und weitere Namen
  (einer je Zeile). Wird der Name geändert, schlägt das Formular den alten als
  weiteren Namen vor; er lässt sich entfernen.
- API: `PATCH /runs/{run_id}/characters/{entity_id}` bekommt `name` und
  `aliases`, beide freiwillig; fehlen sie, bleibt der Wert. Höchstens 100 Zeichen
  je Name und 30 Aliase. Doppelte Aliase und der Name selbst fallen weg.
- Ein geänderter Name steht damit fest. Nur Aliase oder den Steckbrief zu ändern
  legt den Namen nicht fest.
- Beim Zurückspulen bleiben Name und Aliase einer bearbeiteten Figur, wie
  Steckbrief und Beschreibung.

## Grenzen

- Vorhandene Dubletten werden nicht zusammengeführt.
- Bei getrennten Extraktions-Aufrufen wird ein Fakt oder eine Beziehung, die eine
  vorhandene Figur mit dem gerade erst genannten Namen statt mit ihrem Handle
  anspricht, in diesem Zug verworfen und steht im Log. Das folgt aus
  `llm-integration` §6: Vorhandenes wird nur über Handles angesprochen.
- Nennt das Modell den Namen weder in `new_name` noch in `aliases` oder
  `same_as`, entsteht weiter eine zweite Figur.
- Ein Zug kann eine Figur, deren Name nicht feststeht, einmal auf einen
  Spitznamen umbenennen; der Nutzer kann das berichtigen.
- Im Startdialog ist der Name einer vorgeschlagenen Figur nicht änderbar.
- Geänderte Prompts wirken erst mit leerer Datenbank oder nach dem Zurücksetzen.
