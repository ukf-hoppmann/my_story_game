# TASK-040 — Bildprompt-Stil pro Bildmodell-Profil steuern

## State

- Goal/Status: Abgelehnt: der Inhalt ist von `NEW-bild-steuerung` abgedeckt.
- Next step: Keiner.
- Open: Keine.
- Decided:
  - Geprüft: Stil je Modell über `prompt_style`, Negativ-Prompt in der Admin-Einstellung (nur bei Guidance über 0), Wortlimit über die bestehende Konfiguration; abgelehnt (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec)

State confirmed after entry 2026-12-17 — Prüfung und Ablehnung (a0c6be9c7522)

## 2026-12-17 — Prüfung und Ablehnung

### Discussed

- Kriterium: Modellprofile (Stil, maximale Wortzahl, Negativ-Prompt) konfigurierbar und je Modell angewendet.
- Abdeckung: Stil je Modell als `prompt_style` im Katalog (Aufgabe je Stil im Prompt-Paket); Negativ-Prompt in der Admin-Einstellung zum gewählten Modell; Wortlimit global (`compact_prompt_max_words`), nur für den kurzen Stil relevant. Lücke: kein Wortlimit je Modell, bewusst nicht gebaut.

### Decided

- Ablehnen, weil nichts Wesentliches fehlt (Owner-Anweisung vom 2026-12-17, siehe Notes der Story).

### Open

- Keine.
