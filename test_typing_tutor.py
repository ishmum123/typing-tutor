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

    def test_all_level_and_speed_chars_resolve_to_valid_finger(self):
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

        for slvl in tt.SPEED_LEVELS:
            for word in slvl.words:
                for ch in word:
                    base, primary, _, _ = tt.resolve_char(ch)
                    self.assertIn(base, tt.KEY_TO_FINGER)
                    self.assertIn(primary.code, tt.FINGERS)

    def test_speed_levels_gradually_remove_assists(self):
        self.assertEqual([s.id for s in tt.SPEED_LEVELS], [7, 8, 9, 10, 11, 12])

        s7, s8, s9, s10, s11, s12 = tt.SPEED_LEVELS
        # Level 7: finger callout + keyboard highlight + wrong-letter ignore
        self.assertTrue(s7.assist.show_callout)
        self.assertTrue(s7.assist.show_keyboard)
        self.assertTrue(s7.assist.highlight_key)
        self.assertTrue(s7.assist.ignore_wrong_key)

        # Level 8: callout removed, keyboard highlight + wrong-letter ignore kept
        self.assertFalse(s8.assist.show_callout)
        self.assertTrue(s8.assist.show_keyboard)
        self.assertTrue(s8.assist.highlight_key)
        self.assertTrue(s8.assist.ignore_wrong_key)

        # Level 9: highlight removed & wrong-letter ignore turned OFF (real Backspace)
        self.assertFalse(s9.assist.show_callout)
        self.assertTrue(s9.assist.show_keyboard)
        self.assertFalse(s9.assist.highlight_key)
        self.assertFalse(s9.assist.ignore_wrong_key)

        # Levels 10-12: all helping materials removed (words -> sentences -> paragraphs)
        for slvl in (s10, s11, s12):
            self.assertFalse(slvl.assist.show_callout)
            self.assertFalse(slvl.assist.show_keyboard)
            self.assertFalse(slvl.assist.highlight_key)
            self.assertFalse(slvl.assist.ignore_wrong_key)

        self.assertEqual(s10.unit_label, "words")
        self.assertEqual(s11.unit_label, "sentences")
        self.assertEqual(s12.unit_label, "paragraphs")
        self.assertEqual(s11.duration_seconds, 60)
        self.assertEqual(s12.duration_seconds, 90)
        self.assertTrue(all(" " in s for s in s11.words))
        self.assertTrue(all(len(p) > 100 for p in s12.words))

    def test_resolve_shift_opposite_hand(self):
        base, primary, shift_key, shift_finger = tt.resolve_char("Q")
        self.assertEqual(base, "q")
        self.assertEqual(primary.code, "LP")
        self.assertEqual(shift_key, "RSHIFT")
        self.assertEqual(shift_finger.code, "RP")

        base2, primary2, shift_key2, shift_finger2 = tt.resolve_char("!")
        self.assertEqual(base2, "1")
        self.assertEqual(primary2.code, "LP")
        self.assertEqual(shift_key2, "RSHIFT")
        self.assertEqual(shift_finger2.code, "RP")

        base3, primary3, shift_key3, shift_finger3 = tt.resolve_char("?")
        self.assertEqual(base3, "/")
        self.assertEqual(primary3.code, "RP")
        self.assertEqual(shift_key3, "LSHIFT")
        self.assertEqual(shift_finger3.code, "LP")

    def test_render_and_scoring_helpers(self):
        kb_glow = tt.render_keyboard("f", None, highlight_key=True)
        kb_plain = tt.render_keyboard("f", None, highlight_key=False)
        self.assertEqual(len(kb_glow), 5)
        self.assertEqual(len(kb_plain), 5)
        self.assertNotEqual(kb_glow, kb_plain)

        hands = tt.render_hands(tt.FINGERS["LI"], None)
        self.assertEqual(len(hands), 3)

        prompt_ok = tt.render_prompt_line("sad dad", "sa", False)
        self.assertIn("s", prompt_ok)
        prompt_err = tt.render_prompt_line("cat", "cx", True)
        self.assertIn(tt.BG_RED, prompt_err)

        track = tt.render_rocket_track(6, 12, "sentences")
        self.assertIn("🚀", track)
        self.assertIn("6/12 sentences", track)

        wrapped = tt.render_wrapped_prompt(tt.PARAGRAPHS[0], "The ", False, max_width=50)
        self.assertGreater(len(wrapped), 1)

        self.assertEqual(tt.MENU_SHORTCUTS["-"], 10)
        self.assertEqual(tt.MENU_SHORTCUTS["="], 11)

        pts1, mult1 = tt.compute_word_score(4, 0)
        pts2, mult2 = tt.compute_word_score(4, 6)
        self.assertEqual(mult1, 1)
        self.assertEqual(mult2, 3)
        self.assertGreater(pts2, pts1)

        self.assertEqual(tt.calculate_stars(96), 3)
        self.assertEqual(tt.calculate_stars(85), 2)
        self.assertEqual(tt.calculate_stars(60), 1)


if __name__ == "__main__":
    unittest.main()
