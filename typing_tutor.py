#!/usr/bin/env python3
"""Kid-friendly terminal typing tutor with live finger & keyboard guidance."""

from __future__ import annotations

import os
import random
import select
import shutil
import sys
import termios
import time
import tty
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ANSI color helpers (standard 16/bright colors for broad terminal compatibility)
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

FG_BLACK = "\033[30m"
FG_RED = "\033[91m"
FG_GREEN = "\033[92m"
FG_YELLOW = "\033[93m"
FG_BLUE = "\033[94m"
FG_MAGENTA = "\033[95m"
FG_CYAN = "\033[96m"
FG_WHITE = "\033[97m"
FG_GRAY = "\033[90m"

BG_RED = "\033[41m"
BG_GREEN = "\033[42m"
BG_YELLOW = "\033[43m"
BG_BLUE = "\033[44m"
BG_MAGENTA = "\033[45m"
BG_CYAN = "\033[46m"
BG_BRIGHT_GREEN = "\033[102m"
BG_BRIGHT_YELLOW = "\033[103m"
BG_BRIGHT_BLUE = "\033[104m"
BG_BRIGHT_MAGENTA = "\033[105m"
BG_BRIGHT_CYAN = "\033[106m"
BG_DARK_GRAY = "\033[100m"


@dataclass(frozen=True)
class FingerInfo:
    code: str
    label: str
    hand: str  # "left", "right", "thumb"
    fg: str
    bg: str
    color_name: str


FINGERS: Dict[str, FingerInfo] = {
    "LP": FingerInfo("LP", "Left Pinky", "left", FG_MAGENTA, BG_BRIGHT_MAGENTA, "Pink"),
    "LR": FingerInfo("LR", "Left Ring", "left", FG_BLUE, BG_BRIGHT_BLUE, "Blue"),
    "LM": FingerInfo("LM", "Left Middle", "left", FG_CYAN, BG_BRIGHT_CYAN, "Cyan"),
    "LI": FingerInfo("LI", "Left Index", "left", FG_GREEN, BG_BRIGHT_GREEN, "Green"),
    "TH": FingerInfo("TH", "Thumb (Either)", "thumb", FG_YELLOW, BG_BRIGHT_YELLOW, "Yellow"),
    "RI": FingerInfo("RI", "Right Index", "right", FG_GREEN, BG_BRIGHT_GREEN, "Green"),
    "RM": FingerInfo("RM", "Right Middle", "right", FG_CYAN, BG_BRIGHT_CYAN, "Cyan"),
    "RR": FingerInfo("RR", "Right Ring", "right", FG_BLUE, BG_BRIGHT_BLUE, "Blue"),
    "RP": FingerInfo("RP", "Right Pinky", "right", FG_MAGENTA, BG_BRIGHT_MAGENTA, "Pink"),
}

# Map base (unshifted) key labels to finger codes
KEY_TO_FINGER: Dict[str, str] = {
    # Number row
    "`": "LP", "1": "LP", "2": "LR", "3": "LM", "4": "LI", "5": "LI",
    "6": "RI", "7": "RI", "8": "RM", "9": "RR", "0": "RP", "-": "RP", "=": "RP",
    # Top row
    "q": "LP", "w": "LR", "e": "LM", "r": "LI", "t": "LI",
    "y": "RI", "u": "RI", "i": "RM", "o": "RR", "p": "RP", "[": "RP", "]": "RP", "\\": "RP",
    # Home row
    "a": "LP", "s": "LR", "d": "LM", "f": "LI", "g": "LI",
    "h": "RI", "j": "RI", "k": "RM", "l": "RR", ";": "RP", "'": "RP",
    # Bottom row
    "z": "LP", "x": "LR", "c": "LM", "v": "LI", "b": "LI",
    "n": "RI", "m": "RI", ",": "RM", ".": "RR", "/": "RP",
    # Modifiers & space
    "LSHIFT": "LP",
    "RSHIFT": "RP",
    " ": "TH",
}

