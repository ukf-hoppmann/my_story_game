# TASK-098 — Spezifikation: Namenssperre in der Freigabe

## Ziel

Ein Zug legt keine Entität an, die es unter diesem Namen schon gibt. Alles, was
auf die Dublette zeigt, zeigt danach auf die vorhandene. Aliase gehen durch
Updates nicht verloren. Verbindlich ist `story-turn` Regel 4.

## Ausgangslage

- `ApproveWorldChanges` (`Backend/src/story_game/application/approve_world_changes.py`)
  ist der eine Weg für Züge und Spielstart. `_entity_references` ordnet jeder
  `local_ref` eine neue ID zu, `_build` macht Operationen daraus, `_fold` prüft
  sie der Reihe nach.
- `entity_updates` ersetzt Aliase. Das Extraktionsmodell schickt praktisch
  immer eine leere Liste und löscht damit alle.
- Eine Entität kann im selben Vorschlag mehrere Updates bekommen; jedes baut
  auf dem Stand vor dem Zug auf, das letzte gewinnt.

## Verhalten

**Wann ist es dieselbe?**

- Art gleich; `character` und `creature` gelten dabei als gleich.
- Ein Name (Label oder Alias) der neuen gleicht einem Namen der vorhandenen.
  Vergleich über `normalize_name` (`extraction_trace.py`). Bei Entitäten der Art
  `character` fällt vorher ein Klammerzusatz am Ende weg: „Name (Hand)“ gleicht
  „Name“. Bei allen anderen Arten zählt der Zusatz.
- Kandidaten sind alle aktiven Entitäten der Welt (nicht nur die im Ausschnitt)
  und danach die früheren neuen Entitäten desselben Vorschlags. Bei mehreren
  Treffern gilt der erste in Weltreihenfolge. Stillgelegte sperren nicht.
- Neue Entitäten mit unbrauchbarer `local_ref` (doppelt oder wie ein Handle)
  bleiben wie bisher verworfen und sind kein Ziel.

**Gegenstände:** Über den Namen nur umleiten, wenn der vorhandene keinen
Besitzer hat oder der Vorschlag dem neuen keinen anderen Besitzer gibt. Besitzer
des vorhandenen: aktive `possesses`-Beziehung der Welt, bei einer neuen Entität
`added_links` des Vorschlags. Verglichen werden aufgelöste IDs; deshalb zuerst
alle anderen Arten umleiten, dann die Gegenstände.

**Umleiten**

- Die `local_ref` zeigt auf die ID der vorhandenen. Beziehungen, Fakten und
  Szene brauchen dann keinen Sonderfall. Zeigt sie auf eine frühere neue
  Entität, bleibt die Abhängigkeit zu dieser erhalten.
- Beschreibung und Zustände der Dublette entfallen.
- Ihre Namen, die nach dem Vergleich oben noch nicht bekannt sind, werden
  Aliase der vorhandenen.

**Aliase**

- Je Entität gilt die Vereinigung aus bisherigen Aliasen, denen aller Updates
  des Vorschlags und denen der Umleitungen, in dieser Reihenfolge, ohne
  Doppelte (`normalize_name`) und ohne das eigene Label. Jedes Update dieser
  Entität trägt diese Vereinigung.
- Bekommt eine vorhandene Entität durch eine Umleitung neue Aliase, steht dafür
  eine eigene `UpdateEntity` vor allen anderen Operationen. So geht nichts
  verloren, wenn es kein Update gibt oder dieses verworfen wird.

**Meldung**

- Neuer `DropCause.DUPLICATE_NAME = "duplicate_name"`. Die Umleitung läuft als
  `ProposalItemDropped` (`area` = `new_entities`, `entity_kind` gesetzt, `code`
  leer) und zählt wie ein verworfener Eintrag. Ziel im selben Vorschlag steht in
  `dependency`. Kein Name im Betriebs- oder Analyselog.
- Beschriftung in `tools/content_log_glossary.py` (`CAUSE_HELP`,
  `CAUSE_LABELS`) und `tools/content_log_overview.py` (`DROP_CAUSES`).

Erwartet und in Ordnung: Eine umgeleitete Beziehung, die es schon gibt (gleicher
Ort, gleicher Besitzer), fällt danach an der vorhandenen Invariante.

## Zuschnitt

- Das Erkennen kommt in ein eigenes Modul in
  `Backend/src/story_game/application/`, als `Leaf` mit `apply`, typisierter
  Anfrage und Ergebnis `Success[…]`. `ApproveWorldChanges` ist schon groß und
  ruft es nur auf. `TASK-100` erweitert dieses Modul um `same_as`.
- Nicht ändern: Extraktionsablauf, `story_prompt_sections.py`, Prompts,
  Antwortschema, `tools/extraction_bench` (das ist `TASK-099` und `TASK-100`).

## Tests

- Neue Datei unter `Backend/tests/application/`, erst der Test, dann der Code.
- Figur, Ort, Kreatur gegen Figur, Alias-Treffer, Groß- und Kleinschreibung,
  Klammerzusatz bei Figur (Treffer) und bei Gegenstand (kein Treffer).
- Gegenstand ohne Besitzer, mit demselben und mit anderem Besitzer; neuer
  Besitzer, der selbst umgeleitet wird.
- Beziehungen, Fakten und Szene der Dublette zeigen auf die vorhandene.
- Zwei gleichnamige neue im selben Vorschlag, auch über `ApproveInitialWorld`.
- Stillgelegter Eintrag gleichen Namens: Der neue wird angelegt.
- Leere Alias-Liste im Update löscht nichts; zwei Updates verlieren nichts;
  Alias bleibt, wenn das Update verworfen wird.
- Log: Grund, Bereich und Position, kein Name.
- Der freigegebene Satz lässt sich auf den Zustand anwenden.

## Dokumentation

`docs/development/interfaces/catalog-application.md` (neues Modul, geändertes
Verhalten), `docs/techdocs/operations/logging.md` (`cause`), sonst nur, was sich
wirklich ändert.
