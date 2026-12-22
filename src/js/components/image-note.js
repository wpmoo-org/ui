const instances = new WeakMap();
const VIEWPORT_MARGIN = 8;
const DIALOG = "dialog, [role='dialog'], [role='alertdialog']";

export default class ImageNote {
  static getInstance(element) {
    return element?.nodeType === 1 ? instances.get(element) || null : null;
  }

  static getOrCreateInstance(element) {
    return ImageNote.getInstance(element) || new ImageNote(element);
  }

  constructor(element) {
    if (element?.nodeType !== 1 || !element.matches("details[data-image-note]")) {
      throw new TypeError("ImageNote requires a details[data-image-note] root element.");
    }
    const existing = instances.get(element);
    if (existing) {
      return existing;
    }

    this._element = element;
    this._trigger = element.querySelector(":scope > summary");
    this._slip = element.querySelector(".image-note-slip");
    if (!this._trigger || !this._slip) {
      throw new TypeError("ImageNote requires a summary and an .image-note-slip element.");
    }
    this._listeners = [];

    const documentRoot = element.ownerDocument;
    const place = () => this._place();
    this._listen(element, "toggle", place);
    this._listen(element, "pointerenter", place);
    this._listen(this._trigger, "click", place);
    this._listen(documentRoot.defaultView, "resize", place);
    this._listen(element, "pointerleave", () => {
      delete element.dataset.imageNoteDismissed;
    });
    // Capture: an Escape that closes the note must not also close a Dialog
    // around it, and a host that stops propagation must not keep it open.
    this._listen(documentRoot, "keydown", (event) => this._handleKeydown(event), true);
    // iOS sends no click for a tap on plain content, so listen for both.
    const closeOutside = (event) => {
      if (!element.contains(event.target)) {
        element.open = false;
      }
    };
    this._listen(documentRoot, "pointerup", closeOutside, true);
    this._listen(documentRoot, "click", closeOutside, true);

    instances.set(element, this);
    place();
  }

  dispose() {
    if (instances.get(this._element) !== this) {
      return;
    }
    this._listeners.forEach((release) => release());
    this._listeners = [];
    this._slip.style.removeProperty("--moo-image-note-shift");
    delete this._element.dataset.imageNoteDismissed;
    instances.delete(this._element);
  }

  _listen(target, type, handler, options) {
    target.addEventListener(type, handler, options);
    this._listeners.push(() => target.removeEventListener(type, handler, options));
  }

  _handleKeydown(event) {
    if (event.key !== "Escape") {
      return;
    }
    const element = this._element;
    const hovered = element.matches(":hover") && !("imageNoteDismissed" in element.dataset);
    if (!element.open && !hovered) {
      return;
    }
    // Escape belongs to the dialog that holds the focus, unless the note lies
    // inside it.
    const active = element.ownerDocument.activeElement;
    const dialog = active?.closest(DIALOG);
    if (dialog && !dialog.contains(element)) {
      return;
    }
    if (this._slip.contains(active)) {
      this._trigger.focus({ preventScroll: true });
    }
    const wasOpen = element.open;
    element.open = false;
    if (hovered) {
      element.dataset.imageNoteDismissed = "";
    }
    // A slip that only shows on hover does not use up the key: the page may
    // need it too. A dialog around the note must still stay open, and a modal
    // <dialog> closes on any Escape that is not cancelled.
    if (wasOpen || element.closest(DIALOG)) {
      event.preventDefault();
      event.stopPropagation();
    }
  }

  // Moves the slip sideways, just far enough to stay inside the viewport.
  _place() {
    const style = this._slip.style;
    style.removeProperty("--moo-image-note-shift");
    const box = this._slip.getBoundingClientRect();
    if (!box.width) {
      return;
    }
    const limit = this._element.ownerDocument.documentElement.clientWidth - VIEWPORT_MARGIN;
    const shift = Math.max(Math.min(0, limit - box.right), VIEWPORT_MARGIN - box.left);
    if (shift) {
      style.setProperty("--moo-image-note-shift", `${shift}px`);
    }
  }
}

export function initImageNotes(root = document) {
  const notes = Array.from(root.querySelectorAll("details[data-image-note]"))
    .map((element) => ImageNote.getOrCreateInstance(element));
  return () => notes.forEach((note) => note.dispose());
}
