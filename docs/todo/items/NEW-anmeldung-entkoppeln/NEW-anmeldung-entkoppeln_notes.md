# NEW-anmeldung-entkoppeln — Anmeldung vom Anbieter entkoppeln, Keycloak bleibt

## State

- Goal/Status: Geplant, noch nicht begonnen; Spec aktuell. (2026-12-30)
- Next step: Offene Punkte klären und Umsetzung durch den Owner freigeben lassen. (2026-12-30)
- Open:
  - Abmelden in einem anderen Tab wirkt erst beim nächsten Erneuern des Tokens: so lassen? (2026-12-30)
  - Alte Variablen `STORY_GAME_KEYCLOAK_*`: Startabbruch mit Hinweis statt Übergangszeit? (2026-12-30)
- Decided:
  - Erst entkoppeln, Keycloak bleibt einziger Anbieter (Owner, 2026-12-30)
- References: Spec NEW-anmeldung-entkoppeln_spec.md

State confirmed after entry 2026-12-30 — Anlage und Planung (0f2e61f25322)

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
