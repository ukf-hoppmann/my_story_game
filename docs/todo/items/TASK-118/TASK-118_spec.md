# TASK-118 — Architekturtests auf die Bauregeln ausweiten (Spec)

## Tests in `Backend/tests/architecture/`

1. Jede Operation hat `apply` mit genau einer typisierten Anfrage und dem Ergebnis `Success` oder `Success | Failure`. Ein bestimmter Name der Anfrage wird nicht verlangt.
2. Keine Operation erzeugt eine andere. Builder-Funktionen dürfen das.
3. Eine Anfrage mit `run_id` enthält die Identität des Aufrufers. Ausnahmen, die nur innerhalb einer geprüften Operation laufen, stehen in einer begründeten Liste.
4. Die Infrastruktur importiert nichts aus der API. Relative Importe über Schichtgrenzen werden erkannt.

Jeder Test wird an einem absichtlichen Verstoß geprüft. Der Scope-Test entsteht mit `TASK-113`.
