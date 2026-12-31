"""Synthetic mapping and DOM selection regression; no linguistic claims."""
import os
import unittest
from playwright.sync_api import sync_playwright
from scripts.transliterate import Mapping, transliterate


class MixedEngineTests(unittest.TestCase):
    def test_mixed_output_selection(self):
        source = '\U00010b00\U00010b35 A\U0001f600'
        fixture = Mapping('X\u0301', 'fixture', 'row 1', 'independently-reviewed')
        result = transliterate(source, {source[0]: fixture, source[1]: fixture},
                               language='old-avestan', scheme='synthetic-test',
                               source_ids={'fixture'})
        self.assertEqual(result['output'], 'X\u0301\U00010b35 A\U0001f600')
        self.assertEqual(result['tokens'][1]['status'], 'language-mismatch')
        self.assertFalse(result['complete'])
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="rtl"><textarea id="source" dir="rtl"></textarea><textarea id="output" dir="auto" readonly></textarea></div>')
                page.locator('#source').fill(source)
                page.locator('#output').evaluate('(e,v)=>e.value=v', result['output'])
                self.assertEqual(page.locator('#output').evaluate('e=>getComputedStyle(e).direction'), 'ltr')
                for token in result['tokens']:
                    for element, prefix, key in [('#source', 'source', 'original'), ('#output', 'output', 'output')]:
                        span = [token[prefix+'Utf16Start'], token[prefix+'Utf16End']]
                        selected = page.locator(element).evaluate('(e,s)=>{e.setSelectionRange(...s);return e.value.slice(e.selectionStart,e.selectionEnd)}', span)
                        self.assertEqual(selected, token[key])
                self.assertEqual(page.locator('#source').input_value(), source)
            finally:
                browser.close()
