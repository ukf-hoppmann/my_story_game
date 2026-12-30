# NEW-anmeldung-entkoppeln — Anmeldung über das Backend, Anbieter austauschbar

## State

- Goal/Status: Das Backend meldet an und hält die Sitzung; geplant, noch nicht begonnen; Spec aktuell. (2026-12-30)
- Next step: Offene Punkte klären und Umsetzung durch den Owner freigeben lassen. (2026-12-30)
- Open:
  - Dauer der Sitzung: 12 Stunden ohne Nutzung, höchstens 7 Tage? (2026-12-30)
  - Zwei Regeländerungen aus der Spec (Regel 10, Scope `persistence`) (2026-12-30)
  - Alte Variablen `STORY_GAME_KEYCLOAK_*`: Startabbruch mit Hinweis statt Übergangszeit? (2026-12-30)
- Decided:
  - Keycloak bleibt einziger Anbieter, ein zweiter erst bei Bedarf (Owner, 2026-12-30)
  - Sitzung im Backend statt Token im Browser (Owner, 2026-12-30)
  - Abgemeldet zeigt das Frontend „abgemeldet“; erst der Klick auf „Anmelden“ startet die Anmeldung (Owner, 2026-12-30)
- References: Spec NEW-anmeldung-entkoppeln_spec.md

State confirmed after entry 2026-12-30 — Sitzung im Backend (c2b34e187e2b)

## 2026-12-30 — Anlage und Planung

### Discussed

- Anlass: Für ein Hosting kam Auth0 ins Gespräch. Frage des Owners: Lässt sich die Anmeldung so bauen, dass nur der Anbieter ausgetauscht wird, wie bei Datenbank und Sprachmodellen?
- Codebefund: Der Spielkern ist neutral. Gebunden sind Token-Prüfer, Einstellungen und `keycloak-js`.
- Erwogen: (a) direkt auf Auth0 umbauen, (b) entkoppeln und gleich beide Anbieter bauen, (c) erst entkoppeln, zweiter Anbieter bei Bedarf. (a) tauscht nur eine Bindung gegen eine andere; (b) lässt sich ohne Auth0-Konto nicht echt prüfen. Empfehlung: (c).
- Herkunft von Name und Admin-Recht im Frontend: selbst aus dem Token lesen oder vom Backend holen. Selbst lesen hielte das Anbieterwissen an zwei Stellen. Empfehlung: Backend-Endpunkt.
- Alte Variablen: weiter annehmen, still ignorieren oder Start abbrechen. Still ignorieren führt zu 401 ohne erkennbaren Grund; weiter annehmen hält zwei Namen. Empfehlung: abbrechen und den neuen Namen nennen.
- Nebenfund: Eine leere Audience soll laut Doku die Prüfung abschalten, lehnt aber jedes Token ab. Wird hier mit behoben.
- Ein Anbieterwechsel ändert Issuer und Subject. Spielstände bräuchten dann eine Zuordnung; das gehört zum zweiten Anbieter, nicht hierher.

### Decided

- Schritt 1 (entkoppeln, nur Keycloak) als Backlog-Eintrag mit Spec anlegen (Owner).

### Open

- Verhalten beim Abmelden in einem anderen Tab.
- Umgang mit den alten Variablen.

## 2026-12-30 — Sitzung im Backend

### Discussed

- Auslöser war die Frage, warum ein zweiter Tab nach dem Abmelden weiterarbeiten kann. Das Backend speichert kein Token; ein ausgestelltes gilt bis zum Ablauf.
- Erwogen: (a) Token im Browser mit kurzer Laufzeit und Nachricht an andere Tabs, (b) Abfrage beim Anbieter bei jeder Anfrage, (c) Sitzung im Backend mit Cookie. (a) ist kleiner, lässt Tokens aber im Browser; (b) macht jede Anfrage vom Anbieter abhängig; (c) kostet Sitzungstabelle, Endpunkte und Schutz vor gefälschten Anfragen, dafür wirkt Abmelden sofort und das Frontend kennt den Anbieter nicht. Empfehlung: (c), weil Hosting und Anbieterwechsel geplant sind.
- Tokens des Anbieters aufbewahren oder verwerfen: Das Backend ruft beim Anbieter nichts ab und braucht nur das ID-Token für die Abmeldung. Empfehlung: Rest verwerfen. Nachteil: Eine entzogene Rolle wirkt erst bei der nächsten Anmeldung.
- Regel 10 verlangt für entfernbare Daten erst Archiv, dann Löschen. Für Sitzungen passt das nicht; Vorschlag für eine Ausnahme in der Spec.

### Decided

- (c) Sitzung im Backend (Owner). Ziel, Kriterien und Spec sind darauf umgeschrieben; der Ansatz mit `oidc-client-ts` ist verworfen.
- Das Frontend zeigt den abgemeldeten Zustand und leitet nicht von selbst weiter (Owner).

### Open

- Open from 2026-12-30 (Verhalten beim Abmelden in einem anderen Tab) resolved: Die Sitzung endet im Backend, damit für alle Tabs.
- Dauer der Sitzung, Regeländerungen, Umgang mit den alten Variablen.
