# NEW-quest-etappen — Spezifikation: Etappen mit Anzahl

Freigegeben durch den Owner am 2026-12-27. Befund und Gründe: `TASK-134`,
Einträge vom 2026-12-27. Grundlage: `STORY-026_spec.md`.

## Ziel

Eine Quest hält fest, was schon geschafft ist. „Mehrere kleine Aufträge, dann
der große“ ist erst erledigt, wenn alle gezählt sind. Das Modell meldet nur, was
die Erzählung abschließt; zählen und beenden macht das Spiel.

## Modell

- Jedes Ziel (`Goal`, Haupt- und Nebenquest) hat 1 bis 3 **Etappen**
  (`GoalStage`): `text`, `target` (1 bis 5) und `entries`.
- Ein **Eintrag** (`GoalStageEntry`) ist etwas Gezähltes: `name` und
  `counted_at` (Zugnummer). Die Belegstelle wird nicht gespeichert
  (`llm-integration` §6).
- Eine Etappe hat nie mehr Einträge als `target`; dann ist sie voll. Die
  Reihenfolge der Etappen schreibt nicht vor, in welcher sie voll werden.
- Ein Ziel ist genau dann `completed`, wenn alle Etappen voll sind. Jeder andere
  Status verlangt mindestens eine, die nicht voll ist. Beides prüft die Domäne.
- Normalfall ist eine Etappe mit `target` 1 („Den Schatz finden“). Sie verhält
  sich wie eine Quest heute.
- Neue `InvariantCode`: `goal_stages_invalid`, `goal_completion_invalid`,
  `goal_stage_unknown`, `goal_stage_full`, `goal_entry_duplicate`,
  `goal_entry_without_quote`.

### Speicherung

- Zwei neue Tabellen je Revision, für Etappen und Einträge, mit der nächsten
  freien Migrationsnummer. Zurückspulen nimmt sie mit dem Ziel mit.
- Vorhandene Ziele bekommen eine Etappe aus ihrem Titel mit `target` 1, erledigte
  dazu einen Eintrag mit dem Titel und dem Zug ihres Endes.

## Anlegen (Spielstart und nächste Quest)

- Beide Antworten liefern zusätzlich `stages` mit `text` und `target`.
- Unbrauchbares kostet nie die Quest: leere Texte fallen weg, mehr als drei
  werden auf die ersten drei gekürzt, `target` wird auf 1 bis 5 begrenzt. Bleibt
  keine Etappe übrig, gilt eine aus dem Titel mit `target` 1. Das entscheidet die
  Application, nicht der Adapter.
- Der Wizard zeigt die Etappen. Text und Anzahl sind änderbar, Etappen lassen sich
  ergänzen und entfernen (mindestens eine, höchstens drei). Der Vorschlag bekommt
  `main_quest.stages`, die Bestätigung nimmt eine vollständige Liste an; fehlt
  sie, gilt der Vorschlag. Leerer Text wird abgelehnt wie ein leerer Titel.

## Prüfen

- Die Prüfung bekommt die Etappen mit Kürzel (`s1` bis `s3`), Stand und den Namen
  des schon Gezählten.
- Antwort: `achieved` als Liste aus `quote`, `stage`, `name`; dazu `outcome`
  (`open` oder `failed`) und `quote` für `failed`. `completed` gibt es in der
  Antwort nicht mehr.
- Die Freigabe (`ApproveGoals`) prüft jeden Eintrag und verwirft ihn mit Grund:
  unbekannte Etappe, Etappe voll, ohne Belegstelle, Name in dieser Etappe schon
  gezählt (Vergleich wie `normalize_name`). Im Zug gilt außerdem: höchstens ein
  Eintrag je Etappe, der erste brauchbare zählt; weitere fallen als
  `goal_entry_duplicate` weg. Bereich im Log: `main_quest_progress`.
- Ob die Belegstelle wörtlich in der Erzählung steht, wird wie bisher nur
  protokolliert.
- Sind danach alle Etappen voll, endet die Quest als `completed` mit diesem Zug.
  Meldet dieselbe Antwort `failed`, fällt das weg.
- `FollowMainQuest` muss vor der Freigabe wissen, ob die Quest endet, um die
  nächste abzuleiten. Beide benutzen dafür dieselbe Funktion ohne
  Seiteneffekte; sie wird nicht zweimal gebaut.

### „Noch mal prüfen“

- Liest wie bisher die Züge seit Beginn, höchstens 20, und zählt nach, was fehlt.
  Hier dürfen je Etappe mehrere Einträge dazukommen.
- `counted_at` ist der Zug, in dessen Erzählung die Belegstelle steht (Vergleich
  wie `normalize_quote`), sonst der letzte Zug.
- Antwort: `{outcome, quote, counted, game_state}`. `outcome` ist `open`,
  `completed` oder `failed`. `counted` listet das neu Gezählte mit `stage`
  (Position ab 0), `name`, `turn` und `quote`. `quote` ist die Stelle für
  `failed`, bei `completed` die des letzten neuen Eintrags, sonst `null`. Eine
  neue Revision entsteht, sobald etwas gezählt wurde oder die Quest endet.

