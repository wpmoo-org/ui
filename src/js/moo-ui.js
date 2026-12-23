import Combobox from "./components/combobox.js";
import ContextMenu from "./components/context-menu.js";
import DataTable from "./components/datatable.js";
import Datepicker, {
  MooCalendar,
  MooDateRangePicker,
} from "./components/datepicker.js";
import Sidebar from "./components/sidebar.js";
import Slider from "./components/slider.js";
import TableOfContents from "./components/toc.js";
import OverlayScrollbar from "./components/overlay-scrollbar.js";
import { initSheets } from "./components/sheet.js";
import FloatingPanel from "./components/floating-panel.js";
import ImageGallery from "./components/image-gallery.js";
import ImageNote from "./components/image-note.js";
import CardCarousel from "./components/card-carousel.js";
import ConsentManager from "./components/consent.js";
import PasswordRequirements from "./password-requirements.js";

async function loadChart() {
  const { default: Chart } = await import("./chart.js");
  return Chart;
}

const MooUI = {
  PasswordRequirements,
  FloatingPanel,
  ImageGallery,
  ImageNote,
  CardCarousel,
  ConsentManager,
  loadChart,
  Combobox,
  ContextMenu,
  DataTable,
  Datepicker,
  MooCalendar,
  MooDateRangePicker,
  Sidebar,
  Slider,
  TableOfContents,
  OverlayScrollbar,
  initSheets,
};

export {
  PasswordRequirements,
  FloatingPanel,
  ImageGallery,
  ImageNote,
  CardCarousel,
  ConsentManager,
  loadChart,
  Combobox,
  ContextMenu,
  DataTable,
  Datepicker,
  MooCalendar,
  MooDateRangePicker,
  Sidebar,
  Slider,
  TableOfContents,
  OverlayScrollbar,
  initSheets,
};

export default MooUI;