SHIFT_CHAR_TO_BASE: Dict[str, str] = {
    "~": "`", "!": "1", "@": "2", "#": "3", "$": "4", "%": "5",
    "^": "6", "&": "7", "*": "8", "(": "9", ")": "0", "_": "-", "+": "=",
    "{": "[", "}": "]", "|": "\\", ":": ";", '"': "'", "<": ",", ">": ".", "?": "/",
}


@dataclass(frozen=True)
class Level:
    id: int
    title: str
    badge: str
    description: str
    prompts: Tuple[str, ...]


LEVELS: Tuple[Level, ...] = (
    Level(
        id=1,
        title="Home Row Heroes",
        badge="a s d f  j k l ;",
        description="Learn where your fingers rest! Easy home-row letters.",
        prompts=(
            "aaa sss ddd fff jjj kkk lll ;;;",
            "asdf jkl; fjdk slaj",
            "sad dad lad ask all fall",
            "salad flask dads ask all lads",
            "a sad lad; a dad falls",
        ),
    ),
    Level(
        id=2,
        title="Index Reach (G & H)",
        badge="+ g h",
        description="Stretch your index fingers just one key inward for G and H.",
        prompts=(
            "fgf jhj ggg hhh fgh jhg",
            "had glad half flash dash",
            "hash glass flag hall shall",
            "a glad dad had half a salad",
            "dash half; a flash falls",
        ),
    ),
    Level(
        id=3,
        title="Top Row Adventure",
        badge="+ q w e r t y u i o p",
        description="Reach up to the top row with fun, easy words!",
        prompts=(
            "tree star kite rope deer",
            "quiet owl plays at dusk",
            "red apples float like stars",
            "two puppies play with frogs",
            "write your story with joy",
        ),
    ),
    Level(
        id=4,
        title="Bottom Row Safari",
        badge="All A-Z Letters",
        description="Full alphabet! Animals and adventures across all rows.",
        prompts=(
            "happy zebra jumps over rocks",
            "little bunny naps in clover",
            "five bright ducks swim quick",
            "cozy foxes watch the moon",
            "brave kids explore big caves",
        ),
    ),
    Level(
        id=5,
        title="Number Ninja",
        badge="Letters + 0-9",
        description="Reach up to the number row without losing your place!",
        prompts=(
            "1 2 3 4 5 6 7 8 9 0",
            "3 cats and 4 dogs ran 5 miles",
            "room 10 has 28 red crayons",
            "count 7 stars and 9 moons",
            "page 42 has 65 fun stickers",
        ),
    ),
    Level(
        id=6,
        title="Story Time (Shift & Punctuation)",
        badge="Capitals + ! ? . ,",
        description="Use your opposite pinky for Shift to make capital letters!",
        prompts=(
            "Hello! My dog loves to jump.",
            "Can you see the bright moon?",
            "Wow, that green frog is fast!",
            "Sam and Mia bake ten cakes.",
            "Great job! Keep typing today.",
        ),
    ),
)


KEYBOARD_ROWS: Tuple[Tuple[Tuple[str, str], ...], ...] = (
    (
        ("`", "`"), ("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"), ("5", "5"),
        ("6", "6"), ("7", "7"), ("8", "8"), ("9", "9"), ("0", "0"), ("-", "-"), ("=", "="),
    ),
    (
        ("q", "Q"), ("w", "W"), ("e", "E"), ("r", "R"), ("t", "T"),
        ("y", "Y"), ("u", "U"), ("i", "I"), ("o", "O"), ("p", "P"),
        ("[", "["), ("]", "]"), ("\\", "\\"),
    ),
    (
        ("a", "A"), ("s", "S"), ("d", "D"), ("f", "F"), ("g", "G"),
        ("h", "H"), ("j", "J"), ("k", "K"), ("l", "L"), (";", ";"), ("'", "'"),
    ),
    (
        ("LSHIFT", "SHIFT"),
        ("z", "Z"), ("x", "X"), ("c", "C"), ("v", "V"), ("b", "B"),
        ("n", "N"), ("m", "M"), (",", ","), (".", "."), ("/", "/"),
        ("RSHIFT", "SHIFT"),
    ),
)