## Eingriffe des Spielers

Zwei neue Operationen in `application/main_quest/`, mit denselben Sperren und
derselben Speicherung wie `AbandonGoal`, nur für offene Ziele:

| Anfrage | Wirkung |
|---|---|
| `POST …/goals/{goal_id}/stages` mit `base_revision` und `stages: [{text, target, keeps}]` | ersetzt alle Etappen; `keeps` ist die Position der bisherigen Etappe, deren Einträge bleiben, sonst `null` |
| `POST …/goals/{goal_id}/stages/{stage}/entries/{entry}/remove` mit `base_revision` | nimmt einen Eintrag weg; Positionen ab 0 |

Beide antworten mit `GameStateModel`. Neue Fehler: 422 `goal_stages_invalid`
(Anzahl, Text, `target`, `keeps` unbekannt oder doppelt, mehr Einträge als
`target`), 409 `goal_stages_complete`, 404 `goal_entry_not_found`.

- Eine Änderung, nach der alle Etappen voll wären, wird mit `goal_stages_complete`
  abgelehnt: Selbst als erledigt markieren kann der Spieler ein Ziel weiterhin
  nicht (Owner, `STORY-026`).
- „Wieder öffnen“ einer erledigten Quest nimmt den zuletzt gezählten Eintrag
  zurück (höchster Zug, bei Gleichstand die letzte Etappe). Bei aufgegebenen und
  gescheiterten bleibt alles stehen.

## Erzählung

- `_goal_line` nennt die Etappen mit Stand und Namen des Gezählten, etwa
  „Etappen: Einen kleinen Auftrag erledigen (1 von 3: Zaun repariert); Einen
  großen Auftrag bekommen (0 von 1)“. Bei einer einzigen Etappe mit `target` 1
  bleibt die Zeile wie heute.

## Oberfläche

- Gezählt wird nur gezeigt, wenn es etwas zu zählen gibt: mehr als eine Etappe
  oder `target` über 1. Sonst sieht die Quest aus wie heute.
- Feld neben der Geschichte: je Etappe Text und „1 von 3“.
- Seite „Ziele“: dazu je Etappe die Einträge mit Name und Zug und, solange die
  Quest offen ist, „Zählt nicht“. „Etappen ändern“ öffnet das Formular, auch bei
  einer einfachen Quest. Während ein Zug läuft, ist beides gesperrt.
- Ergebnis von „Noch mal prüfen“: was neu gezählt wurde, mit Textstelle, sonst
  „Nichts Neues. Die Quest ist noch offen.“
- Das Formular ist ein Baustein in `components/` für Wizard und „Ziele“
  (`frontend` Regel 5). Es funktioniert bei 390 px und mit der Tastatur.

## Prompts

Nur `Backend/prompts/story.base/1.toml`.

`main_quest_opening` und `main_quest_next` bekommen denselben Absatz:

> stages sagt, was erreicht sein muss, damit die Quest erledigt ist: ein bis drei
> Etappen mit text und target. Meistens ist es genau eine mit target 1, etwa „Den
> Schatz finden“. target ist nur größer als 1, wenn die Quest selbst mehrere
> gleichartige Dinge verlangt, etwa „Ein Siegel finden“ mit target 3. Lege dann
> eine Zahl von 2 bis 5 fest und schreibe nie „mehrere“ oder „einige“. Eine
> weitere Etappe gibt es nur, wenn die Quest selbst noch etwas anderes verlangt,
> etwa erst drei kleine Aufträge, dann einen großen. Schritte auf dem Weg sind
> keine Etappen, etwa „Die Karte finden“ bei einer Schatzsuche. text nennt ein
> Ergebnis, das erkennbar abgeschlossen ist: „Einen kleinen Auftrag erledigen“,
> nicht „annehmen“. title, description und stages widersprechen sich nicht.

`main_quest_narration`, nach „… und zähle keinen Fortschritt auf.“:

> Stehen Etappen dabei, siehst du daran, was geschafft ist und was fehlt. Führt
> eine zur nächsten, lass die nächste erst kommen, wenn die davor geschafft ist.

`main_quest_check`, neu:

