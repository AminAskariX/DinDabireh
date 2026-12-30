"""Synthetic browser regression for automatic direction; not linguistic data."""
import os
import unittest
from playwright.sync_api import sync_playwright


class AutoDirectionTests(unittest.TestCase):
    def test_auto_direction_updates_without_mutating_source(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="ltr"><textarea dir="auto"></textarea></div>')
                editor = page.locator('textarea')
                for source, direction in [('123 \U00010b00 ABC', 'rtl'), ('123 ABC \U00010b00', 'ltr'), ('', 'ltr')]:
                    with self.subTest(direction=direction, source=source):
                        editor.fill(source)
                        self.assertEqual(editor.evaluate('e => getComputedStyle(e).direction'), direction)
                        self.assertEqual(editor.input_value(), source)
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