ROW_INDENTS = ("", "  ", "   ", "")


def resolve_char(ch: str) -> Tuple[str, FingerInfo, Optional[str], Optional[FingerInfo]]:
    """Return (base_key, primary_finger, shift_key_or_none, shift_finger_or_none)."""
    if ch == " ":
        return " ", FINGERS["TH"], None, None

    needs_shift = False
    if ch in SHIFT_CHAR_TO_BASE:
        base = SHIFT_CHAR_TO_BASE[ch]
        needs_shift = True
    elif "A" <= ch <= "Z":
        base = ch.lower()
        needs_shift = True
    else:
        base = ch

    finger_code = KEY_TO_FINGER.get(base, "RI")
    primary = FINGERS[finger_code]

    if not needs_shift:
        return base, primary, None, None

    # Opposite-hand pinky presses Shift
    if primary.hand == "left":
        return base, primary, "RSHIFT", FINGERS["RP"]
    return base, primary, "LSHIFT", FINGERS["LP"]


def clear_screen() -> None:
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def hide_cursor() -> None:
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def show_cursor() -> None:
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


def read_key() -> str:
    """Read a single keypress, decoding common escape sequences."""
    fd = sys.stdin.fileno()
    ch = os.read(fd, 1).decode("utf-8", errors="ignore")
    if ch == "\x1b":
        # Check briefly for arrow key sequence
        rlist, _, _ = select.select([fd], [], [], 0.03)
        if rlist:
            seq = os.read(fd, 2).decode("utf-8", errors="ignore")
            return "\x1b" + seq
    return ch


def format_key_cap(
    key_id: str,
    label: str,
    active_base: str,
    active_shift: Optional[str],
    is_home_bump: bool = False,
) -> str:
    finger = FINGERS[KEY_TO_FINGER[key_id]]
    is_active = key_id == active_base or (active_shift is not None and key_id == active_shift)

    if key_id in ("LSHIFT", "RSHIFT"):
        text = f" {label} "
    elif is_home_bump:
        text = f" {label}\u0332 "  # underline hint for F / J home bumps
    else:
        text = f" {label} "

    if is_active:
        return f"{finger.bg}{FG_BLACK}{BOLD}[{text}]{RESET}"
    return f"{finger.fg}[{text}]{RESET}"


def render_keyboard(active_base: str, active_shift: Optional[str]) -> List[str]:
    lines: List[str] = []
    for idx, row in enumerate(KEYBOARD_ROWS):
        caps = []
        for key_id, label in row:
            bump = key_id in ("f", "j")
            caps.append(format_key_cap(key_id, label, active_base, active_shift, bump))
        lines.append(ROW_INDENTS[idx] + " ".join(caps))

    space_active = active_base == " "
    if space_active:
        space_bar = f"{FINGERS['TH'].bg}{FG_BLACK}{BOLD}[        SPACE        ]{RESET}"
    else:
        space_bar = f"{FINGERS['TH'].fg}[        SPACE        ]{RESET}"
    lines.append("              " + space_bar)
    return lines


def render_hands(primary: FingerInfo, shift_finger: Optional[FingerInfo]) -> List[str]:
    active_codes = {primary.code}
    if shift_finger is not None:
        active_codes.add(shift_finger.code)

    def tag(code: str, short: str) -> str:
        f = FINGERS[code]
        if code in active_codes:
            return f"{f.bg}{FG_BLACK}{BOLD} ▲{short}▲ {RESET}"
        return f"{f.fg}  {short}   {RESET}"

    left_fingers = "".join([
        tag("LP", "P"),
        tag("LR", "R"),
        tag("LM", "M"),
        tag("LI", "I"),
        tag("TH", "T"),
    ])
    right_fingers = "".join([
        tag("TH", "T"),
        tag("RI", "I"),
        tag("RM", "M"),
        tag("RR", "R"),
        tag("RP", "P"),
    ])

    return [
        f"  {DIM}LEFT HAND{RESET}                           {DIM}RIGHT HAND{RESET}",
        f"  {left_fingers}   {right_fingers}",
        f"  {DIM}(Pinky Ring Mid Idx Thumb)          (Thumb Idx Mid Ring Pinky){RESET}",
    ]


