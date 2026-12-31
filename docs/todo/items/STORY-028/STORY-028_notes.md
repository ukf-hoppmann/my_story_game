# STORY-028 — Spiel online bereitstellen (Deployment)

## State

- Goal/Status: Das Spiel ist online, ein Spielzug klappt; Restpunkte offen. (2026-12-31)
- Next step: Restpunkte der Tasks 145 bis 148, dann Bilder-Einstellung (TASK-149). (2026-12-31)
- Open: Sicherung und Betrieb, Logmodus prod, TASK-149. (2026-12-31)
- Decided:
  - Es wird eine Story (Owner, 2026-12-31)
  - Anmeldung online über Auth0 (Owner, 2026-12-31)
  - Datenbank online bei Neon im Gratis-Tarif (Owner, 2026-12-31)
  - Backend bei Render, zuerst im Gratis-Tarif (Owner, 2026-12-31)
  - Eigene Domain von Anfang an (Owner, 2026-12-31)
  - `<Frontend-Domain>` für das Frontend (Render Static Site), `<Backend-Domain>` für das Backend (Owner, 2026-12-31)
  - Modelle online: Gemini (Owner, 2026-12-31)
  - Online zuerst ohne Bilder und Button; Bilder werden in den Einstellungen wählbar (Owner, 2026-12-31)
  - Bereitstellung wird von Hand ausgelöst (Owner, 2026-12-31)
  - Keine Übernahme lokaler Daten: online gelten die Standard-Prompts (Owner, 2026-12-31)
  - Für umzusetzende Schritte legt die KI passende Tasks an (Owner, 2026-12-31)
  - Nutzer sind zunächst der Owner und Eingeladene; Öffnen für mehr wird erst später geklärt (Owner, 2026-12-31)
- References: Code Backend/Dockerfile, compose.yaml, Backend/configs, Backend/src/story_game/api/config.py; Doku docs/techdocs/operations.md

State confirmed after entry 2026-12-31 — Keine Datenübernahme (518bb49b3ff7)

## 2026-12-31 — Themenplan

### Discussed

Themen in vorgeschlagener Reihenfolge:

1. Anmeldung: wo und wie
2. Datenbank: wo und wie
3. Backend: wo und wie
4. Frontend: wo und wie
5. Adressen: Domain oder Weiterleitung, Cookies
6. Modelle: Anbieter, Inhaltsregeln, Kosten
7. Geheimnisse und Konfiguration
8. Szenenbilder (Modal)
9. Ablauf: wann wird bereitgestellt, Zurückrollen
10. Daten: Sicherung, Übernahme der lokalen Spielstände
11. Zugang: wer darf spielen, Schutz vor Kosten durch Fremde, rechtliche Pflichten
12. Betrieb: Logs, Ausfälle bemerken, Gesamtbudget

Befunde aus dem Code, Stand 2026-12-31:

- Das Dockerfile des Backends lauscht fest auf Port 8000.
- Unbestätigte Spielvorschläge liegen im Arbeitsspeicher: nur eine Instanz; ein Neustart verwirft sie und bricht laufende Züge ab.
- Die Migrationen laufen beim Start (`STORY_GAME_AUTO_MIGRATE`).
- Ohne `STORY_GAME_AUTH_CLIENT_SECRET` startet das Backend nicht; nur für Keycloak gibt es ein Anbieterprofil.
- Die Realm-Datei enthält Testnutzer (auch `admin`) und ein bekanntes Secret.
- `llm.toml` nutzt für alle Aufgaben LM Studio auf dem eigenen Rechner; API-Keys werden nur aus `llm.secrets.toml` daneben gelesen.
- `app.toml` steht auf `mode = "debug"`, das Spieltexte protokolliert.
- Das Sitzungs-Cookie ist `SameSite=Lax`: Frontend und Backend brauchen dieselbe Site.

Zu Render (Dokumentation war nicht erreichbar, vor der Entscheidung prüfen):

