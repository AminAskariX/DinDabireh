import os
import unittest
from playwright.sync_api import sync_playwright
from scripts.transliterate import Mapping, transliterate

class OutputIsolationTests(unittest.TestCase):
    def test_output_isolated_from_rtl_source(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="rtl"><bdi id="source" dir="rtl"></bdi><bdi id="output" dir="auto"></bdi></div>')
                source = '\U00010b00\U00010b35'
                page.locator('#source').evaluate('(e,s)=>e.textContent=s', source)
                fixture = Mapping('TEST', 'fixture', 'row 1', 'independently-reviewed')
                for mappings, direction in [({c: fixture for c in source}, 'ltr'), ({}, 'rtl')]:
                    result = transliterate(source, mappings, language='pazand',
                                           scheme='synthetic-test', source_ids={'fixture'})
                    output = result['output']
                    self.assertEqual(output, 'TESTTEST' if mappings else source)
                    page.locator('#output').evaluate('(e,d)=>e.dir=d', result['outputDirection'])
                    with self.subTest(direction=direction):
                        page.locator('#output').evaluate('(e,s)=>e.textContent=s', output)
                        self.assertEqual(page.locator('#output').evaluate('e=>getComputedStyle(e).direction'), direction)
                        self.assertEqual(page.locator('#output').text_content(), output)
                        self.assertEqual(page.locator('#source').text_content(), result['original'])
                        for token in result['tokens']:
                            for element, prefix, expected in [('#source', 'source', token['original']), ('#output', 'output', token['output'])]:
                                span = [token[prefix+'Utf16Start'], token[prefix+'Utf16End']]
                                self.assertEqual(page.locator(element).evaluate('(e,s)=>e.textContent.slice(...s)', span), expected)
                        self.assertEqual(page.locator('#source').evaluate('e=>getComputedStyle(e).direction'), 'rtl')
            finally:
                browser.close()

if __name__ == '__main__':
    unittest.main()
