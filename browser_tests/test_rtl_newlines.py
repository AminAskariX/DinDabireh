"""Synthetic source preservation across browser newline normalization."""
import os
import unittest
from playwright.sync_api import sync_playwright


class RTLNewlineTests(unittest.TestCase):
    def test_dom_source_preserves_crlf_while_editor_normalizes(self):
        source = '\U00010b00\r\nABC\r\U00010b35'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<pre dir="rtl"></pre><textarea dir="rtl"></textarea>')
                original = page.locator('pre')
                editor = page.locator('textarea')
                original.evaluate('(e,s)=>e.textContent=s', source)
                editor.evaluate('(e,s)=>e.value=s', source)
                self.assertEqual(original.text_content(), source)
                self.assertEqual(editor.input_value(), source.replace('\r\n', '\n').replace('\r', '\n'))
                self.assertEqual(original.evaluate('e=>getComputedStyle(e).direction'), 'rtl')
            finally:
                browser.close()

    def test_isolated_latin_label_does_not_change_source_order(self):
        source = '\U00010b00\U00010b01'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="rtl"><span id="a"></span> <bdi dir="ltr">ABC-123</bdi></div>')
                span = page.locator('#a')
                span.evaluate('(e,s)=>e.textContent=s', source)
                self.assertEqual(span.text_content(), source)
                positions = span.evaluate('''e=>[0,2].map(i=>{const r=document.createRange();r.setStart(e.firstChild,i);r.setEnd(e.firstChild,i+2);return r.getBoundingClientRect().x})''')
                self.assertGreater(positions[0], positions[1])
                self.assertEqual(page.locator('bdi').evaluate('e=>getComputedStyle(e).unicodeBidi'), 'isolate')
            finally:
                browser.close()


    def test_selection_preserves_logical_order(self):
        source = '\U00010b00\U00010b01\U00010b02'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<textarea dir="rtl"></textarea>')
                editor = page.locator('textarea')
                editor.fill(source)
                editor.evaluate('e=>e.setSelectionRange(2,4)')
                self.assertEqual(editor.evaluate('e=>e.value.slice(e.selectionStart,e.selectionEnd)'), source[1])
                editor.evaluate('e=>e.setRangeText("X",2,4,"select")')
                self.assertEqual(editor.input_value(), source[0] + 'X' + source[2])
            finally:
                browser.close()


    def test_dom_range_offsets_preserve_original_newlines(self):
        source = '\U00010b00\r\nA\r\U00010b35'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<pre dir="rtl"></pre>')
                pre = page.locator('pre')
                pre.evaluate('(e,s)=>e.textContent=s', source)
                offset = 0
                for char in source:
                    length = len(char.encode('utf-16-le')) // 2
                    actual = pre.evaluate('''(e,s)=>{const r=document.createRange();r.setStart(e.firstChild,s[0]);r.setEnd(e.firstChild,s[1]);return r.toString()}''', [offset, offset+length])
                    self.assertEqual(actual, char)
                    offset += length
                self.assertEqual(pre.text_content(), source)
            finally:
                browser.close()


    def test_isolated_source_in_ltr_container(self):
        source = '\U00010b00\U00010b01'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<div dir="ltr">ABC <bdi dir="rtl"></bdi> 123</div>')
                span = page.locator('bdi')
                span.evaluate('(e,s)=>e.textContent=s', source)
                self.assertEqual(span.text_content(), source)
                positions = span.evaluate('''e=>[0,2].map(i=>{const r=document.createRange();r.setStart(e.firstChild,i);r.setEnd(e.firstChild,i+2);return r.getBoundingClientRect().x})''')
                self.assertGreater(positions[0], positions[1])
                self.assertEqual(span.evaluate('e=>getComputedStyle(e).unicodeBidi'), 'isolate')
            finally:
                browser.close()


    def test_source_is_rendered_as_text_not_markup(self):
        source = '\U00010b00<script>window.sourceExecuted=true</script>\U00010b01'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                page = browser.new_page()
                page.set_content('<pre dir="rtl"></pre>')
                pre = page.locator('pre')
                pre.evaluate('(e,s)=>e.textContent=s', source)
                self.assertEqual(pre.text_content(), source)
                self.assertEqual(pre.locator('script').count(), 0)
                self.assertFalse(page.evaluate('Boolean(window.sourceExecuted)'))
            finally:
                browser.close()
