# Kid Terminal Typing Tutor

A simple, kid-friendly typing tutor that runs directly in the terminal with zero external dependencies. It shows a live color-coded QWERTY keyboard and a Left/Right hand diagram so kids can see **which finger** to use for every key.

## Features

- **Color-coded QWERTY keyboard** highlighting the next key (plus opposite-hand `SHIFT` when capitals or punctuation are needed)
- **Live Left & Right Hand finger diagram** (`P R M I T` | `T I M R P`) with clear finger callouts
- **6 progressive levels**:
  1. Home Row Heroes (`a s d f j k l ;`)
  2. Index Reach (`+ g h`)
  3. Top Row Adventure (`+ q w e r t y u i o p`)
  4. Bottom Row Safari (All A–Z letters)
  5. Number Ninja (Letters + `0–9`)
  6. Story Time (Capitals + `! ? . ,`)
- **Kid-friendly feedback** with progress bar, WPM, accuracy, streak counter, and 1–3 star rewards

## Run

```bash
python3 typing_tutor.py
```

## Tests

```bash
python3 -m unittest discover -v
```
