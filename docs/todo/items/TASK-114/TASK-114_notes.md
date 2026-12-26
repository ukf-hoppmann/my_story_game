# TASK-114 — Freigabe der Weltänderungen in eigene Schritte teilen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Schnitt in fünf Schritte als Composite, neun Aufräumregeln einzeln weglassbar (Owner, 2026-12-26)
  - Umsetzung jetzt, vor `TASK-107` (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-114_spec.md; `docs/development/architecture.md` Regel 1, `story-turn` Regel 4; STORY-024, TASK-064 (gleiches Vorgehen bei den Szenenbildern)

State confirmed after entry 2026-12-26 — Abschluss (d5ee531e8eb2)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `approve_world_changes.py` hat 1150 Zeilen, die Klasse `ApproveWorldChanges` 816. Allein der Steckbrief in 0.7.0 brachte 87 Zeilen dazu. 19 von 33 Backend-Commits seit dem 21.12. haben die Datei geändert.
- Verstoß gegen Regel 1: Eine wachsende Klasse muss geteilt werden, wenn ihre Teile aus verschiedenen Gründen geändert werden.
- Die zehn Einzelregeln sind gut ausgelagert (`FindBodyPartItems`, `FollowScene`, …). Jede ist aber an anderer Stelle von Hand eingebaut: Konstruktor, `apply`, `_entity_references`, `_build` (165 Zeilen), `_units` oder `_attempt` (97 Zeilen), dazu `DropCause`.
- **Vorgeschlagener Schnitt:**
  1. Referenzen auflösen und umleiten
  2. Operationen bauen (`_build`, `_Built`)
  3. Einheiten bilden, z. B. Umzug als Paar (`_units`)
  4. Anwenden und Konflikte lösen (`_fold`, `_attempt`, `_conflicting`)
  5. Verworfenes berichten (`_report_drops`)
- Dabei fallen voraussichtlich viele der 51 Typfehler dieser Datei weg: `_build` benutzt dieselbe Schleifenvariable für verschiedene Typen.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Schnitt und Absicherung

### Discussed

- Vorgelegter Schnitt; `ApproveWorldChanges` behält nur die Reihenfolge:

| Schritt | Aufgabe | heute |
|---|---|---|
| 1. Zuordnen | Namen und Kürzel auflösen, Doppelte umleiten, Körperteile, noch Benutztes und Nicht-Dinge aussortieren, Figuren der Szene folgen lassen | `_replace_handles`, `_entity_references`, `_used_up_items`, `_redirect`, `_drop_no_things` |
| 2. Bauen | aus jedem Eintrag eine Änderung machen, eine kleine Funktion je Art | `_build`, `_changed_conditions`, `_changed_profile`, `_Built` |
| 3. Gruppieren | was nur zusammen gilt, etwa ein Umzug | `_units`, `_thing` |
| 4. Anwenden | nacheinander auf eine Arbeitskopie, Ungültiges und Widersprüche samt Abhängigem weglassen | `_fold`, `_attempt`, `_conflicting`, `_drop_unit` |
| 5. Berichten | was wegfiel und warum | `_report_drops` |

- Keine Liste beliebig einsteckbarer Regeln: Die Reihenfolge ist wichtig (z. B. erst umleiten, dann Nicht-Dinge aussortieren), und Regel 4 der Architektur verlangt, dass sie sichtbar bleibt. Eine neue Regel ist ein eigener Baustein, eine Zeile im passenden Schritt und ein Grund in `DropCause`.
- Absicherung: 93 Freigabetests in vier Dateien plus die Tests der Einzelregeln bleiben inhaltlich unverändert. Zusätzlich laufen während des Umbaus alte und neue Fassung mit denselben zufällig erzeugten Vorschlägen gegeneinander; jede Abweichung ist ein Fehler. Dieser Vergleich wird nicht Teil des Projekts.
- Zeitpunkt: Kein anderer Branch ändert die Datei. `TASK-107` wird sie voraussichtlich wieder ändern; vorher teilen ist günstiger.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Zusammensteckbar, Teile weglassen

### Discussed

- Frage des Owners: Ist das wieder als Composite zusammensteckbar, sodass man nicht benötigte Teile weglassen kann?
- Ja. `ApproveWorldChanges` ist ein Composite aus fünf Schritten, die Schritte enthalten die Einzelregeln. Alles wird übergeben, nichts selbst erzeugt; eine Builder-Funktion baut die Standardzusammenstellung.

| Teil | austauschbar | weglassbar |
|---|---|---|
| Neun Aufräumregeln: Kürzel in Texten, Körperteile, noch Benutztes, Doppelte umleiten, Nicht-Dinge, der Szene folgen, letzten Ort behalten, Gleiches nicht doppelt, Szenenfakten beenden | ja | ja |
| Zustände anwenden, Steckbrief füllen | ja | nein, damit wird die Änderung gebaut |
| Fünf Schritte, Prüfung gegen die Regeln der Welt, Abhängiges mit weglassen | ja | nein, sonst käme Ungültiges in die Welt |

- „Nicht-Dinge aussortieren“ ist heute eine Methode der großen Klasse und wird dafür ein eigener Baustein.
- Weggelassen wird in der Verdrahtung, für alle Züge gleich. Die Reihenfolge bleibt fest. Ein Schalter in den Einstellungen wäre eine eigene Funktion und ist nicht Teil des Tasks.
- Im Spiel gelten alle Regeln weiter, weil `story-turn` Regel 4 sie verlangt; eine davon im Spiel wegzulassen ist eine Regeländerung mit Freigabe. Nützlich ist das Weglassen sofort für Tests und das Vergleichs-Tool: Man kann messen, was eine Regel bringt.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Schnitt, Tabelle der weglassbaren Teile und Zeitpunkt vorgelegt.

### Decided

- Bestätigt („Beides passt“); als Kriterium 6 aufgenommen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Umsetzung

### Discussed

- `ApproveWorldChanges` zeigt nur noch die fünf Schritte (`AssignReferences`, `BuildChanges`, `GroupChanges`, `ApplyChanges`, `ReportChanges`) und erzeugt nichts. `build_approve_world_changes` baut die Standardzusammenstellung; `None` lässt eine der neun Regeln weg.
- „Nicht-Dinge aussortieren“ ist der neue Baustein `FindNoThings`.
- Verglichen wurden alte und neue Fassung mit zufälligen Vorschlägen (Ergebnis und alle Berichte): 30 000 Fälle nach jedem Schritt, am Ende 100 000 weitere ohne Abweichung. Alle neun Regeln, Umzug, Übergabe, Widersprüche und Abhängigkeiten griffen tausendfach. Vier absichtlich eingebaute Fehler wurden erkannt. In der alten Fassung fiel kein Fehler auf.
- Tests: Backend 2376 bestanden, 10 übersprungen (Live), Tools 187. Die bestehenden Freigabetests änderten nur, wie sie die Operation bauen.
- Kriterium 4 an „Nicht-Dinge“: Baustein `find_no_things.py`; eine Stelle im Ablauf (`_drop_no_things` in `AssignReferences.apply`); Grund `DropCause.NOT_A_THING`. Zur Verdrahtung gehören außerdem ein Konstruktorargument des Schritts und eines im Builder.
- `ApproveInitialWorld` und `ApproveStoryTurnChanges` rufen als Vorgabe noch selbst den Builder auf; das gehört zu `TASK-116`.
- mypy (Standard): keine Meldung in den neuen und umgebauten Dateien (alte Datei: 51). 10 Meldungen bleiben in den unveränderten Einzelregeln `follow_scene`, `find_body_part_items`, `fill_character_profile` und `redirect_duplicate_entities`.

### Decided

- Nichts Neues.

### Open

- Nichts.

## 2026-12-26 — Merge mit `main`

### Discussed

- Die Änderungen aus `TASK-125` an `replace_text_handles.py` und `fill_character_profile.py` liegen in `application/world_approval/`: Textfelder über `PROFILE_TEXT_FIELDS`, Geschlecht als `Gender`, die reine Spielrolle zählt nicht als Hintergrund.
- `ReplaceTextHandles` setzt die fünf Textfelder des Steckbriefs einzeln, damit mypy das Feld `Gender` ohne Ausnahme prüfen kann.
- Der Branch-Test zu `with_fields` setzt für das Geschlecht jetzt einen `Gender`-Wert statt freien Text.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Merge mit den Eigennamen

### Discussed

- `NameCharacters` aus `main` liegt in `application/world_approval/` und läuft in `AssignReferences` direkt nach dem Ersetzen der Handles. Damit gibt es eine zehnte Regel, die sich mit `None` weglassen lässt.
- Die neuen Bezeichnungen gehen über `AssignedReferences` und `BuildChangesRequest` an `BuildEntityChanges`.
- Die alte Bezeichnung als Alias kommt sonst aus der Umleitung. Ohne diese Regel ergänzt `AssignReferences` sie selbst, weil die Domain die Umbenennung sonst ablehnt. Ein Test zeigt das.
- Alte Fassung (`main`) und neue Fassung liefern auf 60 007 Vorschlägen dieselben Operationen, dasselbe Verworfene und dieselben Log-Einträge.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-114` ist abgeschlossen (Owner).

### Open

- Nichts.
