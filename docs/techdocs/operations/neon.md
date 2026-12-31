# Neon (Online-Datenbank)

Online liegt die Datenbank bei [Neon](https://neon.com) im Gratis-Tarif; lokal
bleibt PostgreSQL aus `compose.yaml`.

## Einrichten

1. Projekt anlegen: Postgres **16**, Region **AWS Frankfurt**.
2. Unter *Connect* **Connection pooling ausschalten** und die Adresse kopieren.
   Sie enthält das Passwort und gehört nur in den Passwortmanager und als
   `STORY_GAME_POSTGRES_DSN` zum Betrieb, nie ins Repository.

## Tabellen anlegen

Das Backend wendet die Migrationen beim Start selbst an
(`STORY_GAME_AUTO_MIGRATE`). Vorab prüfen lässt sich die Verbindung mit dem
lokal gebauten Image; die Zeile wartet auf die Adresse und zeigt sie nicht an
(fish):

```bash
read -s -gx STORY_GAME_POSTGRES_DSN; docker run --rm -e STORY_GAME_POSTGRES_DSN story-game-backend python -m story_game.infrastructure.persistence.postgres.migrate; and echo Fertig; set -e STORY_GAME_POSTGRES_DSN
```

## Grenzen des Gratis-Tarifs

Stand laut [Neon FAQ](https://neon.com/faqs/free-plan-limits-and-quotas) vom
2026-12-31: 1 GB Speicher je Projekt, 100 CU-Stunden und 5 GB Übertragung im
Monat; die Rechenleistung ruht nach 5 Minuten ohne Anfragen, die Daten bleiben.
Szenenbilder liegen in der Datenbank und verbrauchen den Speicher am schnellsten.
