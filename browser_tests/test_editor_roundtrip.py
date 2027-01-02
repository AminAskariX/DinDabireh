import os
import unittest
from playwright.sync_api import sync_playwright
from scripts.inspect_text import replace_textarea_selection, source_textarea_offset


class EditorRoundtripTests(unittest.TestCase):
    def test_browser_selection_and_replacement(self):
        # Synthetic encoding fixture, not a linguistic reading.
        source = "\U00010b00\r\nABC\r\U00010b01"
        replacement = "\U00010b35"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
            try:
                page = browser.new_page()
                page.set_content('<textarea dir="rtl"></textarea>')
                editor = page.locator("textarea")
                result = editor.evaluate("""(e, source) => {
                    e.value = source;
                    e.setSelectionRange(3, 6);
                    return [e.value, e.selectionStart, e.selectionEnd,
                            e.value.slice(e.selectionStart, e.selectionEnd),
                            getComputedStyle(e).direction];
                }""", source)
                self.assertEqual(result, [source.replace("\r\n", "\n").replace("\r", "\n"),
                                          3, 6, "ABC", "rtl"])
                updated = replace_textarea_selection(source, result[1], result[2], replacement)
                self.assertEqual(updated, "\U00010b00\r\n\U00010b35\r\U00010b01")
                caret = source_textarea_offset(updated, 6)
                self.assertEqual(caret, 5)
                actual = editor.evaluate("""(e, args) => {
                    e.value = args[0];
                    e.setSelectionRange(args[1], args[1]);
                    return [e.value, e.selectionStart, e.selectionEnd];
                }""", [updated, caret])
                self.assertEqual(actual, [updated.replace("\r\n", "\n").replace("\r", "\n"), 5, 5])
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