> Du prüfst, was die Erzählung in [narration] für die Hauptquest in [main_quest]
> erreicht. Unter stages stehen ihre Etappen mit Kürzel, Stand und dem, was schon
> gezählt ist. Ob die Quest erledigt ist, entscheidest nicht du; das Spiel zählt.
>
> achieved nennt, was die Erzählung neu abschließt, je mit:
> - quote: der Satz aus [narration], der es zeigt, wörtlich.
> - stage: das Kürzel der Etappe, etwa s1.
> - name: in zwei bis fünf Wörtern, was erreicht ist, etwa „Zaun des Müllers
>   repariert“.
>
> Maßstab ist der Wortlaut der Etappe. Ein Auftrag ist erledigt, wenn er
> ausgeführt ist, nicht wenn er angeboten, angenommen oder begonnen wird. Was
> schon gezählt ist, zählt nicht noch einmal, auch nicht, wenn danach Lohn oder
> Dank folgt. Eine Spur, ein Fortschritt, ein Plan, ein Versprechen oder ein
> Rückschlag zählt nicht. Was jemand nur behauptet, vermutet oder träumt, zählt
> nicht. Im Zweifel bleibt achieved leer.
>
> outcome ist failed, wenn die Erzählung ausdrücklich zeigt, dass die Quest
> endgültig nicht mehr zu erreichen ist, sonst open. Bei failed steht in quote der
> Satz aus [narration], der es zeigt, wörtlich. Bei open bleibt quote leer.

## Regeltext

`llm-integration`:

- §5a: „(title and description)“ wird „(title, description, and stages, §6d)“.
- §6b: „the title and description of its main quest“ wird „the title,
  description, and stages of its main quest“.
- §6d: „It receives the narration and the open main quest“ wird „It receives the
  narration and the open main quest with its stages and what is already counted“.
  Der Punkt „It MAY answer completed or failed …“ wird ersetzt durch:

  > - A goal has one to three stages, each with a text and a target count from one
  >   to five. One stage with the target one is the normal case. A larger target or
  >   a further stage is proposed only when the quest itself demands several
  >   things; steps on the way to it are not stages.
  > - The check MAY name what the narration newly completes: the stage, a short
  >   name, and a quote. It MAY answer failed with a quote. It never decides that a
  >   quest is completed: the Application counts, and a quest is completed exactly
  >   when every stage has reached its target. A missing mention never ends a
  >   quest.

- §8, Main-quest tests, ergänzt: „, that an entry without a quote, for an unknown
  or full stage, or with a name already counted is dropped, and that a quest is
  completed only when every stage has reached its target“.

`story-turn`:

- Regel 4, „Goals“, neu:

  > **Goals:** A turn MAY count what the narration completes for a stage of the
  > open main quest, at most one entry per stage. An entry without a quote, for an
  > unknown or full stage, or with a name already counted in that stage is dropped.
  > The quest is completed when every stage has reached its target. A turn MAY end
  > the open main quest as failed; an end without a quote, or of a quest the same
  > turn completes, is dropped. It MAY add one main quest when none is open after
  > the turn; that quest belongs to the player characters. It never changes the
  > title, the description, or the texts and targets of the stages of a goal and
  > never adds a side goal. Only the user abandons or reopens a goal, changes its
  > stages, or removes a counted entry.

- Regel 9: Der erste Satz wird „Outside a turn the user MAY abandon an open goal,
  reopen an ended one, change the stages of an open one or remove an entry counted
  for it, and have the model check the open main quest again.“ Nach „… passes the
  approval of rule 4“ kommt „, where it MAY count several entries per stage“. Neu:
  „A change of stages that would complete the goal is rejected. Reopening a
  completed goal removes the entry counted last.“ „All three are rejected“ wird
  „All of them are rejected“.

## Grenzen

- Nebenquests werden weiter nicht angelegt. Keine Fortschrittsbalken.
- Der Spieler zählt nichts selbst dazu; Vergessenes findet „Noch mal prüfen“.
- Ein entfernter Eintrag kann durch „Noch mal prüfen“ wiederkommen.
- Dieselbe Sache unter anderem Namen erkennt nur das Modell, nicht das Spiel.
- Die Zahl legt das Modell fest; ob sie passt, zeigt erst ein Testspiel.

## Prüfung

Je Verhalten ein Test, zuerst rot. Dazu ein Durchlauf durch die echte Freigabe mit
erfundenem Inhalt, Quest mit „Einen kleinen Auftrag erledigen“ (3) und „Einen
großen Auftrag bekommen“ (1):

| Schritt | Antwort der Prüfung | Erwartet |
|---|---|---|
| Zug 1 | nichts (Auftrag nur angenommen) | 0 von 3, offen |
| Zug 2 | `s1` „Zaun repariert“ | 1 von 3, offen |
| Zug 3 | `s1` „Zaun repariert“ (Lohn) | verworfen, 1 von 3 |
| Zug 4 | zwei Einträge für `s1` | einer zählt, 2 von 3 |
| Zug 5 | `s2` „Geleit zugesagt“ | 1 von 1, Quest weiter offen |
| Noch mal prüfen | fehlender Eintrag für `s1` | 3 von 3, erledigt, mit richtigem Zug |
| Wieder öffnen | | letzter Eintrag weg, offen |

Außerdem: eine Quest mit 0 von 1 verhält sich im Zug wie bisher; die Migration mit
offenen und beendeten Zielen; die Wizard- und „Ziele“-Ansicht bei 390 px.

Angepasst werden auch Interface-Docs und Katalog, Techdocs und die Erklärungen im
Log-Tool samt Tests (`tools/content_log_glossary.py`,
`tools/content_log_overview.py`).