def render_prompt_line(prompt: str, cursor_idx: int, had_error_on_char: bool) -> str:
    parts: List[str] = []
    for i, ch in enumerate(prompt):
        display_ch = "·" if ch == " " else ch
        if i < cursor_idx:
            parts.append(f"{FG_GREEN}{BOLD}{display_ch}{RESET}")
        elif i == cursor_idx:
            bg = BG_RED if had_error_on_char else BG_BRIGHT_YELLOW
            parts.append(f"{bg}{FG_BLACK}{BOLD}{display_ch}{RESET}")
        else:
            parts.append(f"{FG_GRAY}{display_ch}{RESET}")
    return "".join(parts)


def render_progress_bar(done: int, total: int, width: int = 34) -> str:
    ratio = done / max(total, 1)
    filled = int(round(ratio * width))
    bar = f"{FG_GREEN}{'█' * filled}{FG_GRAY}{'░' * (width - filled)}{RESET}"
    pct = int(round(ratio * 100))
    return f"[{bar}] {pct:3d}%"


def draw_practice_screen(
    level: Level,
    round_num: int,
    total_rounds: int,
    prompt: str,
    idx: int,
    streak: int,
    correct_hits: int,
    total_hits: int,
    start_time: Optional[float],
    feedback: str,
    had_error: bool,
) -> None:
    clear_screen()
    target_char = prompt[idx] if idx < len(prompt) else " "
    base_key, primary_finger, shift_key, shift_finger = resolve_char(target_char)

    elapsed = (time.time() - start_time) if start_time else 0.0
    wpm = int((correct_hits / 5.0) / (elapsed / 60.0)) if elapsed >= 1.5 else 0
    acc = int((correct_hits / total_hits) * 100) if total_hits > 0 else 100

    out: List[str] = []
    out.append(
        f"{BOLD}{FG_CYAN}★ KID TYPING TUTOR ★{RESET}   "
        f"{FG_YELLOW}Level {level.id}: {level.title}{RESET}   "
        f"{DIM}Round {round_num}/{total_rounds}{RESET}"
    )
    out.append(
        f"Progress: {render_progress_bar(idx, len(prompt))}   "
        f"Accuracy: {BOLD}{acc}%{RESET}   "
        f"Speed: {BOLD}{wpm} WPM{RESET}   "
        f"Streak: {FG_YELLOW}{BOLD}{streak}{RESET}"
    )
    out.append("")

    # Finger callout banner
    key_display = "SPACEBAR" if target_char == " " else f"'{target_char}'"
    if shift_finger is not None:
        callout = (
            f"👉 Type {BOLD}{key_display}{RESET}: "
            f"Hold {shift_finger.fg}{BOLD}{shift_finger.label}{RESET} on {BOLD}SHIFT{RESET} "
            f"+ press {primary_finger.fg}{BOLD}{primary_finger.label}{RESET} on {BOLD}{base_key.upper()}{RESET}!"
        )
    else:
        callout = (
            f"👉 Type {BOLD}{key_display}{RESET} using your "
            f"{primary_finger.fg}{BOLD}{primary_finger.label}{RESET} finger "
            f"({primary_finger.color_name})!"
        )
    out.append(callout)
    out.append("")

    # Prompt text box
    out.append(f"  {render_prompt_line(prompt, idx, had_error)}")
    out.append("")
    if feedback:
        out.append(f"  {feedback}")
    else:
        out.append("")
    out.append("")

    # Visual keyboard & hands
    out.extend(render_keyboard(base_key, shift_key))
    out.append("")
    out.extend(render_hands(primary_finger, shift_finger))
    out.append("")
    out.append(f"{DIM}Tip: Rest index fingers on underlined F and J bumps. Press [Esc] for Menu.{RESET}")

    sys.stdout.write("\n".join(out))
    sys.stdout.flush()


