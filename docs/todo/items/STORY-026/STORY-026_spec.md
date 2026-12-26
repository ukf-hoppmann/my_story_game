# STORY-026 — Spezifikation: Ziele im Spiel

Das Verhalten hat der Owner am 2026-12-27 entschieden. Noch nicht freigegeben
sind die mit **Vorschlag** markierte Stelle und die Regeltexte am Ende. Gründe
und verworfene Wege stehen in den Notizen.

## Umfang

- Diese Story bringt die Hauptquest: ableiten, anzeigen, erzählen, beenden.
- Nebenquests sind nur vorbereitet: Das Datenmodell kennt sie, aber nichts legt
  sie an. Sie kommen erst, wenn die Hauptquest stabil läuft.
- Nur Ziele der Spielerfiguren, nie die von NPCs. Der Spieler legt keine an.

## Modell

- `Goal` behält Art (`main`, `side`), Titel, Beschreibung und Status.
- Neuer Status `abandoned` („aufgegeben“) neben offen, erledigt, gescheitert.
- `related_entity_ids` wird zu `owner_entity_ids`: die Figuren, denen das Ziel
  gehört (keine, eine oder mehrere, jede eine Spielerfigur). Bisher legt nichts
  Ziele an, es geht also nichts verloren. Gespeichert wird die Figur, nicht das
  Konto: Welches Konto sie steuert, steht in der Mitgliedschaft
  (`controlled_entity_ids`).
- Neu: `started_at` und `ended_at` als Zugnummer. Ohne `started_at` stammt das
  Ziel aus der Eröffnung. `ended_at` ist genau dann gesetzt, wenn das Ziel
  beendet ist; Ende vor dem ersten Zug zählt als Zug 1.
- Höchstens eine offene Hauptquest im Spiel.

## Spielstart

- Die Eröffnung liefert zusätzlich eine Hauptquest (Titel, Beschreibung),
  abgeleitet aus Prämisse, Genre und Eröffnung. Kein weiterer Modellaufruf.
- Es gibt immer eine, auch bei ruhigen Geschichten; dann ist sie offen
  formuliert, etwa „Gewinne ihr Vertrauen“. Fehlt sie in der Antwort trotzdem,
  gilt die Eröffnung, und der erste Zug leitet die Quest ab.
- Der letzte Schritt des Wizards zeigt sie; Titel und Beschreibung sind dort
  änderbar, leere Texte werden abgelehnt.
- Beim Bestätigen gehört sie allen Figuren, die dort als Spieler markiert sind,
  im Spieler-Modus und in der Regie gleich. Mehrere teilen sie sich. Ist in der
  Regie keine markiert, gehört sie niemandem und gilt für die Geschichte.
- Das Bestätigen darf Ziele nicht mehr verwerfen (`_apply_decisions`).

## Im Zug

- Ein eigener Aufruf prüft nach der Erzählung, ob sie die offene Hauptquest
  erledigt oder scheitern lässt. Er läuft neben der Extraktion mit deren Modell
  und bekommt nur die neue Erzählung und die Quest, nicht die Eingabe des
  Spielers und nicht die ganze Welt.
- Ein Ende braucht eine Belegstelle; ohne Beleg bleibt die Quest offen. Ob die
  Stelle wörtlich in der Erzählung steht, wird nur protokolliert. Fehlende
  Erwähnung beendet nichts. Titel und Beschreibung ändert der Aufruf nie.
- Ist danach keine Hauptquest offen, leitet ein weiterer Aufruf mit dem
  Story-Modell die nächste ab, aus Prämisse, Zusammenfassungen, letzten Zügen
  und neuer Erzählung. Das gilt auch, wenn der Spieler die alte aufgegeben hat.
- **Vorschlag:** Auch ein Spiel, das vor dieser Story begann, bekommt so mit
  seinem nächsten Zug eine Hauptquest. Bisher war es ausgenommen.
- Beides geht durch die gemeinsame Freigabe und wird mit dem Zug gespeichert.
- Scheitert ein Aufruf auch beim zweiten Versuch, bleibt der Zug gültig, und die
  Ziele bleiben, wie sie sind.
- Bei ausgeschalteter Weltverfolgung entfällt beides.

## Erzählung

- Offene Ziele stehen immer im Erzähl-Prompt, mit den Figuren, denen sie
  gehören. Beendete stehen nicht darin.
- Ein neuer Absatz in `story_generation`, in allen ausgelieferten Prompt-Dateien
  gleich: Die Quest gibt eine Richtung vor, keinen Zwang. Die Spielerfigur
  verfolgt sie nur auf Eingabe des Spielers. Der Text nennt sie nicht wie eine
  Aufgabenliste.
- Einer der Vorschläge zum Weiterspielen führt zur Hauptquest.

