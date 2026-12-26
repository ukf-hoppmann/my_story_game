# NEW-steckbrief-auswahl — Spezifikation

Freigegeben durch den Owner am 2026-12-26. Baut auf
[TASK-105_spec.md](../TASK-105/TASK-105_spec.md) (Felder) und
[TASK-106_spec.md](../TASK-106/TASK-106_spec.md) (Füllen) auf und ändert nur,
was hier steht.

## Geschlecht

- Auswahl statt Text: männlich, weiblich, divers oder nicht festgelegt.
- Im Code `Gender` mit `male`, `female`, `diverse`; leer ist `None`, in der API
  ein leerer Text wie bei den anderen Feldern.
- Das Modell antwortet mit „männlich“, „weiblich“, „divers“ oder null. Das
  Antwortschema lässt nichts anderes zu. Ein Fürwort im Text genügt: „er“ ist
  männlich, „sie“ ist weiblich; divers nur, wenn die Erzählung es sagt.
- Erzählung, Extraktion und Szenenbild lesen das deutsche Wort.
- Vorhandene Spiele: Die deutschen Wörter und die neuen Werte werden beim Laden
  erkannt, Groß- und Kleinschreibung zählt nicht. Alles andere gilt als leer.
  Keine Migration.

## Alter

Bleibt Freitext, höchstens 300 Zeichen.

## Hintergrund (bisher „Rolle und Herkunft“)

- Ein Name an allen Stellen: „Hintergrund“, gemeint sind Beruf und Herkunft.
- Die Zeile einer Figur nennt dem Modell nicht mehr `Rolle: player` oder
  `Rolle: neutral`. Die Spielerfigur steht dort als „Spielerfigur“, alle anderen
  ohne Angabe.
- Die Freigabe behandelt eine reine Spielrolle („player“, „Spielerfigur“, „NPC“,
  „neutral“ und Ähnliches) im Hintergrund wie einen Platzhalter: nicht
  gespeichert, im Log als bereinigt. Schon Gespeichertes bleibt, bis der Nutzer
  es ändert.

## Charakterzüge (bisher „Eigenschaften“)

- Ein Name an allen Stellen: „Charakterzüge“.
- Der Extraktions-Prompt nennt Beispiele für bleibende Züge und Gegenbeispiele
  für Stimmungen und verlangt im Zweifel null. In allen sechs Dateien gleich.
- Kein fester Filter für Stimmungen.

## Hinweis im Formular

„Alles ist freiwillig. Was du einträgst, gilt für die weitere Geschichte und wird
nicht überschrieben.“

## Grenzen

- Keine Altersgrenze und keine Altersstufe; das ist `TASK-080`.
- Geänderte Prompts wirken erst mit leerer Datenbank oder nach dem Zurücksetzen
  der Prompts.