- Die Gratis-Datenbank läuft nach 30 Tagen ab, der Gratis-Dienst schläft bei Inaktivität.
- Zwei `onrender.com`-Adressen gelten vermutlich als zwei Sites.

### Decided

- Render ist der Ausgangspunkt für das Backend, noch keine Entscheidung.

### Open

- Alle Themen der Liste.

## 2026-12-31 — Backend und Anmeldung

### Discussed

- Ob die Anmeldung vor dem Backend geklärt wird. Empfehlung: ja. Sie entscheidet über Umgebungsvariablen, einen möglichen zweiten Dienst mit Datenbank und die Kosten. Spiele hängen an Issuer und Subject: Ein späterer Wechsel trennt Nutzer von ihren Spielen.
- Keycloak behalten (selbst betrieben oder gehostet): kein Code; selbst betrieben braucht es Dienst, Datenbank und Pflege.
- Anderer OIDC-Anbieter: neues Profil in `infrastructure/auth/profiles.py`. Zu prüfen: RS256, Client-Secret im Token-Aufruf, Abmelde-Endpunkt mit `id_token_hint`, Rolle `admin` und Benutzername im ID-Token.
- Backend-Punkte: Port, nur eine Instanz, Neustart bricht laufende Züge ab, flüchtiges Dateisystem, lange Anfragen, Health-Check `/health`, Region wie die Datenbank.

### Decided

- Noch nichts.

### Open

- Anmeldung vor dem Backend klären (Empfehlung: ja).
- Wer darf online spielen: nur der Owner, Eingeladene oder offene Registrierung?

## 2026-12-31 — Nutzerkreis und Keycloak im Gratis-Tarif

### Discussed

- Keycloak im Gratis-Tarif von Render: nicht empfohlen. 512 MB sind für Keycloak sehr knapp (nicht getestet), der Dienst schläft nach 15 Minuten ein, und das Aufwachen überschreitet wahrscheinlich das Zeitlimit des Backends von 10 Sekunden. Es gibt nur eine Gratis-Datenbank, die nach 30 Tagen abläuft.
- Auth0: Das Backend ist für weitere Anbieter gebaut, ein Profil für Auth0 gibt es noch nicht. Zu prüfen: Rolle `admin` im ID-Token (per Action, ob im Gratis-Tarif möglich), Benutzername, Abmelde-Endpunkt, Registrierung abschalten.

### Decided

- Nutzer sind zunächst der Owner und Eingeladene (Owner). Mehr Nutzer sind jetzt nicht relevant.

### Open

- Anbieter: Auth0 ist im Gespräch, noch nicht bestätigt.

## 2026-12-31 — Anmeldung entschieden

### Discussed

- Auth0 gegenüber bezahltem Keycloak.

### Decided

- Online meldet man sich über Auth0 an (Owner).

### Open

- Vor der Umsetzung prüfen: Rollen im ID-Token im Gratis-Tarif, Abmelde-Endpunkt, Benutzername.
- Ob lokal Keycloak bleibt (Empfehlung: ja).
- Umsetzung in `TASK-143` und `TASK-144`.

## 2026-12-31 — Tasks

### Discussed

- Welche Schritte schon feststehen: nur die zu Auth0.

### Decided

- Die KI legt für umzusetzende Schritte passende Tasks an, wie es sinnvoll ist (Owner).

### Open

- Weitere Tasks folgen mit den Entscheidungen.

## 2026-12-31 — Datenbank

### Discussed

- Render Postgres gratis (läuft nach 30 Tagen ab), Render bezahlt, Neon gratis.
- Neon gratis laut Neon-FAQ: 1 GB je Projekt, 100 CU-Stunden und 5 GB Übertragung im Monat, Rechenleistung ruht nach 5 Minuten; Aufwachen laut Drittquellen unter wenigen Sekunden.

### Decided

