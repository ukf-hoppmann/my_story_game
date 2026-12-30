# TASK-141 — Anmeldung über das Backend, Anbieter austauschbar

## State

- Goal/Status: Das Backend meldet an und hält die Sitzung; abgeschlossen. (2026-12-30)
- Next step: None (2026-12-30)
- Open: None (2026-12-30)
- Decided:
  - Keycloak bleibt einziger Anbieter, ein zweiter erst bei Bedarf (Owner, 2026-12-30)
  - Sitzung im Backend statt Token im Browser (Owner, 2026-12-30)
  - Ohne Sitzung: geschützte Seite öffnet direkt die Anmeldung; endet die Sitzung bei offener Seite, erscheint die Startseite (Owner, 2026-12-30)
  - Frontend und Backend unter einer Adresse, Schutz vor einer Anmeldeschleife (Owner, 2026-12-30)
  - Sitzung endet nach 12 Stunden ohne Nutzung, spätestens nach 7 Tagen (Owner, 2026-12-30)
  - Alte Variablen `STORY_GAME_KEYCLOAK_*` brechen den Start ab (Owner, 2026-12-30)
  - Regel 10 und Scope `persistence` um die Sitzungen ergänzt (Owner, 2026-12-30)
- References: Spec TASK-141_spec.md

State confirmed after entry 2026-12-30 — Abschluss (d32304a44501)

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

## 2026-12-30 — Umsetzung

### Discussed

- Offener Punkt Issuer: Das ID-Token trägt auch beim Abruf über die interne Adresse die Browser-Adresse; mit Keycloak 26.0.8 geprüft. `KC_HOSTNAME` ist nicht nötig.
- Nebenfund beim Test mit nginx: Die Abmeldeadresse von Keycloak enthält das ID-Token und stand im Zugriffslog. nginx lässt sie jetzt ebenso weg wie die Rückkehradresse.
- Ein Tab fragt die Sitzung zusätzlich neu ab, wenn er den Fokus bekommt. So zeigt er „abgemeldet“, bevor jemand etwas anklickt.
- Geprüft mit echtem Keycloak, nginx und Chromium: Anmelden mit Rückkehr zur vorherigen Seite, vorhandenes Spiel sichtbar, Neuladen, Abmelden mit zwei Tabs (altes Cookie bekommt 401), Einstellungen mit und ohne Rolle, Neustart des Backends, fremder `Origin` (403). Nicht geprüft: der Compose-Stack selbst (kein Docker in der Umgebung) und das Anlegen des Clients von Hand in der Admin-Konsole.

### Decided

- Spec, Dauer der Sitzung, Abbruch bei alten Variablen und beide Regeländerungen freigegeben: „Task so umsetzen“ (Owner).

### Open

- Open from 2026-12-30 (Dauer der Sitzung, Regeländerungen, alte Variablen) resolved: wie vorgeschlagen freigegeben.

## 2026-12-30 — Altes Verhalten ohne Sitzung

### Discussed

- Der Owner meinte mit „abgemeldet“ nur den Knopf oben rechts, keine eigene Seite.
- Erwogen: (a) geschützte Seite öffnet direkt die Anmeldung, bei Ende der Sitzung erscheint die Startseite, (b) immer nur die Startseite. Bei (b) täte ein Klick auf „Geschichte starten“ scheinbar nichts. Empfehlung: (a).
- Geprüft mit echtem Keycloak, nginx und Chromium auf dem Stand von `main`: Klick auf der Startseite, Zurück im Browser, Rückkehr zur gewünschten Seite, Abmelden mit zwei Tabs, Knopf oben rechts, Admin-Seite.

### Decided

- (a) (Owner). Kriterium 2 und Spec sind angepasst; die Seite „Du bist abgemeldet“ entfällt.

## 2026-12-30 — Anmeldeschleife in DuckDuckGo

### Discussed

- Der Owner meldet: Firefox geht, DuckDuckGo lädt nach der Anmeldung endlos neu.
- Wahrscheinliche Ursache: WebKit am Mac kann jede Subdomain von `.localhost` als eigene Website werten; der Tracking-Schutz hält dann das Cookie von `backend.storygame.localhost` zurück. Nachgestellt mit WebKitGTK, dessen Domain-Regel auf das Mac-Verhalten umgestellt war. Apples Domain-Liste ist nicht einsehbar, DuckDuckGo selbst wurde nicht getestet.
- Erwogen: (a) Cookie mit `Domain=storygame.localhost`, (b) eine gemeinsame Adresse für Seite und API. (a) half im nachgestellten WebKit nicht und gäbe das Cookie auch an Keycloak. Empfehlung: (b), dazu ein Schutz vor der Schleife bei jeder Ursache.

### Decided

- (b) mit Schleifenschutz (Owner). `backend.storygame.localhost` bleibt für Swagger und direkte Aufrufe.

## 2026-12-30 — Abschluss

### Decided

- Die Anmeldung klappt beim Owner nach der Korrektur auch in DuckDuckGo; Task als erledigt bestätigt (Owner).
