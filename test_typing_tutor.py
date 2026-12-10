import unittest

import typing_tutor as tt


class TypingTutorTests(unittest.TestCase):
    def test_level_character_constraints(self):
        home_basic = set("asdfjkl; ")
        home_full = home_basic | set("gh")
        top_and_home = home_full | set("qwertyuiop")
        all_letters = set("abcdefghijklmnopqrstuvwxyz ")

        allowed_by_level = {
            1: home_basic,
            2: home_full,
            3: top_and_home,
            4: all_letters,
            5: all_letters | set("0123456789"),
            6: all_letters | set(c.upper() for c in all_letters if c.isalpha()) | set(".,!?"),
        }

        for level in tt.LEVELS:
            allowed = allowed_by_level[level.id]
            for prompt in level.prompts:
                for ch in prompt:
                    self.assertIn(
                        ch,
                        allowed,
                        f"Unexpected char {ch!r} in Level {level.id} ({level.title}): {prompt!r}",
                    )

    def test_all_level_chars_resolve_to_valid_finger(self):
        for level in tt.LEVELS:
            for prompt in level.prompts:
                for ch in prompt:
                    base, primary, shift_key, shift_finger = tt.resolve_char(ch)
                    self.assertIn(base, tt.KEY_TO_FINGER)
                    self.assertIn(primary.code, tt.FINGERS)
                    if ch.isupper() or ch in tt.SHIFT_CHAR_TO_BASE:
                        self.assertIsNotNone(shift_key)
                        self.assertIsNotNone(shift_finger)
                        self.assertNotEqual(primary.hand, shift_finger.hand)
                    else:
                        self.assertIsNone(shift_key)
                        self.assertIsNone(shift_finger)

    def test_resolve_shift_opposite_hand(self):
        # Left hand key 'Q' -> Right Pinky shift
        base, primary, shift_key, shift_finger = tt.resolve_char("Q")
        self.assertEqual(base, "q")
        self.assertEqual(primary.code, "LP")
        self.assertEqual(shift_key, "RSHIFT")
        self.assertEqual(shift_finger.code, "RP")

        # Right hand key '!'? No, '!' is base '1' (Left Pinky) -> Right Pinky shift
        base2, primary2, shift_key2, shift_finger2 = tt.resolve_char("!")
        self.assertEqual(base2, "1")
        self.assertEqual(primary2.code, "LP")
        self.assertEqual(shift_key2, "RSHIFT")
        self.assertEqual(shift_finger2.code, "RP")

        # Right hand key '?' -> base '/' (Right Pinky) -> Left Pinky shift
        base3, primary3, shift_key3, shift_finger3 = tt.resolve_char("?")
        self.assertEqual(base3, "/")
        self.assertEqual(primary3.code, "RP")
        self.assertEqual(shift_key3, "LSHIFT")
        self.assertEqual(shift_finger3.code, "LP")

    def test_render_helpers_execute_cleanly(self):
        kb = tt.render_keyboard("f", None)
        self.assertEqual(len(kb), 5)
        hands = tt.render_hands(tt.FINGERS["LI"], None)
        self.assertEqual(len(hands), 3)
        prompt_line = tt.render_prompt_line("sad dad", 2, False)
        self.assertIn("s", prompt_line)
        self.assertEqual(tt.calculate_stars(96), 3)
        self.assertEqual(tt.calculate_stars(85), 2)
        self.assertEqual(tt.calculate_stars(60), 1)


if __name__ == "__main__":
    unittest.main()
