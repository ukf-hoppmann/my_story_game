# STORY-026 — Spezifikation: Ziele im Spiel

Verhalten und Regeltexte hat der Owner am 2026-12-27 freigegeben. Gründe und
verworfene Wege stehen in den Notizen.

## Umfang

- Diese Story bringt die Hauptquest: ableiten, anzeigen, erzählen, beenden.
- Nebenquests sind nur vorbereitet: Das Datenmodell kennt sie, aber nichts legt
  sie an. Sie kommen erst, wenn die Hauptquest stabil läuft.
- Nur Ziele der Spielerfiguren, nie die von NPCs. Der Spieler legt keine an.
- Freigegeben am 2026-12-27, noch nicht umgesetzt: Etappen mit Anzahl
  ([TASK-135_spec.md](../TASK-135/TASK-135_spec.md)).
  Wo sie von den Abschnitten unten abweicht (Prüfen, Enden, Oberfläche), gilt
  sie, sobald sie umgesetzt ist.

## Quests ein- und ausschalten

- Quests sind eine Einstellung des einzelnen Spiels (`quests_enabled` in der
  Spielkonfiguration), im Wizard im Schritt „Stil“ und im laufenden Spiel unter
  „Einstellungen“ änderbar. Vorgabe: an, auch für schon laufende Spiele.
- Aus heißt: Die Eröffnung fragt nach keiner Hauptquest, kein Zug prüft oder
  beendet eine, und kein Ziel steht im Erzähl-Prompt. Das Feld neben der
  Geschichte und „Ziele“ in der Navigation sind ausgeblendet.
- Gespeicherte Ziele bleiben unverändert. Nach dem Einschalten geht es mit der
  offenen Hauptquest weiter; ist keine offen, kann der Spieler eine starten.
  Was in der Zwischenzeit geschah, prüft nur „Noch mal prüfen“.
- „Ab hier neu erzählen“ ändert den Schalter nicht, wie die übrige
  Konfiguration.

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
  gilt die Eröffnung, und der Spieler kann im Spiel eine starten.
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
- Das Ende geht durch die gemeinsame Freigabe und wird mit dem Zug gespeichert.
- Scheitert der Aufruf auch beim zweiten Versuch, bleibt der Zug gültig, und die
  Ziele bleiben, wie sie sind.
- Bei ausgeschalteter Weltverfolgung entfällt der Aufruf.

## Nächste Hauptquest

- Von allein entsteht keine. Ist keine offen, startet der Spieler eine neue: Die
  KI schlägt sie aus Prämisse, Zusammenfassungen und letzten Zügen vor, Titel,
  Beschreibung und die Anzahl je Etappe sind änderbar, Etappen lassen sich
  entfernen, ihre Texte sind fest. Gespeichert wird erst beim Starten.
- Das gilt nach jedem Ende, nach dem Aufgeben und für Spiele, die ohne Hauptquest
  laufen. Bis dahin geht das Spiel ohne Quest weiter.
- Endet eine Quest in einem Zug, steht das unter dem Abschnitt, zusammen mit dem
  Knopf für die nächste.

## Erzählung

- Offene Ziele stehen immer im Erzähl-Prompt, mit den Figuren, denen sie
  gehören. Beendete stehen nicht darin.
- Eine eigene Prompt-Aufgabe, die nur mit eingeschalteten Quests und offener
  Hauptquest dazukommt: Die Quest gibt eine Richtung vor, keinen Zwang. Die
  Spielerfigur verfolgt sie nur auf Eingabe des Spielers. Der Text nennt sie
  nicht wie eine Aufgabenliste.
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

## Regeltexte

Freigegeben und eingetragen: `llm-integration` §5a, §6b, §6d und §8, `story-turn`
Regeln 1, 2, 4, 5, 6 und 9, `persistence` Regel 3. In der Tabelle `## Scopes` von
`architecture.md` gehört `Backend/src/story_game/application/main_quest/**` zu
`story-turn`. Für die neue Hauptquest auf Knopfdruck sind `story-turn` Regeln 4 und
9 und `llm-integration` §6d und §8 am 2026-12-27 geändert.
