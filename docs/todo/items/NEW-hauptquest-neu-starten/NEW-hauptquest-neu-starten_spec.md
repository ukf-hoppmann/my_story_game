# NEW-hauptquest-neu-starten — Spezifikation: neue Hauptquest auf Knopfdruck

Vom Owner am 2026-12-27 freigegeben. Zusammenhang und Regeln stehen in
`STORY-026_spec.md`, `NEW-quest-etappen_spec.md` und in der Architektur; hier
stehen Bausteine und Formen.

## Im Zug

- `FollowMainQuest` prüft nur noch die offene Hauptquest, mit einer Wiederholung
  wie bisher. Ist keine offen, läuft kein Aufruf zur Hauptquest. Zählen und
  Beenden bleiben, wie sie sind; ob die Quest endet, muss `FollowMainQuest` nicht
  mehr vorher wissen, das entscheidet allein die Freigabe mit `judge_check`.
- Kandidat und Freigabe kennen keine nächste Quest mehr. Was dadurch
  niemand mehr braucht, entfällt: Felder, Bereich `main_quest_next` bei den
  Verwerfungen, Parameter für Zusammenfassungen und letzte Züge.
- Nach der Erzählung sind es weiter höchstens fünf Modellaufrufe; ein sechster
  nach dem Ende einer Quest entfällt.

## Zwei neue Operationen

In `application/main_quest/`, jede mit eigener Prüfung der Mitgliedschaft:

| Operation | Wirkung |
|---|---|
| `ProposeMainQuest` | fragt über `DeriveMainQuest` nach einer neuen Hauptquest und speichert nichts |
| `StartMainQuest` | legt eine offene Hauptquest an, gespeichert über `StateChangeWriter.commit_changes` wie `AbandonGoal` |

**Vorschlag**

- Der Kontext ist derselbe wie bisher beim Ableiten im Zug: Prämisse,
  Zusammenfassungen, letzte Züge, Namen der Spielerfiguren, beendete Quests. Der
  neueste Abschnitt steht in `[narration]`, die davor in den letzten Zügen, keiner
  doppelt. Ohne Zug ist die Eröffnung der neueste Abschnitt.
- Titel, die der Spieler gerade abgelehnt hat, stehen mit in `[ended_quests]`, als
  `Titel (abgelehnt)`. Der Prompt-Text `main_quest_next` bleibt unverändert.
- Eine Wiederholung bei Fehler, wie bei „Noch mal prüfen“. Alle Sperrgründe
  werden vor dem Modellaufruf geprüft; während des Aufrufs ist keine
  Datenbank-Transaktion offen.
- Der Vorschlag bringt Etappen mit, wie bisher beim Ableiten: unbrauchbare fallen
  weg, ohne brauchbare gilt eine aus dem Titel mit Anzahl 1.
- Ein Text über der Höchstlänge, auch der einer Etappe, wird am Wortende gekürzt
  und endet mit „…“, damit er sich starten lässt.

**Starten**

- Besitzer sind alle aktiven Spielerfiguren, ohne Spielerfigur keine.
- Die Etappen kommen als vollständige Liste, geprüft wie beim Bestätigen im
  Wizard, und beginnen ohne gezählte Einträge.
- `started_at` ist der letzte Zug; vor dem ersten Zug bleibt es leer („seit der
  Eröffnung“). „Noch mal prüfen“ liest damit nur die Züge danach.
- Dass der Text aus einem Vorschlag stammt, wird nicht geprüft: Der Spieler darf
  ihn ohnehin frei ändern.

## Schnittstelle

Verbindlich für Backend und Frontend:

| Anfrage | Body | Antwort 200 |
|---|---|---|
| `POST /api/v1/runs/{run_id}/main-quest/proposals` | `{base_revision, rejected_titles}` | `MainQuestModel`: `{title, description, stages: [{text, target}]}` |
| `POST /api/v1/runs/{run_id}/main-quest` | `{base_revision, title, description, stages: [{text, target}]}` | `GameStateModel` |

`rejected_titles` darf fehlen und hat höchstens 10 Einträge. Für Titel gelten
höchstens 120, für die Beschreibung höchstens 1000 und für den Text einer Etappe
höchstens 200 Zeichen, mit den vorhandenen Konstanten.

| Fall | Status und Code | gilt für |
|---|---|---|
| Zug läuft, Stand veraltet | 409 `turn_in_progress`, `revision_conflict` | beide |
| Quests für das Spiel aus | 409 `quests_disabled` | beide |
| Schon eine Hauptquest offen | 409 `main_quest_already_open` | beide |
| Weltverfolgung aus | 409 `world_tracking_disabled` | Vorschlag |
| Titel oder Beschreibung leer, ein Text zu lang | 422 | Starten |
| Etappen fehlen, sind zu viele, ohne Text oder mit Anzahl außerhalb 1 bis 5 | 422 `goal_stages_invalid` | Starten |
| Modell antwortet auch beim zweiten Mal nicht | 502 `story_model_unavailable` | Vorschlag |

