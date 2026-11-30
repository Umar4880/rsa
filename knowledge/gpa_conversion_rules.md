# GPA, Grade & Credit Conversion Rules

Deterministic reference formulas for normalizing international grades into 4.0, German Bavarian, and ECTS scales without fabricating official transcript values.

---

## 1. Golden Rule: Raw vs. Normalized Reporting

- **Always store both** `gpa_raw` (exact transcript number + official scale) and `gpa_normalized` in `workspace/student_profile.yaml`.
- On university application portals and CVs, **always display the original transcript grade first** (e.g., `3.82 / 4.00` or `84.5% (First Class)`), optionally followed by a clearly labeled equivalent (`Bavarian equiv. ~1.2`). Never present a converted estimate as an official transcript value.

---

## 2. German Modified Bavarian Formula (*Modifizierte Bayerische Formel*)

Used by German universities, uni-assist, and DAAD to convert foreign grades to the German `1.0` (best) to `4.0` (minimum passing) scale (`4.1–5.0` = fail):

```text
Bavarian Grade = 1 + 3 * ((N_max - N_student) / (N_max - N_min))