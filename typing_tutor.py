#!/usr/bin/env python3
"""Kid-friendly terminal typing tutor with 6 lesson levels + 4-stage speed game."""

from __future__ import annotations

import json
import os
import random
import select
import shutil
import sys
import termios
import time
import tty
from dataclasses import dataclass
from pathlib import Path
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

HIGH_SCORE_FILE = Path.home() / ".typing_tutor_scores.json"
SPEED_GAME_SECONDS = 45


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
class AssistConfig:
    show_callout: bool
    show_keyboard: bool
    highlight_key: bool
    show_hands: bool
    ignore_wrong_key: bool
    summary_label: str


FULL_ASSIST = AssistConfig(
    show_callout=True,
    show_keyboard=True,
    highlight_key=True,
    show_hands=True,
    ignore_wrong_key=True,
    summary_label="All guides + Forgiving keys",
)


@dataclass(frozen=True)
class Level:
    id: int
    title: str
    badge: str
    description: str
    prompts: Tuple[str, ...]
    assist: AssistConfig = FULL_ASSIST


@dataclass(frozen=True)
class SpeedLevel:
    id: int
    stage: int
    title: str
    badge: str
    description: str
    assist: AssistConfig
    words: Tuple[str, ...]
    goal_words: int
    duration_seconds: int = SPEED_GAME_SECONDS
    unit_label: str = "words"
    show_upcoming: bool = True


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

EASY_SPEED_WORDS: Tuple[str, ...] = (
    "cat", "dog", "sun", "star", "moon", "tree", "frog", "jump", "play", "cake",
    "fish", "bird", "kite", "book", "rain", "snow", "fast", "glow", "hero", "zoom",
    "ball", "duck", "bear", "lion", "boat", "ship", "milk", "rice", "blue", "pink",
)

MEDIUM_SPEED_WORDS: Tuple[str, ...] = EASY_SPEED_WORDS + (
    "rocket", "planet", "turtle", "monkey", "rabbit", "dragon", "castle", "garden",
    "purple", "orange", "yellow", "silver", "bright", "cookie", "banana", "puzzle",
    "butter", "friend", "school", "pencil", "summer", "winter", "spark", "cloud",
    "ocean", "island", "magic", "smile", "laugh", "happy", "tiger", "panda",
)

PRO_SPEED_WORDS: Tuple[str, ...] = MEDIUM_SPEED_WORDS + (
    "dolphin", "rainbow", "galaxy", "comet", "treasure", "spaceship", "explorer",
    "mountain", "adventure", "elephant", "butterfly", "fireworks", "champion",
    "Rocket!", "Star!", "Moon?", "Zoom!", "Play!", "Hero7", "3dogs", "10stars",
)

SHORT_SENTENCES: Tuple[str, ...] = (
    "The brave rocket zoomed past the bright moon.",
    "Five happy turtles swam across the blue pond.",
    "Can you spot seven shiny stars tonight?",
    "Sam and Mia built a tall castle out of blocks!",
    "A quick brown fox jumped over the sleepy dog.",
    "Green frogs hop softly on wet lily pads.",
    "Every sunny morning brings a brand new adventure!",
    "Two clever monkeys shared ten sweet bananas.",
    "Watch the silver dolphin leap above the waves!",
    "Little birds sang cheerful songs in the garden.",
)

PARAGRAPHS: Tuple[str, ...] = (
    (
        "The little silver rocket waited on the launch pad. "
        "Ten bright stars sparkled above the quiet hill. "
        "Three, two, one, blast off into the glowing sky!"
    ),
    (
        "Sam packed apples, crackers, and cold water in his bag. "
        "He walked along the sunny trail with his puppy Max. "
        "They found five blue feathers beside a giant oak tree."
    ),
    (
        "Every Friday afternoon, Maya rides her red bike to the park. "
        "She waves at two friendly ducks swimming near the bridge. "
        "Can you race from the swings to the big slide?"
    ),
    (
        "High in the mountains, a gentle dragon guarded seven crystal eggs. "
        "Each morning the warm sun turned the snow pink and gold. "
        "Soon the tiny dragons would learn to fly above the clouds!"
    ),
    (
        "Deep under the ocean, a playful dolphin chased glowing bubbles. "
        "Colorful fish darted through tall gardens of coral and kelp. "
        "What a wonderful world hides beneath the blue waves!"
    ),
)

