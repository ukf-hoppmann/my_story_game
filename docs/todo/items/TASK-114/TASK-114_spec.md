# TASK-114 — Freigabe der Weltänderungen in eigene Schritte teilen (Spec)

## Ziel

`ApproveWorldChanges` zeigt nur noch die Reihenfolge der Freigabe. Die Arbeit machen fünf Schritte und die Einzelregeln; alle werden übergeben. Verhalten im Spiel unverändert, `story-turn` Regel 4 gilt weiter.

## Aufbau (`application/world_approval/`)

| Schritt | Aufgabe | darin enthaltene Regeln |
|---|---|---|
| 1. Zuordnen | Namen und Kürzel auflösen, aussortieren, umleiten | Kürzel in Texten, Körperteile, noch Benutztes, Doppelte umleiten, Nicht-Dinge, der Szene folgen |
| 2. Bauen | aus jedem Eintrag eine Änderung, eine Funktion je Art | Zustände anwenden, Steckbrief füllen |
| 3. Gruppieren | was nur zusammen gilt | letzten Ort behalten |
| 4. Anwenden | auf eine Arbeitskopie, Ungültiges, Widersprüche und Abhängiges weglassen | Gleiches nicht doppelt, Szenenfakten beenden |
| 5. Berichten | was wegfiel oder bereinigt wurde | — |

- Eine Builder-Funktion baut die Standardzusammenstellung mit allen Regeln; Spielstart und Zug benutzen sie gemeinsam.
- „Nicht-Dinge aussortieren“ wird ein eigener Baustein.

## Weglassen und Austauschen

- Weglassbar in der Verdrahtung: Kürzel in Texten, Körperteile, noch Benutztes, Doppelte umleiten, Nicht-Dinge, der Szene folgen, letzten Ort behalten, Gleiches nicht doppelt, Szenenfakten beenden.
- Nur austauschbar: Zustände anwenden, Steckbrief füllen, die fünf Schritte.
- Fest: Reihenfolge, Prüfung gegen die Regeln der Welt, Weglassen von Abhängigem.
- Kein Schalter zur Laufzeit und keine Einstellung. Eine Regel im Spiel wegzulassen ist eine Änderung von `story-turn` Regel 4 mit Freigabe des Owners.

## Neue Regel hinzufügen

Eigener Baustein, eine Zeile im passenden Schritt, ein Grund in `DropCause` oder `CleanCause`.

## Absicherung

- Die bestehenden Freigabetests bleiben inhaltlich unverändert.
- Während des Umbaus laufen alte und neue Fassung mit denselben zufälligen Vorschlägen gegeneinander (nicht Teil des Projekts).
- Je weglassbarer Regel ein Test ohne sie.
