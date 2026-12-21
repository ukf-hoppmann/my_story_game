# TASK-093 — Status „nicht mehr aktiv“ für Fakten und Entitäten

## State

- Goal/Status: Umgesetzt (Domäne, Persistenz, Auswahl, API, Welt-Ansicht, Docs), Tests grün; vom Owner bestätigt, abgeschlossen. (2026-12-21)
- Next step: Keiner; die Auslöser kommen mit `TASK-094` und `TASK-095`. (2026-12-21)
- Open:
  - Klarstellender Satz in Architekturregel 10 (Weltdaten außerhalb des Archiv-Lebenszyklus) braucht das Ja des Owners nach Regel 8 (2026-12-21)
  - Ziele (`goals`) mit Bezug auf eine nicht aktive Entität bleiben im Kontext (nicht im Plan); eine gesteuerte Spielerfigur lässt sich deaktivieren (keine Sperre) (2026-12-21)
  - Verhältnis zu `TASK-049` (Vergessen-Operation) (2026-12-21)
- Decided:
  - „Nicht mehr aktiv“ steht außerhalb von Regel 10: Zustand im Weltzustand per `StateOperation`, kein Purge, keine Archive-/Restore-Leaves (Owner, 2026-12-21)
  - Reaktivieren gibt es als eigene Operation, ebenfalls mit Zugnummer (Owner, 2026-12-21)
  - Beziehungen, Wissenseinträge und Fakten an einer nicht aktiven Entität bleiben unverändert; Auswahl und Projektion blenden sie mit aus (Owner, 2026-12-21)
  - Der Status hält nur die Zugnummer fest (analog `forgotten_at`); ein Grund kann später ergänzt werden (Owner, 2026-12-21)
  - Speicherung: je eine Spalte `inactive_at` an den vorhandenen Fakten- und Entitätstabellen, `NULL` = aktiv; keine neuen Tabellen, kein eigenes `active`-Feld (Owner, 2026-12-21)
  - Gefiltert wird zentral im `WorldState` (aktive Sichten), nicht in der SQL-Abfrage, weil die Welt-Ansicht die Historie aus demselben Zustand braucht (Owner, 2026-12-21)
  - Neue Beziehungen, Fakten oder Updates auf nicht aktive Entitäten werden bei der Freigabe mit typisiertem Grund abgelehnt (Owner, 2026-12-21)
  - Welt-Ansicht: eigener Abschnitt „Historie“ mit Zugnummer (Owner, 2026-12-21)
  - Vier schmale Operationen: `DeactivateFact`, `ReactivateFact`, `DeactivateEntity`, `ReactivateEntity` (Owner, 2026-12-21)
  - Invarianten: nur Orte in `scene_location_ids` dürfen nicht deaktiviert werden (typisierter Fehler); sonst bleiben Beziehungen, Besitz wird im Inventar ausgeblendet, Fakten mit `subject_id` auf eine nicht aktive Entität sind erlaubt und werden ausgeblendet (Owner, 2026-12-21)
  - Doppeltes Deaktivieren oder Reaktivieren eines aktiven Eintrags ist ein typisierter Fehler bei der Freigabe; die ursprüngliche Zugnummer bleibt (Owner, 2026-12-21)
  - `RemoveFact` bleibt unverändert („unwahr geworden“); Deaktivieren heißt „noch wahr, aber nicht mehr relevant“; wer was wann nutzt, klären `TASK-092`, `TASK-094`, `TASK-095` (Owner, 2026-12-21)
  - Die Zugnummer ist Parameter der Operation (`inactive_at`), wie bei `GrantKnowledge(learned_at)`; die Freigabe setzt die Nummer des laufenden Zugs ein (Owner, 2026-12-21)
- References: STORY-022, TASK-092, TASK-094, TASK-095, TASK-049

State confirmed after entry 2026-12-21 — Bestätigung (628816ecc598)

## 2026-12-21 — Grundentscheidungen

### Discussed

- Regel 10 gilt für entfernbare Anwendungsdaten (`active → archived → purged`, je ein Leaf). Weltdaten sind per Revisions-Snapshot versioniert und ändern sich nur über freigegebene `StateOperation`s (Regel 5). Optionen: außerhalb Regel 10 mit klärendem Satz; Regel 10 voll anwenden; teilweise mit Ausnahme.
- Reaktivieren: ja, nein oder später.
- Abhängiges an nicht aktiven Entitäten: bleibt und wird ausgeblendet; Kaskade; Beziehungen entfernen.
- Statusfelder: nur Zugnummer; mit Grund; mit Grund und Freitext.
- Codebefund: `Fact` hat nur `id`, `statement`, `visibility`, `subject_id`; `WorldEntity` hat kein Statusfeld; `remove_fact` löscht zugehörige Wissenseinträge mit.