- Datenbank bei Neon (Owner). Task `TASK-145`.

### Open

- Lokale Daten übernehmen oder leer starten (Empfehlung: leer).

## 2026-12-31 — Backend-Tarif

### Discussed

- Gratis (512 MB, schläft nach 15 Minuten, etwa 1 Minute Aufwachen) gegenüber Starter (etwa 7 $ im Monat). Speicherbedarf des Backends nicht gemessen.

### Decided

- Erst gratis testen (Owner). Task `TASK-146`.

### Open

- Modelle, Konfiguration und Ablauf der Bereitstellung.

## 2026-12-31 — Domain

### Discussed

- Start mit `onrender.com` und Weiterleitung gegenüber eigener Domain von Anfang an.
- Mit eigener Domain: eine Adresse mit Weiterleitung oder `app.` und `api.` ohne Weiterleitung.

### Decided

- Gleich eigene Domain (Owner). Task `TASK-147`.

### Open

- Welche Domain.
- Aufbau der Adressen (Empfehlung: `app.` und `api.`).
- Frontend als Render Static Site (Empfehlung, noch nicht bestätigt).

## 2026-12-31 — Adressen

### Discussed

- Domain des Owners: `<Domain>`. Eingerichtet ist noch nichts.

### Decided

- `<Frontend-Domain>` (Frontend, Render Static Site) und `<Backend-Domain>` (Backend), ohne Weiterleitung (Owner).

### Open

- Modelle, Konfiguration, Ablauf der Bereitstellung.

## 2026-12-31 — Frontend-Adresse und Modelle

### Discussed

- Die Modelle sind dem Owner vorerst nicht wichtig; Gemini steht schon in den Einstellungen.
- Eine leere Datenbank übernimmt zunächst die Vorgabe aus `llm.toml` (LM Studio): Online muss Gemini einmal gewählt werden, und der API-Key muss bei Render liegen.

### Decided

- Frontend unter `<Frontend-Domain>` statt `<Frontend-Domain>` (Owner).
- Online Gemini (Owner).

### Open

- Szenenbilder, Konfiguration, Ablauf der Bereitstellung.

## 2026-12-31 — Szenenbilder

### Discussed

- Heute: `scene_image.enabled` in `app.toml` schaltet alles ab (Neustart nötig, Button verschwindet); die Automatik alle x Züge ist in den Einstellungen wählbar; den Button allein kann man nicht abschalten.

### Decided

- Online zuerst ohne Bilder. Zum Deployen wird wählbar: ganz aus, Button, alle x Züge oder beides (Owner). Task `TASK-149`.

### Open

- Ob der Hauptschalter in `app.toml` daneben bleibt (Frage der Umsetzung).

## 2026-12-31 — Ablauf der Bereitstellung

### Discussed

- Von Hand gegenüber automatisch bei jedem Stand auf `main`; dort landen auch Backlog-Änderungen, und jede Bereitstellung bricht laufende Züge ab.

### Decided

- Von Hand auslösen (Owner).

### Open

- Lokale Daten übernehmen oder leer starten.

## 2026-12-31 — Lokale Daten

### Discussed

- Leer starten oder lokale Daten übernehmen. `story-starter clean` löscht das ganze Volume, also auch bearbeitete Prompts und Einstellungen; eine Übernahme nur dieser Daten gibt es noch nicht.

### Decided

- Prompts, Modellwahl und ähnliche Einstellungen übernehmen, keine Spielstände (Owner). Task `TASK-150`.

### Open

- Sicherung und Betrieb.

## 2026-12-31 — Keine Datenübernahme

### Discussed

- TASK-150 behalten oder verwerfen. Die Standard-Prompts bringt das Backend selbst mit; Einstellungen und Bildkatalog sind in der Oberfläche setzbar.

### Decided

- TASK-150 verworfen, nicht mehr erforderlich für die Story (Owner).

### Open

- Sicherung und Betrieb.
