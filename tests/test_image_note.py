import re
import subprocess
import unittest

from markupsafe import Markup

from build import ROOT, _load_evidence_index, create_environment


class ImageNoteTests(unittest.TestCase):
    def render_note(self, **values):
        template = create_environment().from_string(
            '{% from "components/image_note.html.jinja" import image_note %}'
            '{{ image_note(**values) }}'
        )
        return template.render(values=values)

    def test_note_is_a_closed_native_details_with_a_named_summary(self):
        output = self.render_note(text='Photo: Example', label='Image credit', id='credit')
        self.assertRegex(output, r'<details class="image-note" id="credit" data-image-note>')
        self.assertNotIn(' open', output)
        self.assertRegex(output, r'(?s)<summary class="image-note-trigger">.*<span class="visually-hidden">Image credit</span>\s*</summary>')
        self.assertRegex(output, r'<svg class="image-note-sign"[^>]* aria-hidden="true" focusable="false">')
        self.assertIn('<div class="image-note-slip">Photo: Example</div>', output)

    def test_values_are_escaped_and_safe_markup_is_kept(self):
        output = self.render_note(text='<b>x</b>', label='<i>', id='a" b', extra_class='c" d')
        self.assertIn('&lt;b&gt;x&lt;/b&gt;', output)
        self.assertIn('&lt;i&gt;', output)
        self.assertIn('id="a&#34; b"', output)
        self.assertIn('image-note c&#34; d"', output)
        linked = self.render_note(text=Markup('Photo: <a href="/license/">CC BY</a>'))
        self.assertIn('<a href="/license/">CC BY</a>', linked)

    def test_text_and_label_are_required(self):
        with self.assertRaisesRegex(Exception, 'Image note text is required'):
            self.render_note(text=' ')
        with self.assertRaisesRegex(Exception, 'Image note label is required'):
            self.render_note(text='Photo', label='')

    def test_placement_maps_to_the_end_class(self):
        self.assertIn('class="image-note"', self.render_note(text='Photo'))
        self.assertIn('class="image-note image-note-end"', self.render_note(text='Photo', placement='end'))
        with self.assertRaisesRegex(Exception, 'Unknown image note placement'):
            self.render_note(text='Photo', placement='left')

    def test_escape_is_left_to_a_focused_dialog_outside_the_note(self):
        script = """
import assert from "node:assert/strict";
import ImageNote from "./src/js/components/image-note.js";
const press = (dialogHoldsNote, { open = true, hovered = false } = {}) => {
  const dialog = dialogHoldsNote === null ? null : { contains: () => dialogHoldsNote };
  const note = Object.create(ImageNote.prototype);
  note._element = {
    open, dataset: {}, matches: () => hovered,
    closest: () => (dialogHoldsNote ? dialog : null),
    ownerDocument: { activeElement: { closest: () => dialog } },
  };
  note._slip = { contains: () => false };
  let stopped = false;
  let cancelled = false;
  note._handleKeydown({
    key: "Escape",
    preventDefault: () => { cancelled = true; },
    stopPropagation: () => { stopped = true; },
  });
  return [note._element.open, stopped, cancelled];
};
assert.deepEqual(press(null), [false, true, true]);
assert.deepEqual(press(true), [false, true, true]);
assert.deepEqual(press(false), [true, false, false]);
// Shown by hover alone: the page keeps the key, a dialog around the note does not.
const hover = { open: false, hovered: true };
assert.deepEqual(press(null, hover), [false, false, false]);
assert.deepEqual(press(true, hover), [false, true, true]);
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_styles_lie_above_stretched_links_and_respect_reduced_motion(self):
        source = (ROOT / 'scss/components/_image_note.scss').read_text(encoding='utf-8')
        root = re.search(r'\.image-note \{(.*?)\n\}', source, re.DOTALL).group(1)
        self.assertIn('z-index: 2;', root)
        self.assertIn('inset-inline-start:', root)
        before_motion, motion = source.split('@media (prefers-reduced-motion: no-preference)')
        self.assertNotIn('animation:', before_motion)
        self.assertIn('animation: moo-image-note-in', motion)
        # Focus alone must not open the note.
        self.assertNotIn(':focus-within', source)

    def test_source_evidence_does_not_claim_release_certification(self):
        evidence = _load_evidence_index()['image-note']
        self.assertEqual(evidence['latestEvidence']['status'], 'source-checked')
        self.assertFalse(evidence['accepted'])


if __name__ == '__main__':
    unittest.main()
