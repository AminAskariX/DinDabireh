import os
import unittest
from playwright.sync_api import sync_playwright

class OutputIsolationTests(unittest.TestCase):
    def test_output_isolated_from_rtl_source(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="rtl"><bdi id="source" dir="rtl"></bdi><bdi id="output" dir="auto"></bdi></div>')
                source = '\U00010b00\U00010b35'
                page.locator('#source').evaluate('(e,s)=>e.textContent=s', source)
                for output, direction in [('TEST', 'ltr'), (source, 'rtl')]:
                    with self.subTest(direction=direction):
                        page.locator('#output').evaluate('(e,s)=>e.textContent=s', output)
                        self.assertEqual(page.locator('#output').evaluate('e=>getComputedStyle(e).direction'), direction)
                        self.assertEqual(page.locator('#output').text_content(), output)
                        self.assertEqual(page.locator('#source').text_content(), source)
                        self.assertEqual(page.locator('#source').evaluate('e=>getComputedStyle(e).direction'), 'rtl')
            finally:
                browser.close()

if __name__ == '__main__':
    unittest.main()
