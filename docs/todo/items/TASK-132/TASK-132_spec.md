# TASK-132 — Spezifikation: Ende erkennen, nächste Quest ableiten

Vom Owner am 2026-12-27 freigegeben. Verhalten und Regeln stehen in
`STORY-026_spec.md` und in der Architektur; hier stehen Bausteine und Formen.

## Bausteine (`application/main_quest/`)

- `CheckMainQuest` (Leaf): fragt mit dem Modell der Extraktion, ob die offene
  Hauptquest endet. Anfrage: Erzählabschnitte (im Zug genau einer), Titel,
  Beschreibung, Besitzer, Sprache. Antwort: `open`, `completed` oder `failed`
  und eine Belegstelle. Eigener Port `MainQuestCheckPort`.
- `DeriveMainQuest` (Leaf): leitet mit dem Story-Modell die nächste ab. Anfrage:
  erzählerische Vorgaben, Initialprompt, Zusammenfassungen und letzte Züge wie im
  Erzähl-Prompt, neue Erzählung, Namen der Spielerfiguren, beendete Hauptquests
  mit Status. Antwort: `ProposedMainQuest`. Eigener Port `MainQuestDerivationPort`.
- `FollowMainQuest` (Composite): prüft eine offene Quest; ist keine offen oder
  endet sie mit Beleg, leitet er die nächste ab. Jeder Aufruf wird einmal
  wiederholt. Ergebnis: `MainQuestCandidate(end, next)`, beides kann fehlen.
  Scheitert ein Aufruf endgültig, fehlt sein Teil, und das Protokoll hält es fest.

## Im Zug

- `PlayStoryTurn` startet `FollowMainQuest` nach der Erzählung über
  `TurnCallPool.queue_behind` hinter der Extraktion, im eingestellten Limit für
  gleichzeitige Aufrufe. Nur mit `quests_enabled` und eingeschalteter
  Weltverfolgung.
- `ApproveWorldChanges` bekommt den Kandidaten und einen weiteren Schritt
  `ApproveGoals`, nach allen anderen Änderungen der Welt:
  - Ende: `UpdateGoal` mit Status und `ended_at` = dieser Zug. Ohne Belegstelle
    fällt es weg, neuer Code `goal_end_without_quote`.
  - Nächste Quest: `AddGoal` mit `started_at` = dieser Zug und allen
    Spielerfiguren als Besitzern, nur wenn danach keine Hauptquest offen ist.
- Ob die Belegstelle wörtlich in der Erzählung steht, wird nur protokolliert.
- Ein Zug hat jetzt bis zu fünf Aufrufe nach der Erzählung (drei Teile der
  Extraktion, Zusammenfassung, Hauptquest). Das höchste Limit bleibt 4: Der
  fünfte wartet auf einen freien Platz. Doku und Kommentar bei
  `MAX_PARALLEL_CALLS` anpassen.
- Keine Migration, keine Änderung an der HTTP-Schnittstelle.

## Prompt-Aufgaben

`main_quest_check`:

> Du prüfst, ob die Erzählung in [narration] die Hauptquest in [main_quest]
> beendet. outcome hat genau einen dieser Werte:
> - completed: Die Erzählung zeigt ausdrücklich, dass erreicht ist, was die Quest
>   verlangt.
> - failed: Die Erzählung zeigt ausdrücklich, dass es endgültig nicht mehr zu
>   erreichen ist.
> - open: alles andere, auch im Zweifel.
>
> Eine Spur, ein Fortschritt, ein Plan, ein Versprechen oder ein Rückschlag
> beendet nichts. Was jemand nur behauptet, vermutet oder träumt, zählt nicht.
> Wird die Quest nicht erwähnt, bleibt sie offen.
>
> Bei completed und failed steht in quote der Satz aus [narration], der es zeigt,
> wörtlich. Bei open bleibt quote leer.

`main_quest_next`:

> Diese Geschichte braucht ihre nächste Hauptquest: das große Vorhaben der
> Figuren in [player_characters], bei mehreren ihr gemeinsames. Leite sie aus dem
> ab, was bisher geschah, vor allem aus [narration] und den letzten Zügen. Greife
> auf, was offen ist oder aus dem Ende der letzten Quest folgt. Wiederhole keine
> Quest aus [ended_quests].
>
> title nennt das Vorhaben in höchstens acht Wörtern. description sagt in ein bis
> zwei Sätzen, was erreicht werden soll und woran man erkennt, dass es geschafft
> ist.
>
> Die Quest trägt über viele Abschnitte. Sie ist nicht der nächste Schritt und
> schreibt keinen Weg vor. In einer ruhigen Geschichte formuliere sie offen.
> Verrate darin nichts, was die Figuren noch nicht wissen können.

## Tests

- Offen bleibt offen; erledigt und gescheitert mit Beleg; ohne Beleg bleibt offen.
- Nächste Quest nach dem Ende, nach dem Aufgeben und in einem Spiel ohne Ziele.
- Beide Aufrufe scheitern je zweimal: Zug gespeichert, Ziele unverändert.
- Ohne Quests und ohne Weltverfolgung kein Aufruf.
- Die Anfragen enthalten weder die neue Eingabe des Spielers noch die Weltdaten.
- „Ab hier neu erzählen“ über das Ende einer Quest (Postgres).
