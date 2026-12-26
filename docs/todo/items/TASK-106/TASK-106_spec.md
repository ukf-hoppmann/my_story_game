# TASK-106 — Spezifikation: Steckbrief füllen

Freigegeben durch den Owner am 2026-12-25. Felder und Grundregeln stehen in
[TASK-105_spec.md](../TASK-105/TASK-105_spec.md).

## Verhalten

> Geändert durch `NEW-steckbrief-auswahl` (2026-12-26): Das Modell wählt das
> Geschlecht aus einer Liste; eine reine Spielrolle gilt nicht als Hintergrund.
> Einzelheiten in der Spezifikation dort.

1. **Eigene Figur im Startdialog:** Der Schritt „Figur“ bekommt einen
   ausklappbaren, freiwilligen Steckbrief. Er geht in die Eröffnung ein. Beim
   Abgleich mit der erzeugten Welt gewinnt jedes Feld, das der Nutzer ausgefüllt
   hat. Im Regie-Modus füllt der Nutzer den Steckbrief erst im Vorschlag aus.
2. **Vorschlag vor dem Start:** Zu jeder Figur sind Steckbrief und Beschreibung
   sichtbar und änderbar. Vorausgefüllt ist, was die Eröffnung nennt.
3. **Zug:** Eine neue Figur bekommt, was die Erzählung nennt. Für vorhandene
   Figuren füllt ein Zug nur leere Felder. Schlägt das Modell eine vorhandene
   Figur noch einmal als neu vor, gilt für ihre Angaben dasselbe.
4. **Nichts erfinden:** Das Modell trägt nur ein, was der Text nennt. Beim
   Geschlecht reicht ein Fürwort im Text. Kein zusätzlicher Modellaufruf.
5. **Feste Regeln der Freigabe:** Platzhalter wie „unbekannt“ oder „keine
   Angabe“ gelten als leer. Zu lange Werte werden nicht übernommen. Kürzel im
   Text werden zum Namen. Alles, was nicht übernommen wird, steht als bereinigt
   im Log.
6. **Beschreibung:** Eine Beschreibung, die das Modell für eine Figur
   vorschlägt, wird nicht gespeichert. Das verhindert Momentaufnahmen vom
   Spielstart, die sonst das ganze Spiel stehen bleiben.

## Regeltexte (freigegeben)

`story-turn` Regel 4, nach „A turn never changes the description of an existing
entity; it adds or ends single conditions.“:

> A turn MAY fill an empty field of a character's profile with what the
> narration states; it never changes a filled one. The description of a
> character comes only from the user; one that an extraction proposes for a
> character is not stored.

`llm-integration` §6a, neuer Punkt:

> A candidate character MAY carry a profile (age, gender, appearance,
> background, traits, abilities). Extraction fills only what the narration
> states and leaves the rest empty; it MUST NOT invent a value.

`llm-integration` §6a-2, neuer Punkt:

> In all three cases a profile field the seed fills replaces the extracted one;
> an empty field of the seed keeps it.

`llm-integration` §6b, Ergänzung des Satzes „it MAY only select and role-assign
among what the cached proposal already contains“:

> , except that the caller MAY edit the description and the profile of a
> character in it.

## Grenzen

- Kein Knopf „Fehlendes vorschlagen“. Er wäre ein eigener Modellaufruf und kann
  später dazukommen, wenn zu viele Felder leer bleiben.
- Keine Pflichtfelder, auch nicht das Alter.

## Prüfung

- Startdialog: Steckbrief geht in die Eröffnung und gewinnt beim Abgleich.
- Bestätigung: geänderte Angaben landen im Spiel, ohne Änderung bleibt alles.
- Zug: neue Figur mit und ohne Angaben, leeres Feld gefüllt, ausgefülltes Feld
  unverändert, Platzhalter und zu lange Werte verworfen, Umleitung auf eine
  vorhandene Figur.
- Geteilte und gemeinsame Extraktion; Prompts in allen sechs Dateien gleich.
