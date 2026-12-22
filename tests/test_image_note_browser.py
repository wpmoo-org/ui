from __future__ import annotations

from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from build import create_environment
from tests.helpers import ROOT, CatalogTestCase
from tests.helpers.browser_harness import launch_certification_browser

PAGE = '''
{% from "components/image_note.html.jinja" import image_note %}
<!doctype html><html dir="{{ direction }}"><head><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="/moo-ui.css"></head><body>
<div class="moo-ui" data-bs-theme="light" dir="{{ direction }}">
  <main class="p-3">
    <button type="button" id="before">Before</button>
    <div class="card mt-5"><div class="position-relative" id="linked"><div class="ratio ratio-16x9 bg-secondary"></div>
      {{ image_note("Photo: Example Archive", label="Image credit", id="first") }}</div>
      <a class="stretched-link" href="#followed">Card link</a></div>
    <div class="d-flex justify-content-end mt-5"><div class="position-relative" id="edge">
      <div class="bg-secondary p-4"></div>
      {{ image_note("Photo: a long credit line that is much wider than its small image", label="Image credit", id="second") }}</div></div>
    <div class="mt-5"><div class="position-relative" id="end-box" style="width: 6rem">
      <div class="bg-secondary p-4"></div>
      {{ image_note("Photo: a long credit line that is much wider than its small image", label="Image credit", placement="end", id="third") }}</div></div>
  </main>
</div>
<script type="module">
  import { initImageNotes } from "/image-note.js";
  window.disposeNotes = initImageNotes(document);
  document.body.dataset.ready = "true";
</script>
</body></html>'''


class ImageNoteBrowserTests(CatalogTestCase):
    def test_image_note_interaction(self) -> None:
        build = self.run_build()
        self.assertEqual(build.returncode, 0, build.stderr)
        template = create_environment().from_string(PAGE)
        assets = {
            "/moo-ui.css": ((ROOT / "dist/assets/css/moo-ui.css").read_bytes(), "text/css"),
            "/image-note.js": ((ROOT / "src/js/components/image-note.js").read_bytes(), "text/javascript"),
        }

        with sync_playwright() as playwright:
            browser = launch_certification_browser(playwright)
            try:
                for direction, width, touch in (("ltr", 1280, False), ("ltr", 375, True), ("rtl", 768, True)):
                    with self.subTest(direction=direction, width=width, touch=touch):
                        context = browser.new_context(
                            viewport={"width": width, "height": 800}, has_touch=touch, reduced_motion="reduce"
                        )
                        try:
                            self.run_interaction(context, template.render(direction=direction), assets, touch)
                        finally:
                            context.close()
            finally:
                browser.close()

    def run_interaction(self, context, html: str, assets: dict, touch: bool) -> None:
        page = context.new_page()

        def serve(route):
            path = urlparse(route.request.url).path
            if path == "/probe":
                route.fulfill(body=html, content_type="text/html")
            elif path in assets:
                body, kind = assets[path]
                route.fulfill(body=body, content_type=kind)
            else:
                route.fulfill(status=404, body="Unknown fixture asset")

        page.route("http://note.invalid/**", serve)
        page.goto("http://note.invalid/probe")
        page.wait_for_function("document.body.dataset.ready === 'true'")

        note = page.locator("#first")
        trigger = note.locator("summary")
        slip = note.locator(".image-note-slip")

        def is_open(selector: str = "#first") -> bool:
            return page.evaluate("selector => document.querySelector(selector).open", selector)

        # Focus alone keeps the note closed; Enter opens it and Escape closes it.
        page.locator("#before").focus()
        page.keyboard.press("Tab")
        expect(trigger).to_be_focused()
        self.assertFalse(is_open())
        page.keyboard.press("Enter")
        expect(slip).to_be_visible()
        self.assertTrue(is_open())
        page.keyboard.press("Escape")
        self.assertFalse(is_open())
        expect(trigger).to_be_focused()

        # A click or tap opens it above the card's stretched link; the next one
        # outside closes it.
        activate = (lambda locator: locator.tap()) if touch else (lambda locator: locator.click())
        activate(trigger)
        self.assertTrue(is_open())
        self.assertNotIn("#followed", page.url)
        activate(page.locator("#before"))
        self.assertFalse(is_open())

        # The slip stays inside the viewport beside either edge, and its tip
        # keeps pointing at the sign.
        for selector in ("#first", "#second", "#third"):
            activate(page.locator(f"{selector} summary"))
            page.wait_for_function("selector => document.querySelector(selector).open", arg=selector)
            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
            left, right, width = page.evaluate(
                """selector => {
                  const box = document.querySelector(`${selector} .image-note-slip`).getBoundingClientRect();
                  return [box.left, box.right, document.documentElement.clientWidth];
                }""",
                selector,
            )
            self.assertGreaterEqual(left, 0, selector)
            self.assertLessEqual(right, width, selector)
            page.keyboard.press("Escape")
            self.assertFalse(is_open(selector))

        # The end placement puts the sign at the box's inline end.
        self.assertTrue(page.evaluate('''() => {
          const box = document.querySelector("#end-box").getBoundingClientRect();
          const sign = document.querySelector("#third").getBoundingClientRect();
          const rtl = getComputedStyle(document.querySelector("#end-box")).direction === "rtl";
          return Math.abs(rtl ? sign.left - box.left : box.right - sign.right) < 4;
        }'''))

        # Escape goes to a focused dialog outside the note first.
        activate(trigger)
        page.evaluate('''() => {
          const dialog = document.createElement("div");
          dialog.id = "other-dialog";
          dialog.setAttribute("role", "dialog");
          dialog.innerHTML = "<button type='button'>Close</button>";
          dialog.addEventListener("keydown", (event) => {
            if (event.key === "Escape") dialog.remove();
          });
          document.querySelector("#before").after(dialog);
          dialog.firstElementChild.focus();
        }''')
        page.keyboard.press("Escape")
        expect(page.locator("#other-dialog")).to_have_count(0)
        self.assertTrue(is_open())
        page.keyboard.press("Escape")
        self.assertFalse(is_open())

        # A slip shown by hover alone hides on Escape and leaves the key to the page.
        if not touch:
            page.evaluate('''() => {
              window.pageEscapes = 0;
              window.addEventListener("keydown", (event) => {
                if (event.key === "Escape") window.pageEscapes += 1;
              });
            }''')
            page.mouse.move(0, 0)
            trigger.hover()
            expect(slip).to_be_visible()
            page.keyboard.press("Escape")
            expect(slip).to_be_hidden()
            self.assertEqual(page.evaluate("window.pageEscapes"), 1)
            page.mouse.move(0, 0)

        # Inside a modal dialog, Escape closes the note first and the dialog next.
        page.evaluate('''() => {
          const dialog = document.createElement("dialog");
          dialog.id = "modal";
          document.querySelector("#edge").after(dialog);
          dialog.append(document.querySelector("#edge"));
          dialog.showModal();
        }''')
        modal_trigger = page.locator("#second summary")
        modal_trigger.focus()
        page.keyboard.press("Enter")
        self.assertTrue(is_open("#second"))
        page.keyboard.press("Escape")
        self.assertFalse(is_open("#second"))
        self.assertTrue(is_open("#modal"))
        page.keyboard.press("Escape")
        self.assertFalse(is_open("#modal"))

        # Dispose removes the script behavior and keeps the native toggle.
        page.evaluate("window.disposeNotes()")
        trigger.focus()
        page.keyboard.press("Enter")
        self.assertTrue(is_open())
        page.keyboard.press("Escape")
        self.assertTrue(is_open())