## Oberfläche

- Das Feld neben der Geschichte zeigt die offene Hauptquest.
- „Ziele“ in der Navigation öffnet eine Seite mit offenen und beendeten Zielen,
  je mit Zug von Beginn und Ende.
- Drei Aktionen je Ziel:
  - **Noch mal prüfen** (offen): Die KI prüft die Quest gegen alle Züge seit
    ihrem Beginn, höchstens die letzten 20. Die Seite zeigt das Ergebnis, auch
    wenn die Quest offen bleibt.
  - **Aufgeben** (offen).
  - **Wieder öffnen** (beendet), nur solange keine andere Hauptquest offen ist.
- Selbst als erledigt markieren kann der Spieler ein Ziel vorerst nicht.
- Jede Aktion, die etwas ändert, erzeugt einen neuen Stand ohne Zug, wie das
  Ändern einer Figur. Während ein Zug läuft, sind sie gesperrt.
- „Ab hier neu erzählen“ setzt auch die Ziele auf den Stand davor.

## Nicht enthalten

- Nebenquests erkennen, Ziele von NPCs, geheime Pläne, Fortschrittsbalken.
- Ein Spiel mit mehreren Spielern und eine eigene Hauptquest je Figur.

## Regeltexte zur Freigabe

Jede Regel wird zusammen mit dem Task eingetragen, der sie umsetzt.

`llm-integration` §5a, neuer Punkt:

> - A successful Story-initialization result MAY also contain one proposed main
>   quest (title and description), derived from the initial prompt, the
>   narrative configuration, and the opening prose. It becomes a canonical
>   `Goal` only through the confirmation (§6b). A missing main quest MUST NOT
>   fail the opening.

`llm-integration` §6b, Ausnahme im dritten Punkt ergänzt und neuer Punkt:

> … except that the caller MAY edit the description and the profile of a
> character in it and the title and description of its main quest.
>
> - Confirmation turns the proposed main quest into one open main `Goal` that
>   belongs to every character confirmed as player, or to no character when
>   there is none. The caller MUST NOT add a main quest the proposal does not
>   contain.

`llm-integration`, neuer Abschnitt §6d:

> ## 6d. Main quest on turns
>
> - Whether the narration ends the open main quest MUST be asked in a call of
>   its own, with its own port and prompt task and the model of turn Extraction.
>   It receives the narration and the open main quest, never the player's input
>   or the WorldState.
> - It MAY answer completed or failed with a quote from the narration. A missing
>   mention never ends a quest.
> - When no main quest is open after that check, a second call with the story
>   model derives the next one from the initial prompt, the summaries, the
>   recent turns, and the new narration.
> - Both answers are candidates (§6) and enter canonical state only through the
>   shared approval (scope `story-turn`, rule 4).
> - While world tracking is disabled (§6c), neither call runs.

`llm-integration` §8, neuer Punkt:

> - Main-quest tests MUST cover an opening without a main quest, the owners after
>   confirmation in player and director control, an end without a quote, the
>   derivation of the next quest, and that a failed call keeps the turn and the
>   goals.

`story-turn` Regel 1: „fact or goal“ wird zu „fact“ (Ziele haben keine
Sichtbarkeit).

`story-turn` Regel 2: „referenced facts, knowledge and goals“ wird zu „referenced
facts and knowledge“, dazu:

> Every open goal belongs to the always-included frame; an ended goal is never
> selected.

`story-turn` Regel 4, neuer Punkt:

> - **Goals:** A turn MAY end the open main quest as completed or failed; an end
>   without a quote is dropped. It MAY add one main quest when none is open
>   after the turn; that quest belongs to the player characters. It never
>   changes the title or description of a goal and never adds a side goal. Only
>   the user abandons or reopens a goal.

`story-turn` Regel 5, Ergänzung:

> The same holds for a failed main-quest call: it is tried a second time, then
> the goals stay as they are and the failure is logged.

`story-turn` Regel 6: „(story, extraction, summary)“ wird zu „(story, extraction,
main quest, summary)“.

`story-turn`, neue Regel 9:

> 9. Outside a turn the user MAY abandon an open goal, reopen an ended one, and
>    have the model check the open main quest again. A change writes a new
>    revision without a turn, guarded by the base-revision check, and is
>    rejected while an input is `pending`. The repeated check reads the turns
>    since the quest began, at most the latest 20, and its answer passes the
>    approval of rule 4. Reopening a main quest is rejected while another one is
>    open.

`persistence` Regel 3, Ergänzung:

> A user change of a goal (scope `story-turn`, rule 9) writes a revision in the
> same way. Rewinding takes all goals from the target revision.

`architecture.md`, Tabelle `## Scopes`: `story-turn` bekommt zusätzlich
`Backend/src/story_game/application/main_quest/**`.
