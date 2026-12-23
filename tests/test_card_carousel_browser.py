from __future__ import annotations

from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from build import create_environment
from tests.helpers import ROOT, CatalogTestCase
from tests.helpers.browser_harness import launch_certification_browser

PAGE = '''
{% from "components/card_carousel.html.jinja" import card_carousel %}
{% macro card(name) %}<article class="card"><div class="card-body"><a href="#{{ name }}">{{ name }}</a></div></article>{% endmacro %}
<!doctype html><html dir="{{ direction }}"><head><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="/moo-ui.css"></head><body>
<div class="moo-ui" data-bs-theme="light" dir="{{ direction }}">
  <main class="p-3">
    {{ card_carousel([card("one"), card("two"), card("three"), card("four"), card("five"), card("six"), card("seven")], id="many", label="Many") }}
    {{ card_carousel([card("only")], id="few", label="Few") }}
    <div class="d-flex justify-content-center" id="flex-parent">
      {{ card_carousel([card("a"), card("b"), card("c"), card("d"), card("e")], id="centred", label="Centred") }}
    </div>
  </main>
</div>
<script type="module">
  import { initCardCarousels } from "/card-carousel.js";
  window.disposeCarousels = initCardCarousels(document);
  document.body.dataset.ready = "true";
</script>
</body></html>'''


class CardCarouselBrowserTests(CatalogTestCase):
    def test_card_carousel_interaction(self) -> None:
        build = self.run_build()
        self.assertEqual(build.returncode, 0, build.stderr)
        template = create_environment().from_string(PAGE)
        assets = {
            "/moo-ui.css": ((ROOT / "dist/assets/css/moo-ui.css").read_bytes(), "text/css"),
            "/card-carousel.js": ((ROOT / "src/js/components/card-carousel.js").read_bytes(), "text/javascript"),
        }

        with sync_playwright() as playwright:
            browser = launch_certification_browser(playwright)
            try:
                for direction, width in (("ltr", 1280), ("rtl", 1280), ("ltr", 375), ("rtl", 375)):
                    with self.subTest(direction=direction, width=width):
                        context = browser.new_context(
                            viewport={"width": width, "height": 800}, reduced_motion="reduce"
                        )
                        try:
                            self.run_interaction(context, template.render(direction=direction), assets, direction)
                        finally:
                            context.close()
            finally:
                browser.close()

    def run_interaction(self, context, html: str, assets: dict, direction: str) -> None:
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

        page.route("http://carousel.invalid/**", serve)
        page.goto("http://carousel.invalid/probe")
        page.wait_for_function("document.body.dataset.ready === 'true'")

        track = page.locator("#many-track")
        previous = page.locator("#many .card-carousel-previous")
        following = page.locator("#many .card-carousel-next")

        def position() -> float:
            return track.evaluate("element => element.scrollLeft")

        # Controls stand in for the scrollbar only where cards lie outside.
        expect(following).to_be_visible()
        expect(page.locator("#few [data-card-carousel-controls]")).to_be_hidden()
        self.assertEqual(track.evaluate("element => getComputedStyle(element).scrollbarWidth"), "none")
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"))

        # A flex parent that centres its children does not shrink the carousel.
        self.assertTrue(page.evaluate('''() => {
          const width = (id) => document.getElementById(id).getBoundingClientRect().width;
          return Math.abs(width("centred") - width("flex-parent")) < 1;
        }'''))

        # At the start the previous button is off but keeps its place. The pointer
        # cannot reach a button that is off; the keyboard can.
        expect(previous).to_have_attribute("aria-disabled", "true")
        previous.press("Enter")
        self.assertEqual(position(), 0)

        # Next follows the reading direction and ends on a card's edge.
        following.click()
        expect(previous).to_have_attribute("aria-disabled", "false")
        self.assertGreater(position() * (-1 if direction == "rtl" else 1), 0)
        self.assertTrue(track.evaluate('''element => {
          const style = getComputedStyle(element);
          const rtl = style.direction === "rtl";
          const box = element.getBoundingClientRect();
          const start = rtl ? box.right - parseFloat(style.paddingRight) : box.left + parseFloat(style.paddingLeft);
          return [...element.children].some((item) => {
            const edge = item.getBoundingClientRect();
            return Math.abs((rtl ? edge.right : edge.left) - start) < 2;
          });
        }'''))

        # The last page turns the next button off and leaves focus on it.
        for _ in range(8):
            following.press("Enter")
            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        expect(following).to_have_attribute("aria-disabled", "true")
        expect(following).to_be_focused()

        # Focus brings a card outside the row into view.
        page.locator('#many a[href="#one"]').focus()
        expect(previous).to_have_attribute("aria-disabled", "true")

        # Without the module the native scrollbar returns.
        page.evaluate("window.disposeCarousels()")
        expect(page.locator("#many [data-card-carousel-controls]")).to_be_hidden()
        self.assertNotEqual(track.evaluate("element => getComputedStyle(element).scrollbarWidth"), "none")
