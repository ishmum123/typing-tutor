# Kid Terminal Typing Tutor

A simple, kid-friendly typing tutor that runs directly in the terminal with zero external dependencies. It starts with 6 guided finger-learning levels and continues into a 6-stage **Typing Speed Game** (Levels 7–12) that gradually removes training wheels and progresses from words to short sentences and full paragraphs.

## Features

### Part 1: Finger Lessons (Levels 1–6)
- **Color-coded QWERTY keyboard** highlighting the next key (plus opposite-hand `SHIFT` when capitals or punctuation are needed)
- **Live Left & Right Hand finger diagram** (`P R M I T` | `T I M R P`) with clear finger callouts
- **6 progressive lessons**:
  1. Home Row Heroes (`a s d f j k l ;`)
  2. Index Reach (`+ g h`)
  3. Top Row Adventure (`+ q w e r t y u i o p`)
  4. Bottom Row Safari (All A–Z letters)
  5. Number Ninja (Letters + `0–9`)
  6. Story Time (Capitals + `! ? . ,`)

### Part 2: Typing Speed Game (Levels 7–12)
Timed rocket race arcade challenges where helping materials fade out stage by stage:
- **Level 7 — Guided Rocket (45s, Words):** Finger hints + glowing keyboard + wrong-letter ignore ON
- **Level 8 — Turbo Trail (45s, Words):** Finger hints removed; glowing keyboard + wrong-letter ignore ON
- **Level 9 — Real Keys (45s, Words):** Key glow removed + **wrong-letter ignore OFF** (mistakes turn red; use `Backspace` to fix)
- **Level 10 — Pro Pilot (45s, Words):** All guides removed (no keyboard, no hints, `Backspace` enabled) with harder words, capitals & symbols
- **Level 11 — Sentence Sprint (60s, Short Sentences):** Full short sentences with spaces, capitals & punctuation, zero guides
- **Level 12 — Paragraph Pro (90s, Full Paragraphs):** Multi-sentence wrapped paragraphs, zero guides

## Run

```bash
python3 typing_tutor.py
```

## Tests

```bash
python3 -m unittest discover -v
```