def calculate_stars(accuracy: int) -> int:
    if accuracy >= 95:
        return 3
    if accuracy >= 82:
        return 2
    return 1


def show_round_summary(level: Level, acc: int, wpm: int, best_streak: int) -> str:
    """Display celebration screen and return action: 'next', 'retry', or 'menu'."""
    stars = calculate_stars(acc)
    star_str = " ".join(["★" if i < stars else "☆" for i in range(3)])
    cheer = (
        "AMAZING JOB! Super fast & accurate!" if stars == 3
        else "GREAT WORK! Keep practicing!" if stars == 2
        else "NICE TRY! Slow and steady builds muscle memory!"
    )

    clear_screen()
    lines = [
        f"{BOLD}{FG_CYAN}★ ROUND COMPLETE! ★{RESET}",
        "",
        f"  Level {level.id}: {BOLD}{level.title}{RESET}",
        f"  Rating:  {FG_YELLOW}{BOLD}{star_str}{RESET}",
        f"  {FG_GREEN}{cheer}{RESET}",
        "",
        f"  Accuracy:    {BOLD}{acc}%{RESET}",
        f"  Speed:       {BOLD}{wpm} WPM{RESET}",
        f"  Best Streak: {BOLD}{best_streak}{RESET}",
        "",
        f"  [{BOLD}Enter / Space{RESET}] Play Another Round   "
        f"[{BOLD}N{RESET}] Next Level   "
        f"[{BOLD}M / Esc{RESET}] Main Menu",
    ]
    sys.stdout.write("\n".join(lines))
    sys.stdout.flush()

    while True:
        key = read_key()
        if key in ("\r", "\n", " "):
            return "retry"
        if key.lower() == "n":
            return "next"
        if key in ("\x1b", "m", "M"):
            return "menu"
        if key == "\x03":
            raise KeyboardInterrupt


def run_level(level: Level) -> str:
    """Run one 3-prompt round of a level; returns 'next' or 'menu'."""
    while True:
        prompts = list(level.prompts)
        random.shuffle(prompts)
        session_prompts = prompts[:3]

        streak = 0
        best_streak = 0
        correct_hits = 0
        total_hits = 0
        start_time: Optional[float] = None
        feedback = f"{FG_CYAN}Start typing when you're ready!{RESET}"

        for round_num, prompt in enumerate(session_prompts, start=1):
            idx = 0
            had_error = False

            while idx < len(prompt):
                draw_practice_screen(
                    level=level,
                    round_num=round_num,
                    total_rounds=len(session_prompts),
                    prompt=prompt,
                    idx=idx,
                    streak=streak,
                    correct_hits=correct_hits,
                    total_hits=total_hits,
                    start_time=start_time,
                    feedback=feedback,
                    had_error=had_error,
                )

                key = read_key()
                if key == "\x03":
                    raise KeyboardInterrupt
                if key == "\x1b":
                    return "menu"
                # Ignore multi-char escape sequences like arrow keys during typing
                if key.startswith("\x1b"):
                    continue

                if start_time is None:
                    start_time = time.time()

                expected = prompt[idx]
                total_hits += 1

                if key == expected:
                    correct_hits += 1
                    streak += 1
                    best_streak = max(best_streak, streak)
                    had_error = False
                    if streak > 0 and streak % 10 == 0:
                        feedback = f"{FG_YELLOW}{BOLD}🔥 Awesome! {streak} keys in a row!{RESET}"
                    else:
                        feedback = f"{FG_GREEN}✓ Nice!{RESET}"
                    idx += 1
                else:
                    streak = 0
                    had_error = True
                    _, finger, _, _ = resolve_char(expected)
                    pressed_label = (
                        "SPACE" if key == " "
                        else ("ENTER" if key in ("\r", "\n") else repr(key))
                    )
                    expected_label = "SPACE" if expected == " " else repr(expected)
                    feedback = (
                        f"{FG_RED}Oops! You pressed {pressed_label} — "
                        f"try {expected_label} with your {finger.label}.{RESET}"
                    )

            feedback = f"{FG_GREEN}{BOLD}★ Line {round_num} complete! Keep going!{RESET}"

        elapsed = max(time.time() - (start_time or time.time()), 0.5)
        wpm = int((correct_hits / 5.0) / (elapsed / 60.0))
        acc = int((correct_hits / max(total_hits, 1)) * 100)

        action = show_round_summary(level, acc, wpm, best_streak)
        if action == "retry":
            continue
        return action


