# TASK-120 — Automatische Prüfung bei jedem Push einrichten (Spec)

- GitHub Actions bei jedem Push auf `main` und `claude/*`.
- Drei parallele Prüfungen:
  1. Backend-Tests mit PostgreSQL. Werden Persistenztests übersprungen, ist der Lauf rot.
  2. Typprüfung Backend (sobald `TASK-119` fertig ist).
  3. Frontend: Typen, Lint, Tests.
- Live-Tests gegen LM Studio und Modal laufen nicht mit.
- Nur Meldung, keine Sperre. Nur Leserechte, keine Zugangsdaten.
- Fehlt der Sitzung das Recht, die Datei zu pushen, bekommt der Owner sie zum Einspielen.