### Decided

- Außerhalb Regel 10, empfohlene Variante gewählt (Owner, 2026-12-21).
- Reaktivieren als eigene Operation (Owner, 2026-12-21).
- Abhängiges bleibt und wird ausgeblendet (Owner, 2026-12-21).
- Nur Zugnummer (Owner, 2026-12-21).

### Open

- Siehe Kopf.

## 2026-12-21 — Speicherung, Filterort, Verweise, Ansicht

### Discussed

- Datenebene: Fakten und Entitäten haben heute kein Statusfeld; die Welt wird je Revision als vollständiger Snapshot geschrieben. `forgotten_at` und `archived_at` sind das bestehende Muster.
- Missverständnis geklärt: keine neuen Tabellen (`aktive_facts`/`inactive_facts`), sondern eine Spalte je Tabelle.
- Feld: nur `inactive_at` (`NULL` = aktiv) gegen `active` plus `inactive_at`; Letzteres braucht eine Invariante gegen Widersprüche.
- Filterort: zentral im `WorldState`, Filter in jedem der fünf Auswahlschritte, oder aktiver Zustand vor der Kette. Eine SQL-Filterung reicht nicht, weil die Welt-Ansicht die Historie braucht.
- Verweise auf nicht aktive Entitäten: ablehnen, erlauben oder automatisch reaktivieren.
- Welt-Ansicht: eigener Abschnitt, Umschalter oder nur Markierung.

### Decided

- Eine Spalte `inactive_at`, kein eigenes `active`-Feld (Owner, 2026-12-21).
- Zentrale Filterung im `WorldState` (Owner, 2026-12-21).
- Verweise auf nicht aktive Entitäten werden mit typisiertem Grund abgelehnt (Owner, 2026-12-21).
- Eigener Abschnitt „Historie“ in der Welt-Ansicht (Owner, 2026-12-21).

### Open

- Siehe Kopf.

## 2026-12-21 — Operationen und Invarianten

### Discussed

- Zuschnitt: vier schmale Operationen, zwei mit typisiertem Ziel, oder Status über `UpdateEntity` (umgeht Statusregeln, Fakten bräuchten trotzdem eine eigene Operation).
- Schutz: nur Szenenorte, zusätzlich Akteure, oder keine Sperren.

### Decided

- Vier schmale Operationen, analog zu `RemoveFact` und `RemoveLink` (Owner, 2026-12-21).
- Nur Orte der Szene sind geschützt (Owner, 2026-12-21).

### Open

- Siehe Kopf.

## 2026-12-21 — Defaults bestätigt

### Discussed

- Drei Detailfragen (doppeltes Deaktivieren, Verhältnis zu `RemoveFact`, Herkunft der Zugnummer) ergeben sich aus dem Design und dem bestehenden Muster; sie wurden als Vorschläge statt als Einzelfragen vorgelegt.

### Decided

- Alle drei wie im Kopf festgehalten (Owner, 2026-12-21).

### Open

- Siehe Kopf.

## 2026-12-21 — Umsetzung

### Discussed

- Der Owner gab den Satz zu Regel 10 und den Plan frei; umgesetzt in neun Abschnitten (Domäne, Operationen, aktive Sichten, Migration 018 und Abbildung, Kontextauswahl, API, Welt-Ansicht, Docs, Ablauftest). Die Freigabe-Strecke brauchte keinen eigenen Code, ein Test belegt sie.
- Die zwei Migrationstests (010, 011) bauen ein altes Schema und schreiben mit dem aktuellen Store; sie nehmen jetzt Migration 018 mit auf.
- Das Frontend-Feld `inactive_at` ist optional (fehlt = aktiv), damit die vielen Testdaten unverändert bleiben.
- Backend 1595 Tests bestanden (mit lokaler PostgreSQL), Frontend 317.

### Decided

- Keine neuen Entscheidungen.

### Open

- Ziele mit Bezug auf eine nicht aktive Entität werden nicht ausgeblendet; gesteuerte Figuren sind nicht gesperrt.

## 2026-12-21 — Bestätigung

### Decided

- Der Owner bestätigt den Task als abgeschlossen (Owner, 2026-12-21). Die offenen Randpunkte (Ziele mit nicht aktiver Entität, Sperre der gesteuerten Figur) bleiben im Kopf stehen und werden bei Bedarf in `TASK-094`/`TASK-095` behandelt.
