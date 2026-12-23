// The row of cards is a native scroll container and works without this module.
// Bootstrap's Carousel cannot show several linked cards at once, so this adds
// what a scrollbar gives less clearly: a line for the part in view and two
// buttons that move by the cards in view. Both appear only while cards lie
// outside the row. It never moves the row on its own.
const instances = new WeakMap();

export default class CardCarousel {
  static getInstance(element) {
    return element?.nodeType === 1 ? instances.get(element) || null : null;
  }

  static getOrCreateInstance(element) {
    return CardCarousel.getInstance(element) || new CardCarousel(element);
  }

  constructor(element) {
    if (element?.nodeType !== 1 || !element.matches("[data-card-carousel]")) {
      throw new TypeError("CardCarousel requires a [data-card-carousel] root element.");
    }
    const existing = instances.get(element);
    if (existing) {
      return existing;
    }

    this._element = element;
    this._window = element.ownerDocument.defaultView;
    this._track = element.querySelector("[data-card-carousel-track]");
    this._controls = element.querySelector("[data-card-carousel-controls]");
    this._previous = this._controls?.querySelector(".card-carousel-previous");
    this._next = this._controls?.querySelector(".card-carousel-next");
    if (!this._track || !this._previous || !this._next) {
      throw new TypeError("CardCarousel requires a track and its previous and next buttons.");
    }
    this._listeners = [];
    this._frame = 0;

    const queue = () => {
      this._window.cancelAnimationFrame(this._frame);
      this._frame = this._window.requestAnimationFrame(() => this.refresh());
    };
    this._listen(this._previous, "click", () => this.previous());
    this._listen(this._next, "click", () => this.next());
    this._listen(this._track, "scroll", queue, { passive: true });
    this._observer = new this._window.ResizeObserver(queue);
    this._observer.observe(this._track);

    instances.set(element, this);
    this.refresh();
  }

  dispose() {
    if (instances.get(this._element) !== this) {
      return;
    }
    this._window.cancelAnimationFrame(this._frame);
    this._observer.disconnect();
    this._listeners.forEach((release) => release());
    this._listeners = [];
    this._controls.hidden = true;
    this._controls.style.removeProperty("--moo-card-carousel-from");
    this._controls.style.removeProperty("--moo-card-carousel-share");
    [this._previous, this._next].forEach((button) => button.removeAttribute("aria-disabled"));
    delete this._element.dataset.cardCarouselReady;
    instances.delete(this._element);
  }

  previous() {
    this._move(-1);
  }

  next() {
    this._move(1);
  }

  /** Reads the row again; call it after adding or removing cards. */
  refresh() {
    const { scrollWidth, clientWidth } = this._track;
    const room = scrollWidth - clientWidth;
    // Right-to-left rows count from zero down to a negative number.
    const position = Math.abs(this._track.scrollLeft);
    this._controls.hidden = room <= 1;
    this._element.toggleAttribute("data-card-carousel-ready", room > 1);
    this._controls.style.setProperty("--moo-card-carousel-from", String(position / scrollWidth || 0));
    this._controls.style.setProperty("--moo-card-carousel-share", String(clientWidth / scrollWidth || 1));
    this._previous.setAttribute("aria-disabled", String(position <= 1));
    this._next.setAttribute("aria-disabled", String(position >= room - 1));
  }

  _listen(target, type, handler, options) {
    target.addEventListener(type, handler, options);
    this._listeners.push(() => target.removeEventListener(type, handler, options));
  }

  // Moves by the whole cards in view; the snap points set the row down.
  _move(direction) {
    const [first, second] = this._track.children;
    if (!first || !second) {
      return;
    }
    const style = this._window.getComputedStyle(this._track);
    const pitch = Math.abs(second.getBoundingClientRect().left - first.getBoundingClientRect().left);
    const gap = pitch - first.getBoundingClientRect().width;
    const width = this._track.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    // A hundredth of a card absorbs rounded widths.
    const cards = Math.max(1, Math.floor((width + gap) / pitch + 0.01));
    const sign = style.direction === "rtl" ? -1 : 1;
    this._track.scrollBy({ left: sign * direction * cards * pitch });
  }
}

export function initCardCarousels(root = document) {
  const carousels = Array.from(root.querySelectorAll("[data-card-carousel]"))
    .map((element) => CardCarousel.getOrCreateInstance(element));
  return () => carousels.forEach((carousel) => carousel.dispose());
}
