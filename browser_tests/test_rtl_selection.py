import os
import unittest
from playwright.sync_api import sync_playwright


class RTLSelectionTests(unittest.TestCase):
    def test_dom_selection_round_trip(self):
        # Synthetic encoding fixture, not a linguistic reading.
        source = '\U00010b00\U00010b01 ABC \U00010b35'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="ltr"><bdi id="source" dir="rtl"></bdi></div>')
                result = page.locator('#source').evaluate('''(e, source) => {
                    e.textContent = source;
                    const range = document.createRange();
                    range.selectNodeContents(e);
                    const selection = window.getSelection();
                    selection.removeAllRanges();
                    selection.addRange(range);
                    return [selection.toString(), e.textContent, getComputedStyle(e).direction];
                }''', source)
                self.assertEqual(result, [source, source, 'rtl'])
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
