"""Browser bidi regression using synthetic code points, not linguistic text.
Run explicitly with Python Playwright and installed Chromium.
"""
import os
import unittest
from playwright.sync_api import sync_playwright


class BrowserRTLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)
        self.page.set_content('<meta charset="utf-8"><div id="source" dir="rtl" style="font-size:32px;white-space:pre"></div><textarea id="editor" dir="rtl"></textarea>')

    def test_visual_order(self):
        self.page.eval_on_selector('#source', '(e) => e.textContent = "\\u{10B00}\\u{10B01}\\u{10B35}"')
        positions = self.page.eval_on_selector('#source', '''e => Array.from({length:3}, (_,i) => {const r=document.createRange(); r.setStart(e.firstChild,i*2); r.setEnd(e.firstChild,i*2+2); return r.getBoundingClientRect().x;})''')
        self.assertGreater(positions[0], positions[1])
        self.assertGreater(positions[1], positions[2])

    def test_mixed_text_preserved(self):
        source = '\U00010b00\U00010b39 ABC 123 فارسی \U00010b35\u2066X\u2069'
        self.page.eval_on_selector('#source', '(e,s) => e.textContent=s', source)
        self.page.locator('#editor').fill(source)
        self.assertEqual(self.page.locator('#source').text_content(), source)
        self.assertEqual(self.page.locator('#editor').input_value(), source)
        self.assertEqual(self.page.eval_on_selector('#editor', 'e => e.value.length'), len(source.encode('utf-16-le')) // 2)


    def test_editor_selection_preserves_supplementary_character(self):
        source = 'A\U00010b00\U00010b35 فارسی'
        editor = self.page.locator('#editor')
        editor.fill(source)
        editor.evaluate('e => e.setSelectionRange(1, 3)')
        self.assertEqual(editor.evaluate('e => e.value.slice(e.selectionStart, e.selectionEnd)'), chr(0x10B00))
        editor.evaluate('e => e.setRangeText("X", 1, 3, "end")')
        self.assertEqual(editor.input_value(), 'AX\U00010b35 فارسی')
        self.assertEqual(editor.evaluate('e => e.selectionStart'), 2)


    def test_isolated_latin_run(self):
        source = '\U00010b00\u2066ABC\u2069\U00010b35'
        self.page.eval_on_selector('#source', '(e,s) => e.textContent=s', source)
        positions = self.page.eval_on_selector('#source', '''e => [[0,2],[3,4],[4,5],[5,6],[7,9]].map(([a,b]) => {const r=document.createRange(); r.setStart(e.firstChild,a); r.setEnd(e.firstChild,b); return r.getBoundingClientRect().x;})''')
        self.assertGreater(positions[0], positions[3])
        self.assertLess(positions[1], positions[2])
        self.assertLess(positions[2], positions[3])
        self.assertGreater(positions[1], positions[4])


    def test_ltr_host_rtl_island(self):
        self.page.set_content('<meta charset="utf-8"><div dir="ltr" style="font-size:32px"><span id="before">ABC</span><bdi id="island" dir="rtl"></bdi><span id="after">XYZ</span></div>')
        source = '\U00010b00\U00010b01\U00010b35'
        self.page.eval_on_selector('#island', '(e,s)=>e.textContent=s', source)
        positions = self.page.eval_on_selector('#island', '''e => Array.from({length:3}, (_,i) => {const r=document.createRange(); r.setStart(e.firstChild,i*2); r.setEnd(e.firstChild,i*2+2); return r.getBoundingClientRect().x;})''')
        self.assertGreater(positions[0], positions[1])
        self.assertGreater(positions[1], positions[2])
        self.assertLess(self.page.locator('#before').bounding_box()['x'], min(positions))
        self.assertGreater(self.page.locator('#after').bounding_box()['x'], max(positions))
        self.assertEqual(self.page.locator('#island').text_content(), source)


    def test_literal_markup_preserved_in_rtl_source(self):
        source = '\U00010b00 <b>ABC</b> \U00010b35'
        self.page.eval_on_selector('#source', '(e,s) => e.textContent=s', source)
        self.assertEqual(self.page.locator('#source').text_content(), source)
        self.assertEqual(self.page.locator('#source b').count(), 0)
        self.assertEqual(self.page.locator('#source').evaluate('e=>getComputedStyle(e).direction'), 'rtl')


if __name__ == '__main__':
    unittest.main()
