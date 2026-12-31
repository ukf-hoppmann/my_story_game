# STORY-028 — Spiel online bereitstellen (Deployment)

## State

- Goal/Status: Offen, Themen gesammelt, noch nichts entschieden. (2026-12-31)
- Next step: Die Themen einzeln besprechen, zuerst die Anmeldung. (2026-12-31)
- Open: Backend, Frontend, Datenbank, Anmeldung und die weiteren Themen. (2026-12-31)
- Decided:
  - Es wird eine Story (Owner, 2026-12-31)
- References: Code Backend/Dockerfile, compose.yaml, Backend/configs, Backend/src/story_game/api/config.py; Doku docs/techdocs/operations.md

State confirmed after entry 2026-12-31 — Themenplan (719cb8811ac2)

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