NO_ASSIST = AssistConfig(
    show_callout=False,
    show_keyboard=False,
    highlight_key=False,
    show_hands=False,
    ignore_wrong_key=False,
    summary_label="No guides • Pure speed challenge",
)

SPEED_LEVELS: Tuple[SpeedLevel, ...] = (
    SpeedLevel(
        id=7,
        stage=1,
        title="Speed Dash 1: Guided Rocket",
        badge="45s • Words • Guides + Ignore Wrong",
        description="First speed level! Shows finger hints, glowing keyboard & ignores wrong keys.",
        assist=AssistConfig(
            show_callout=True,
            show_keyboard=True,
            highlight_key=True,
            show_hands=False,
            ignore_wrong_key=True,
            summary_label="Finger hints + Glowing keys + Wrong-letter ignore",
        ),
        words=EASY_SPEED_WORDS,
        goal_words=12,
    ),
    SpeedLevel(
        id=8,
        stage=2,
        title="Speed Dash 2: Turbo Trail",
        badge="45s • Words • Keyboard Glow + Ignore Wrong",
        description="Finger hint text removed! Follow the glowing keys and race the clock.",
        assist=AssistConfig(
            show_callout=False,
            show_keyboard=True,
            highlight_key=True,
            show_hands=False,
            ignore_wrong_key=True,
            summary_label="Glowing keyboard + Wrong-letter ignore",
        ),
        words=MEDIUM_SPEED_WORDS,
        goal_words=15,
    ),
    SpeedLevel(
        id=9,
        stage=3,
        title="Speed Dash 3: Real Keys",
        badge="45s • Words • Plain Keyboard • Backspace",
        description="No key glow and wrong-letter ignore is OFF! Mistakes turn red — use Backspace.",
        assist=AssistConfig(
            show_callout=False,
            show_keyboard=True,
            highlight_key=False,
            show_hands=False,
            ignore_wrong_key=False,
            summary_label="Plain keyboard • Wrong keys count (Backspace)",
        ),
        words=MEDIUM_SPEED_WORDS,
        goal_words=16,
    ),
    SpeedLevel(
        id=10,
        stage=4,
        title="Speed Dash 4: Pro Pilot (Words)",
        badge="45s • Words • No Guides • Backspace",
        description="Zero helping materials! Fast words with capitals, numbers & symbols.",
        assist=NO_ASSIST,
        words=PRO_SPEED_WORDS,
        goal_words=18,
    ),
    SpeedLevel(
        id=11,
        stage=5,
        title="Speed Dash 5: Sentence Sprint",
        badge="60s • Short Sentences • No Guides",
        description="Type full short sentences quickly with spaces, capitals & punctuation!",
        assist=NO_ASSIST,
        words=SHORT_SENTENCES,
        goal_words=4,
        duration_seconds=60,
        unit_label="sentences",
        show_upcoming=False,
    ),
    SpeedLevel(
        id=12,
        stage=6,
        title="Speed Dash 6: Paragraph Pro",
        badge="90s • Full Paragraphs • No Guides",
        description="The ultimate test! Type multi-sentence paragraphs smoothly without guides.",
        assist=NO_ASSIST,
        words=PARAGRAPHS,
        goal_words=2,
        duration_seconds=90,
        unit_label="paragraphs",
        show_upcoming=False,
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


def draw_frame(lines: List[str]) -> None:
    """Redraw screen from home position without full-screen flash."""
    sys.stdout.write("\033[H" + "\n".join(lines) + "\033[J")
    sys.stdout.flush()


def hide_cursor() -> None:
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def show_cursor() -> None:
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


def read_key(timeout: Optional[float] = None) -> Optional[str]:
    """Read a single keypress, or return None on timeout."""
    fd = sys.stdin.fileno()
    if timeout is not None:
        rlist, _, _ = select.select([fd], [], [], timeout)
        if not rlist:
            return None

    ch = os.read(fd, 1).decode("utf-8", errors="ignore")
    if ch == "\x1b":
        rlist, _, _ = select.select([fd], [], [], 0.03)
        if rlist:
            seq = os.read(fd, 2).decode("utf-8", errors="ignore")
            return "\x1b" + seq
    return ch


def is_backspace(key: str) -> bool:
    return key in ("\x7f", "\x08")


def load_speed_records() -> Dict[str, Dict[str, int]]:
    """Return per-level speed records keyed by level id string."""
    try:
        data = json.loads(HIGH_SCORE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def get_level_record(level_id: int) -> Tuple[int, int]:
    records = load_speed_records()
    entry = records.get(str(level_id), {})
    if not isinstance(entry, dict):
        return 0, 0
    return int(entry.get("best_score", 0)), int(entry.get("best_wpm", 0))


def save_level_record(level_id: int, score: int, wpm: int) -> None:
    try:
        records = load_speed_records()
        prev_score, prev_wpm = get_level_record(level_id)
        records[str(level_id)] = {
            "best_score": max(prev_score, score),
            "best_wpm": max(prev_wpm, wpm),
        }
        HIGH_SCORE_FILE.write_text(json.dumps(records), encoding="utf-8")
    except Exception:
        pass


def format_key_cap(
    key_id: str,
    label: str,
    active_base: Optional[str],
    active_shift: Optional[str],
    is_home_bump: bool = False,
) -> str:
    finger = FINGERS[KEY_TO_FINGER[key_id]]
    is_active = (
        active_base is not None
        and (key_id == active_base or (active_shift is not None and key_id == active_shift))
    )

    if key_id in ("LSHIFT", "RSHIFT"):
        text = f" {label} "
    elif is_home_bump:
        text = f" {label}\u0332 "
    else:
        text = f" {label} "

    if is_active:
        return f"{finger.bg}{FG_BLACK}{BOLD}[{text}]{RESET}"
    return f"{finger.fg}[{text}]{RESET}"


def render_keyboard(
    active_base: Optional[str],
    active_shift: Optional[str],
    highlight_key: bool = True,
) -> List[str]:
    target_base = active_base if highlight_key else None
    target_shift = active_shift if highlight_key else None
    lines: List[str] = []
    for idx, row in enumerate(KEYBOARD_ROWS):
        caps = []
        for key_id, label in row:
            bump = key_id in ("f", "j")
            caps.append(format_key_cap(key_id, label, target_base, target_shift, bump))
        lines.append(ROW_INDENTS[idx] + " ".join(caps))

    space_active = highlight_key and active_base == " "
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


def render_prompt_line(
    prompt: str,
    typed: str,
    had_error_on_char: bool = False,
) -> str:
    """Render prompt with typed characters (green if match, red if wrong) + cursor."""
    parts: List[str] = []
    cursor_idx = len(typed)
    for i, ch in enumerate(prompt):
        display_ch = "·" if ch == " " else ch
        if i < cursor_idx:
            typed_ch = typed[i]
            if typed_ch == ch:
                parts.append(f"{FG_GREEN}{BOLD}{display_ch}{RESET}")
            else:
                shown = "·" if typed_ch == " " else typed_ch
                parts.append(f"{BG_RED}{FG_WHITE}{BOLD}{shown}{RESET}")
        elif i == cursor_idx:
            bg = BG_RED if had_error_on_char else BG_BRIGHT_YELLOW
            parts.append(f"{bg}{FG_BLACK}{BOLD}{display_ch}{RESET}")
        else:
            parts.append(f"{FG_GRAY}{display_ch}{RESET}")
    return "".join(parts)


def render_wrapped_prompt(
    prompt: str,
    typed: str,
    had_error_on_char: bool = False,
    max_width: int = 68,
) -> List[str]:
    """Wrap prompt at word boundaries and render each line with exact typed indices."""
    if len(prompt) <= max_width:
        return [render_prompt_line(prompt, typed, had_error_on_char)]

    slices: List[Tuple[int, int]] = []
    start = 0
    n = len(prompt)
    while start < n:
        if n - start <= max_width:
            slices.append((start, n))
            break
        split_at = prompt.rfind(" ", start, start + max_width)
        if split_at <= start:
            end = start + max_width
        else:
            end = split_at + 1  # Keep trailing space on current line
        slices.append((start, end))
        start = end

    cursor_idx = len(typed)
    rendered: List[str] = []
    for s_idx, e_idx in slices:
        parts: List[str] = []
        for i in range(s_idx, e_idx):
            ch = prompt[i]
            display_ch = "·" if ch == " " else ch
            if i < cursor_idx:
                typed_ch = typed[i]
                if typed_ch == ch:
                    parts.append(f"{FG_GREEN}{BOLD}{display_ch}{RESET}")
                else:
                    shown = "·" if typed_ch == " " else typed_ch
                    parts.append(f"{BG_RED}{FG_WHITE}{BOLD}{shown}{RESET}")
            elif i == cursor_idx:
                bg = BG_RED if had_error_on_char else BG_BRIGHT_YELLOW
                parts.append(f"{bg}{FG_BLACK}{BOLD}{display_ch}{RESET}")
            else:
                parts.append(f"{FG_GRAY}{display_ch}{RESET}")
        rendered.append("".join(parts))
    return rendered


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
    typed: str,
    streak: int,
    correct_hits: int,
    total_hits: int,
    start_time: Optional[float],
    feedback: str,
    had_error: bool,
) -> None:
    idx = len(typed)
    target_char = prompt[idx] if idx < len(prompt) else " "
    base_key, primary_finger, shift_key, shift_finger = resolve_char(target_char)

    elapsed = (time.time() - start_time) if start_time else 0.0
    wpm = int((correct_hits / 5.0) / (elapsed / 60.0)) if elapsed >= 1.5 else 0
    acc = int((correct_hits / total_hits) * 100) if total_hits > 0 else 100

    out: List[str] = []
    out.append(
        f"{BOLD}{FG_CYAN}★ KID TYPING TUTOR ★{RESET}   "
        f"{FG_YELLOW}Level {level.id}: {level.title}{RESET}   "
        f"{DIM}Line {round_num}/{total_rounds}{RESET}"
    )
    out.append(
        f"Progress: {render_progress_bar(idx, len(prompt))}   "
        f"Accuracy: {BOLD}{acc}%{RESET}   "
        f"Speed: {BOLD}{wpm} WPM{RESET}   "
        f"Streak: {FG_YELLOW}{BOLD}{streak}{RESET}"
    )
    out.append("")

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

    out.append(f"  {render_prompt_line(prompt, typed, had_error)}")
    out.append("")
    out.append(f"  {feedback}" if feedback else "")
    out.append("")

    out.extend(render_keyboard(base_key, shift_key, highlight_key=True))
    out.append("")
    out.extend(render_hands(primary_finger, shift_finger))
    out.append("")
    out.append(f"{DIM}Tip: Rest index fingers on underlined F and J bumps. Press [Esc] for Menu.{RESET}")

    clear_screen()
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

    next_label = (
        f"Level {SPEED_LEVELS[0].id}: Speed Game!"
        if level.id == len(LEVELS)
        else f"Level {level.id + 1}"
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
        f"[{BOLD}N{RESET}] Next ({next_label})   "
        f"[{BOLD}M / Esc{RESET}] Main Menu",
    ]
    sys.stdout.write("\n".join(lines))
    sys.stdout.flush()

    while True:
        key = read_key()
        if key is None:
            continue
        if key in ("\r", "\n", " "):
            return "retry"
        if key.lower() == "n":
            return "next"
        if key in ("\x1b", "m", "M"):
            return "menu"
        if key == "\x03":
            raise KeyboardInterrupt


def run_level(level: Level) -> str:
    """Run one 3-prompt round of a tutor level; returns 'next' or 'menu'."""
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
            typed = ""
            had_error = False

            while len(typed) < len(prompt):
                draw_practice_screen(
                    level=level,
                    round_num=round_num,
                    total_rounds=len(session_prompts),
                    prompt=prompt,
                    typed=typed,
                    streak=streak,
                    correct_hits=correct_hits,
                    total_hits=total_hits,
                    start_time=start_time,
                    feedback=feedback,
                    had_error=had_error,
                )

                key = read_key()
                if key is None:
                    continue
                if key == "\x03":
                    raise KeyboardInterrupt
                if key == "\x1b":
                    return "menu"
                if key.startswith("\x1b"):
                    continue
                if len(key) != 1 or ord(key) < 32:
                    continue

                if start_time is None:
                    start_time = time.time()

                expected = prompt[len(typed)]
                total_hits += 1

                if key == expected:
                    correct_hits += 1
                    streak += 1
                    best_streak = max(best_streak, streak)
                    had_error = False
                    typed += key
                    if streak > 0 and streak % 10 == 0:
                        feedback = f"{FG_YELLOW}{BOLD}🔥 Awesome! {streak} keys in a row!{RESET}"
                    else:
                        feedback = f"{FG_GREEN}✓ Nice!{RESET}"
                else:
                    streak = 0
                    had_error = True
                    _, finger, _, _ = resolve_char(expected)
                    pressed_label = "SPACE" if key == " " else repr(key)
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


def build_speed_word_pool(words: Tuple[str, ...]) -> List[str]:
    pool = list(words)
    random.shuffle(pool)
    return pool


def render_rocket_track(
    done: int,
    goal: int,
    unit_label: str = "words",
    width: int = 32,
) -> str:
    pos = min(width - 1, int((done / max(goal, 1)) * (width - 1)))
    track = f"{FG_CYAN}{'-' * pos}{RESET}🚀{FG_GRAY}{'.' * (width - 1 - pos)}{RESET}🪐"
    return f"[{track}] {done}/{goal} {unit_label}"


def compute_word_score(word_len: int, combo: int) -> Tuple[int, int]:
    """Return (points_earned, multiplier) for a completed word, sentence, or paragraph."""
    multiplier = min(4, 1 + combo // 3)
    points = (10 + word_len * 2) * multiplier
    return points, multiplier


def draw_speed_game_screen(
    speed_level: SpeedLevel,
    remaining: float,
    score: int,
    best_score: int,
    combo: int,
    words_done: int,
    wpm: int,
    acc: int,
    current_word: str,
    typed: str,
    upcoming: List[str],
    status_msg: str,
    had_error: bool,
    started: bool,
) -> None:
    timer_color = FG_RED if remaining <= 10.0 else (FG_YELLOW if remaining <= 20.0 else FG_GREEN)
    multiplier = min(4, 1 + combo // 3)
    assist = speed_level.assist

    next_pos = len(typed)
    target_char = current_word[next_pos] if next_pos < len(current_word) else " "
    base_key, primary_finger, shift_key, shift_finger = resolve_char(target_char)

    mode_badge = (
        f"{FG_GREEN}Wrong-Key Ignore: ON{RESET}"
        if assist.ignore_wrong_key
        else f"{FG_RED}Wrong-Key Ignore: OFF (Use Backspace){RESET}"
    )

    lines: List[str] = [
        f"{BOLD}{FG_MAGENTA}🚀 LEVEL {speed_level.id}: {speed_level.title} 🚀{RESET}   "
        f"Best: {FG_YELLOW}{BOLD}{best_score}{RESET}   "
        f"[{mode_badge}]",
        f"Time: {timer_color}{BOLD}{remaining:4.1f}s{RESET}   "
        f"Score: {FG_GREEN}{BOLD}{score}{RESET}   "
        f"Combo: {FG_YELLOW}{BOLD}{combo} (x{multiplier}){RESET}   "
        f"Speed: {BOLD}{wpm} WPM{RESET}   "
        f"Acc: {BOLD}{acc}%{RESET}",
        "",
        f"  {render_rocket_track(words_done, speed_level.goal_words, speed_level.unit_label)}",
        "",
    ]

    prompt_lines = render_wrapped_prompt(current_word, typed, had_error)
    if speed_level.show_upcoming:
        lines.append(f"  TYPE THIS WORD:   {prompt_lines[0]}")
        lines.append(f"  {DIM}UP NEXT:{RESET}  {FG_CYAN}{'   '.join(upcoming)}{RESET}")
    else:
        label = "TYPE THIS PARAGRAPH:" if speed_level.unit_label == "paragraphs" else "TYPE THIS SENTENCE:"
        lines.append(f"  {BOLD}{label}{RESET}")
        for pl in prompt_lines:
            lines.append(f"  {pl}")
    lines.append("")

    if assist.show_callout and next_pos < len(current_word):
        if shift_finger is not None:
            lines.append(
                f"  👉 Key '{target_char}': {shift_finger.fg}{BOLD}{shift_finger.label} SHIFT{RESET} "
                f"+ {primary_finger.fg}{BOLD}{primary_finger.label}{RESET} ({base_key.upper()})"
            )
        else:
            lines.append(
                f"  👉 Key '{target_char}': use {primary_finger.fg}{BOLD}{primary_finger.label}{RESET} "
                f"({primary_finger.color_name})"
            )

    lines.append(f"  {status_msg}")
    lines.append("")

    if assist.show_keyboard:
        kb_base = base_key if next_pos < len(current_word) else None
        kb_shift = shift_key if next_pos < len(current_word) else None
        lines.extend(render_keyboard(kb_base, kb_shift, highlight_key=assist.highlight_key))
        lines.append("")

    if assist.ignore_wrong_key:
        tip = "Wrong letters are ignored — keep speeding ahead! [Esc] for Menu."
    else:
        tip = "Wrong letters turn red — press [Backspace] to fix! [Esc] for Menu."
    prefix = "Timer starts on your first key! " if not started else ""
    lines.append(f"{DIM}{prefix}{tip}{RESET}")

    draw_frame(lines)


def show_speed_summary(
    speed_level: SpeedLevel,
    score: int,
    words_done: int,
    wpm: int,
    acc: int,
    best_combo: int,
    is_new_record: bool,
) -> str:
    half_goal = max(1, speed_level.goal_words // 2)
    stars = calculate_stars(acc) if words_done >= speed_level.goal_words else (2 if words_done >= half_goal else 1)
    star_str = " ".join(["★" if i < stars else "☆" for i in range(3)])
    has_next = speed_level.stage < len(SPEED_LEVELS)

    clear_screen()
    lines = [
        f"{BOLD}{FG_MAGENTA}🚀 TIME'S UP — LEVEL {speed_level.id} RESULTS! 🚀{RESET}",
        "",
        f"  Level:       {BOLD}{speed_level.title}{RESET}",
        f"  {FG_YELLOW}{BOLD}🏆 NEW HIGH SCORE! 🏆{RESET}" if is_new_record else f"  Rating:      {FG_YELLOW}{BOLD}{star_str}{RESET}",
        f"  Final Score: {FG_GREEN}{BOLD}{score}{RESET}",
        f"  Completed:   {BOLD}{words_done}{RESET} {speed_level.unit_label} (Goal: {speed_level.goal_words})",
        f"  Speed:       {BOLD}{wpm} WPM{RESET}",
        f"  Accuracy:    {BOLD}{acc}%{RESET}",
        f"  Best Combo:  {BOLD}{best_combo}{RESET}",
        "",
    ]

    actions = f"  [{BOLD}Enter / Space{RESET}] Play Again   "
    if has_next:
        actions += f"[{BOLD}N{RESET}] Next (Level {speed_level.id + 1})   "
    actions += f"[{BOLD}M / Esc{RESET}] Main Menu"
    lines.append(actions)

    sys.stdout.write("\n".join(lines))
    sys.stdout.flush()

    while True:
        key = read_key()
        if key is None:
            continue
        if key in ("\r", "\n", " "):
            return "retry"
        if has_next and key.lower() == "n":
            return "next"
        if key in ("\x1b", "m", "M"):
            return "menu"
        if key == "\x03":
            raise KeyboardInterrupt


def run_speed_level(speed_level: SpeedLevel) -> str:
    """Run one timed Speed Dash level; returns 'next' or 'menu'."""
    assist = speed_level.assist
    duration = speed_level.duration_seconds

    while True:
        prev_best_score, _ = get_level_record(speed_level.id)
        pool = build_speed_word_pool(speed_level.words)
        word_idx = 0

        def next_word() -> str:
            nonlocal pool, word_idx
            if word_idx >= len(pool):
                pool = build_speed_word_pool(speed_level.words)
                word_idx = 0
            w = pool[word_idx]
            word_idx += 1
            return w

        queue = [next_word() for _ in range(4)]
        current_word = queue.pop(0)
        queue.append(next_word())

        typed = ""
        score = 0
        combo = 0
        best_combo = 0
        words_done = 0
        correct_hits = 0
        total_hits = 0
        word_had_mistake = False
        had_error = False
        start_time: Optional[float] = None
        last_draw_time = 0.0
        status_msg = f"{FG_CYAN}Ready! Type the first letter to launch the rocket!{RESET}"

        clear_screen()

        while True:
            now = time.time()
            elapsed = (now - start_time) if start_time is not None else 0.0
            remaining = max(0.0, duration - elapsed)

            if start_time is not None and remaining <= 0.0:
                break

            wpm = int((correct_hits / 5.0) / (elapsed / 60.0)) if elapsed >= 1.0 else 0
            acc = int((correct_hits / total_hits) * 100) if total_hits > 0 else 100

            if now - last_draw_time >= 0.1 or start_time is None:
                draw_speed_game_screen(
                    speed_level=speed_level,
                    remaining=remaining,
                    score=score,
                    best_score=max(prev_best_score, score),
                    combo=combo,
                    words_done=words_done,
                    wpm=wpm,
                    acc=acc,
                    current_word=current_word,
                    typed=typed,
                    upcoming=queue,
                    status_msg=status_msg,
                    had_error=had_error,
                    started=start_time is not None,
                )
                last_draw_time = now

            key = read_key(timeout=0.1)
            if key is None:
                continue
            if key == "\x03":
                raise KeyboardInterrupt
            if key == "\x1b":
                return "menu"
            if key.startswith("\x1b"):
                continue

            if is_backspace(key):
                if not assist.ignore_wrong_key and len(typed) > 0:
                    typed = typed[:-1]
                    had_error = False
                    status_msg = f"{FG_YELLOW}Fixed! Keep typing!{RESET}"
                    last_draw_time = 0.0
                continue

            if len(key) != 1 or ord(key) < 32:
                continue

            if start_time is None:
                start_time = time.time()

            pos = len(typed)
            if pos >= len(current_word):
                status_msg = f"{FG_RED}Line full with errors — press [Backspace] to fix!{RESET}"
                last_draw_time = 0.0
                continue

            total_hits += 1
            expected = current_word[pos]

            if key == expected:
                correct_hits += 1
                typed += key
                had_error = False
                last_draw_time = 0.0
            else:
                word_had_mistake = True
                combo = 0
                had_error = True
                if assist.ignore_wrong_key:
                    pressed_label = "SPACE" if key == " " else repr(key)
                    status_msg = f"{FG_RED}Ignored {pressed_label} — try '{expected}'!{RESET}"
                else:
                    typed += key
                    status_msg = f"{FG_RED}Wrong letter! Press [Backspace] to fix it!{RESET}"
                last_draw_time = 0.0

            if typed == current_word:
                words_done += 1
                if not word_had_mistake:
                    combo += 1
                    best_combo = max(best_combo, combo)
                pts, mult = compute_word_score(len(current_word), combo)
                score += pts
                status_msg = (
                    f"{FG_GREEN}{BOLD}+{pts} pts (x{mult})! Blast off!{RESET}"
                    if not word_had_mistake
                    else f"{FG_YELLOW}+{pts} pts! Clean typing builds combos!{RESET}"
                )
                current_word = queue.pop(0)
                queue.append(next_word())
                typed = ""
                word_had_mistake = False
                had_error = False
                last_draw_time = 0.0

        final_wpm = int((correct_hits / 5.0) / (duration / 60.0))
        final_acc = int((correct_hits / total_hits) * 100) if total_hits > 0 else 100
        is_new_record = score > prev_best_score and score > 0
        save_level_record(speed_level.id, score, final_wpm)

        action = show_speed_summary(
            speed_level=speed_level,
            score=score,
            words_done=words_done,
            wpm=final_wpm,
            acc=final_acc,
            best_combo=best_combo,
            is_new_record=is_new_record,
        )
        if action == "retry":
            continue
        return action


MENU_SHORTCUTS: Dict[str, int] = {
    "1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5,
    "7": 6, "8": 7, "9": 8, "0": 9, "-": 10, "=": 11,
}


def draw_menu(selected_idx: int) -> None:
    clear_screen()
    cols = shutil.get_terminal_size((80, 24)).columns

    lines: List[str] = [
        f"{BOLD}{FG_CYAN}╔══════════════════════════════════════════════════════════════╗{RESET}",
        f"{BOLD}{FG_CYAN}║             ★  KID TERMINAL TYPING TUTOR  ★                  ║{RESET}",
        f"{BOLD}{FG_CYAN}╚══════════════════════════════════════════════════════════════╝{RESET}",
        "",
        f"  {BOLD}Part 1: Finger Lessons{RESET} (Arrow keys or 1-9, 0, -, =):",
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
    lines.append(f"  {BOLD}{FG_MAGENTA}Part 2: Typing Speed Game{RESET} (Guides fade out -> Words -> Sentences -> Paragraphs):")

    shortcut_labels = {10: "0", 11: "-", 12: "="}
    for j, slvl in enumerate(SPEED_LEVELS):
        menu_idx = len(LEVELS) + j
        is_sel = menu_idx == selected_idx
        pointer = f"{FG_YELLOW}{BOLD}▶ {RESET}" if is_sel else "  "
        title_style = f"{BG_MAGENTA}{FG_WHITE}{BOLD}" if is_sel else f"{BOLD}{FG_MAGENTA}"
        best_score, best_wpm = get_level_record(slvl.id)
        rec = f" {FG_GREEN}[Best: {best_score} pts / {best_wpm} WPM]{RESET}" if best_score > 0 else ""
        key_hint = f" [{shortcut_labels[slvl.id]}]" if slvl.id in shortcut_labels else ""
        lines.append(
            f"  {pointer}{title_style} {slvl.id}.{key_hint} 🚀 {slvl.title} {RESET} "
            f"{FG_YELLOW}[{slvl.badge}]{RESET}{rec}"
        )
        lines.append(f"       {DIM}{slvl.description}{RESET}")

    lines.append("")
    lines.append(f"  {BOLD}Finger Color Guide:{RESET}")
    lines.append(
        f"    {FINGERS['LP'].fg}■ Pink = Pinky{RESET}   "
        f"{FINGERS['LR'].fg}■ Blue = Ring{RESET}   "
        f"{FINGERS['LM'].fg}■ Cyan = Middle{RESET}   "
        f"{FINGERS['LI'].fg}■ Green = Index{RESET}   "
        f"{FINGERS['TH'].fg}■ Yellow = Thumb{RESET}"
    )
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
    total_items = len(LEVELS) + len(SPEED_LEVELS)

    try:
        tty.setcbreak(fd)
        hide_cursor()

        while True:
            draw_menu(selected_idx)
            key = read_key()
            if key is None:
                continue

            if key in ("\x03", "\x1b", "q", "Q"):
                break
            if key in ("\x1b[A", "k", "K"):
                selected_idx = (selected_idx - 1) % total_items
            elif key in ("\x1b[B", "j", "J"):
                selected_idx = (selected_idx + 1) % total_items
            elif key in MENU_SHORTCUTS or key in ("\r", "\n", " "):
                if key in MENU_SHORTCUTS and MENU_SHORTCUTS[key] < total_items:
                    selected_idx = MENU_SHORTCUTS[key]

                while True:
                    if selected_idx < len(LEVELS):
                        result = run_level(LEVELS[selected_idx])
                    else:
                        speed_idx = selected_idx - len(LEVELS)
                        result = run_speed_level(SPEED_LEVELS[speed_idx])

                    if result == "next":
                        selected_idx = (selected_idx + 1) % total_items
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