def draw_menu(selected_idx: int) -> None:
    clear_screen()
    cols = shutil.get_terminal_size((80, 24)).columns
    lines: List[str] = [
        f"{BOLD}{FG_CYAN}╔══════════════════════════════════════════════════════════════╗{RESET}",
        f"{BOLD}{FG_CYAN}║             ★  KID TERMINAL TYPING TUTOR  ★                  ║{RESET}",
        f"{BOLD}{FG_CYAN}╚══════════════════════════════════════════════════════════════╝{RESET}",
        "",
        "  Choose a level to practice (Arrow keys or 1-6, Enter to start):",
        "",
    ]

    for i, lvl in enumerate(LEVELS):
        is_sel = i == selected_idx
        pointer = f"{FG_YELLOW}{BOLD}▶ {RESET}" if is_sel else "  "
        title_style = f"{BG_BLUE}{FG_WHITE}{BOLD}" if is_sel else f"{BOLD}{FG_WHITE}"
        lines.append(
            f"  {pointer}{title_style} {lvl.id}. {lvl.title} {RESET} "
            f"{FG_CYAN}[{lvl.badge}]{RESET}"
        )
        lines.append(f"       {DIM}{lvl.description}{RESET}")

    lines.append("")
    lines.append(f"  {BOLD}Finger Color Guide:{RESET}")
    lines.append(
        f"    {FINGERS['LP'].fg}■ Pink = Pinky{RESET}   "
        f"{FINGERS['LR'].fg}■ Blue = Ring{RESET}   "
        f"{FINGERS['LM'].fg}■ Cyan = Middle{RESET}   "
        f"{FINGERS['LI'].fg}■ Green = Index{RESET}   "
        f"{FINGERS['TH'].fg}■ Yellow = Thumb{RESET}"
    )
    lines.append("")
    if cols < 74:
        lines.append(f"  {FG_YELLOW}Tip: Make your terminal slightly wider (74+ cols) for the best keyboard view.{RESET}")
    lines.append(f"  {DIM}Press [Q] or [Esc] to quit.{RESET}")

    sys.stdout.write("\n".join(lines))
    sys.stdout.flush()


def main() -> int:
    if not sys.stdin.isatty():
        sys.stderr.write("Please run this typing tutor directly in an interactive terminal.\n")
        return 1

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    selected_idx = 0

    try:
        tty.setcbreak(fd)
        hide_cursor()

        while True:
            draw_menu(selected_idx)
            key = read_key()

            if key in ("\x03", "\x1b", "q", "Q"):
                break
            if key in ("\x1b[A", "k", "K"):
                selected_idx = (selected_idx - 1) % len(LEVELS)
            elif key in ("\x1b[B", "j", "J"):
                selected_idx = (selected_idx + 1) % len(LEVELS)
            elif "1" <= key <= str(len(LEVELS)) or key in ("\r", "\n", " "):
                if "1" <= key <= str(len(LEVELS)):
                    selected_idx = int(key) - 1
                while True:
                    result = run_level(LEVELS[selected_idx])
                    if result == "next":
                        selected_idx = (selected_idx + 1) % len(LEVELS)
                    else:
                        break
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        show_cursor()
        clear_screen()
        sys.stdout.write("Thanks for practicing! See you next time!\n")
        sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
