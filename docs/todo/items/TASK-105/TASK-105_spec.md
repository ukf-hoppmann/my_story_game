# TASK-105 — Spezifikation: Steckbrief als eigene Felder

Freigegeben durch den Owner am 2026-12-25. Das Füllen durch Spielstart und Züge steht in
[TASK-106_spec.md](../TASK-106/TASK-106_spec.md).

## Felder

> Geändert durch `NEW-steckbrief-auswahl` (2026-12-26): Geschlecht ist eine
> Auswahl, „Rolle und Herkunft“ heißt „Hintergrund“.
> Einzelheiten in der Spezifikation dort.

Nur Figuren (`character`) haben einen Steckbrief. Alle Felder sind freiwillig,
kurzer freier Text, höchstens 300 Zeichen, keine Zahlenwerte.

| Feld | Name im Code | Beispiel |
|---|---|---|
| Alter | `age` | „Mitte 30“, „uralt, wirkt wie 40“ |
| Geschlecht | `gender` | „weiblich“ |
| Aussehen | `appearance` | „rotes Haar, Narbe am Kinn“ |
| Rolle und Herkunft | `background` | „Schmiedin aus dem Norden“ |
| Charakterzüge | `traits` | „stur, hilfsbereit“ |
| Fähigkeiten | `abilities` | „liest alte Schriften“ |

Die freie Beschreibung einer Figur bleibt als Text des Nutzers. Andere Arten
(Orte, Gegenstände, Kreaturen, Gruppen) behalten nur die Beschreibung.

## Verhalten

1. **Leer und ausgefüllt:** Ein leeres Feld darf ein Zug einmal füllen. Ein
   ausgefülltes Feld ändert kein Zug. Der Nutzer darf jedes Feld jederzeit
   ändern oder leeren; ein geleertes Feld gilt wieder als leer.
2. **Erzählung, Extraktion, Szenenbild:** Ausgefüllte Felder stehen mit ihrem
   Namen in der Zeile der Figur, leere fehlen. Der Erzähl-Prompt sagt, dass der
   Steckbrief feststeht und nicht aufgezählt wird. Das Szenenbild bekommt Alter,
   Geschlecht und Aussehen.
3. **Welt-Ansicht:** Sie zeigt den Steckbrief einer Figur. Der Nutzer ändert ihn
   dort zusammen mit der Beschreibung. Das schreibt eine neue Revision ohne Zug.
   Läuft gerade ein Zug, ist das Ändern gesperrt.
4. **Zurückspulen:** Hat der Nutzer eine Figur bearbeitet, bleiben ihr
   Steckbrief und ihre Beschreibung beim Zurückspulen erhalten. Sonst wäre eine
   Korrektur weg, sobald er den letzten Zug neu erzählen lässt. Von einem Zug
   Ausgefülltes wird mit dem Zug zurückgenommen.
5. **Vorhandene Spiele:** Sie bleiben spielbar und starten mit leerem Steckbrief.

## Regeltexte (freigegeben)

`persistence` Regel 3, nach dem Satz zum Zurückspulen:

> The profile and description of a character the user has edited stay as they
> are now, for every such character that exists in the target revision. A user
> edit of a character writes a new revision without a turn, guarded by the
> base-revision check; it is rejected while an input is `pending`.

## Grenzen

- Kein Zug ändert Charakterzüge oder Fähigkeiten; langsame Entwicklung ist
  `TASK-107`. Neu Gelerntes bleibt bis dahin ein anhaltender Zustand.
- Keine Zusatzfelder je Genre, keine Sprechweise.
- Keine Altersvorgabe für romantische Inhalte; das ist `TASK-080`.
- Verhältnisse zwischen Figuren bleiben Beziehungen.

## Prüfung

- Steckbrief speichern, laden, beim Spielstart aus der Vorlage kopieren.
- Ein Zug auf ein ausgefülltes Feld ändert nichts.
- Ändern in der Welt-Ansicht, gesperrt bei laufendem Zug, Konflikt bei
  veralteter Revision, fremdes Spiel wird abgewiesen.
- Zurückspulen mit und ohne Bearbeitung durch den Nutzer.
