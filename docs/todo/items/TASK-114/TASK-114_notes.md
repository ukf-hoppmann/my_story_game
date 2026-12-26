# TASK-114 — Freigabe der Weltänderungen in eigene Schritte teilen

## State

- Goal/Status: Schnitt und weglassbare Regeln vom Owner bestätigt, nicht begonnen. (2026-12-26)
- Next step: Umsetzen, sobald alle Tasks der Story besprochen sind. (2026-12-26)
- Open: nichts
- Decided:
  - Schnitt in fünf Schritte als Composite, neun Aufräumregeln einzeln weglassbar (Owner, 2026-12-26)
  - Umsetzung jetzt, vor `TASK-107` (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-114_spec.md; `docs/development/architecture.md` Regel 1, `story-turn` Regel 4; STORY-024, TASK-064 (gleiches Vorgehen bei den Szenenbildern)

State confirmed after entry 2026-12-26 — Bestätigt (e5a4e2862cce)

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