Alle Codes gibt es schon. Die Meldung zu `world_tracking_disabled` muss auch zum
Vorschlag passen.

## Oberfläche

**Karte in der Geschichte**, unter dem letzten Abschnitt, in Text- und
Chat-Ansicht:

- Sichtbar, wenn Quests an sind, keine Hauptquest offen ist und eine im letzten
  Zug erledigt wurde oder gescheitert ist. Kein eigener Speicher: Das ergibt sich
  aus `ended_at` und der Zugnummer und übersteht ein Neuladen.
- Nicht nach dem Aufgeben, das hat der Spieler selbst getan.
- Während ein Zug läuft, ist sie ausgeblendet; scheitert er, ist sie wieder da.
- Text: „Hauptquest erledigt: {{title}}“ oder „Hauptquest gescheitert: {{title}}“,
  darunter „Spiel einfach weiter oder starte eine neue.“ und der Knopf „Neue
  Hauptquest starten“. Ist die Weltverfolgung aus, steht statt Satz und Knopf der
  Hinweis von der Seite „Ziele“.

**Seite „Ziele“**: Ist keine Hauptquest offen, steht oben „Gerade hast du keine
Hauptquest.“ mit demselben Knopf. Gesperrt mit Hinweis, während ein Zug läuft
oder die Weltverfolgung aus ist („Solange das Welt-Tracking aus ist, kannst du
keine neue Hauptquest starten.“). Der Satz „Mit dem nächsten Zug bekommst du eine
neue Hauptquest.“ entfällt.

**Nach dem Klick**, an beiden Stellen derselbe Baustein:

- Während die KI antwortet: „Die KI überlegt sich eine Quest …“, Knopf gesperrt.
- Danach „Titel“, „Worum es geht“ und die Etappen zum Ändern wie im Wizard, dazu
  „Starten“, „Anderer Vorschlag“ und „Abbrechen“. Mit leerem Feld ist „Starten“
  gesperrt, mit dem vorhandenen Hinweis.
- „Anderer Vorschlag“ schickt die Titel der bisherigen Vorschläge mit, höchstens
  die letzten 10, so wie die KI sie geliefert hat. Bis die Antwort kommt, bleibt
  der alte Vorschlag stehen, ebenso nach einem Fehler.
- Der Vorschlag gehört zum Spielstand, für den er gemacht wurde: Beim Wechsel
  zwischen Geschichte und „Ziele“ bleibt er stehen, nach dem nächsten Zug ist er
  weg. Ein Fehler steht am Baustein und verschwindet wie bei den übrigen Aktionen.
- Bei `revision_conflict` wird der Spielstand neu geladen.

**Sonst**

- Titel, Beschreibung und Etappen der Hauptquest bilden einen Baustein in
  `components/`, den Wizard und Spielseite nutzen (`frontend` Regel 5). Für die
  Etappen gibt es dort schon `StageFields`.
- Feld neben der Geschichte ohne offene Quest: „Gerade keine Hauptquest. Unter
  „Ziele“ kannst du eine starten.“
- Wizard, wenn die Eröffnung keine Quest liefert: „Für diese Geschichte gibt es
  noch keine Hauptquest. Im Spiel kannst du unter „Ziele“ eine starten.“
- `callsHint` in den Einstellungen verliert den Halbsatz „ist sie zu Ende, folgt
  noch einer für die nächste“.

## Nicht enthalten

- Eine Einstellung, die weiter automatisch die nächste Quest ableitet.
- Der Belegsatz auf der Karte: Er wird nicht gespeichert und steht im Abschnitt
  direkt darüber.
- Quests ohne Vorschlag der KI, Nebenquests.

## Tests

- Backend: Ein Zug ohne offene Quest und ein Zug, der eine beendet, fragen nach
  keiner neuen; Kontext des Vorschlags mit Zügen, ohne Zug und mit abgelehnten
  Titeln; jeder Sperrgrund je Operation, fremdes Spiel; Vorschlag speichert
  nichts; geänderte Etappen, unbrauchbare Etappen; Besitzer im Spieler-Modus und in der Regie mit zwei und ohne
  Spielerfigur; Start vor dem ersten Zug; „Ab hier neu erzählen“ davor nimmt die
  gestartete Quest zurück.
- Frontend: Karte bei erledigt und gescheitert, nicht nach Aufgeben, nicht im
  laufenden Zug, weg nach dem nächsten Zug; Vorschlag ändern und starten; anderer
  Vorschlag schickt abgelehnte Titel; Abbrechen; jeder Fehlercode; Wechsel
  zwischen Geschichte und „Ziele“; ohne Quests nichts; Ansicht bei 390 px.
