// views/drawing/params.js — các ô thông số của tab Tạo bản vẽ <-> dữ liệu gửi backend.
// Tên nhóm / tham số khớp services/drawing/spec.py; min/max lấy từ GET /api/draw/schema (applySchema).
// Chủ ghi của các ô này là file này (và drawing.js qua setLayoutFields); canvas chỉ đọc.
import { MACHINE } from "../../core/config.js";
import { t } from "../../core/i18n.js";

const INK_SET_COLOR_KEYS = {
    kdn: ["colorRed", "colorNavy", "colorBlack"],
    rybk: ["colorYellow", "colorRed", "colorBlue", "colorBlack"],
    cmyk: ["colorYellow", "colorMagenta", "colorCyan", "colorBlack"],
};
const COLOR_KEY_MAP = {
    yellow: "colorYellow", orange: "colorOrange", red: "colorRed", magenta: "colorMagenta",
    purple: "colorPurple", cyan: "colorCyan", blue: "colorBlue", navy: "colorNavy",
    green: "colorGreen", brown: "colorBrown", gray: "colorGray", black: "colorBlack",
};

const $ = (id) => document.getElementById(id);

// Khổ giấy dự phòng khi chưa tải được schema (backend là nguồn chính: spec.PAPERS).
const PAPERS_FALLBACK = { a4: { w: 210, h: 297 }, a5: { w: 148, h: 210 }, a6: { w: 105, h: 148 }, letter: { w: 215.9, h: 279.4 } };
const FORM_KEY = "extruxy-draw-form-v1";

// [id ô, nhóm, tên tham số, kiểu]  kiểu: num | int | bool | str | optnum | optint (trống = bỏ qua, backend tự tính)
const FIELDS = [
    ["drawing-margin", "layout", "margin_mm", "num"],
    ["drawing-fit-mode", "layout", "fit", "str"],
    ["drawing-center", "layout", "center", "bool"],
    ["drawing-flip-x", "layout", "flip_x", "bool"],
    ["drawing-flip-y", "layout", "flip_y", "bool"],
    ["drawing-reverse", "layout", "reverse", "bool"],
    ["drawing-rotate", "layout", "rotate", "int"],
    ["drawing-offset-x", "layout", "offset_x_mm", "num"],
    ["drawing-offset-y", "layout", "offset_y_mm", "num"],
    ["drawing-width", "layout", "width_mm", "optnum"],
    ["drawing-height", "layout", "height_mm", "optnum"],
    ["draw-feed", "gcode", "draw_feed", "num"],
    ["travel-feed", "gcode", "travel_feed", "num"],
    ["draw-pen-up-z", "gcode", "pen_up_z", "num"],
    ["draw-pen-down-z", "gcode", "pen_down_z", "num"],
    ["pen-down-feed", "gcode", "pen_down_feed", "optnum"],
    ["pen-delay-down", "gcode", "delay_down_s", "num"],
    ["pen-delay-up", "gcode", "delay_up_s", "num"],
    ["simplify-tolerance", "optimize", "simplify_tolerance_mm", "num"],
    ["merge-tolerance", "optimize", "merge_tolerance_mm", "num"],
    ["min-path-length", "optimize", "min_length_mm", "num"],
    ["optimize-order", "optimize", "sort", "bool"],
    ["optimize-group-levels", "optimize", "group_levels", "bool"],
    ["optimize-bridge", "optimize", "bridge", "bool"],
    ["optimize-two-opt", "optimize", "two_opt", "bool"],
    ["optimize-passes", "optimize", "passes", "int"],
    ["image-black-point", "raster", "black_point", "int"],
    ["image-white-point", "raster", "white_point", "int"],
    ["image-gamma", "raster", "gamma", "num"],
    ["image-contrast", "raster", "contrast", "num"],
    ["image-max-side", "raster", "max_side_px", "optint"],
    ["image-auto-levels", "raster", "auto_levels", "bool"],
    ["image-sharpen", "raster", "sharpen", "num"],
    ["image-clahe", "raster", "clahe", "bool"],
    ["image-denoise", "raster", "denoise", "bool"],
    ["style-kind", "style", "kind", "str"],
    ["style-outline", "style", "outline_overlay", "bool"],
    ["style-soft", "style", "soft_levels", "bool"],
    ["style-am-fill", "style", "am_fill", "bool"],
    ["style-unlimited", "style", "unlimited", "bool"],
    ["style-invert", "style", "invert", "bool"],
    ["style-levels", "style", "levels", "int"],
    ["style-refine", "style", "refine_passes", "int"],
    ["style-angle", "style", "angle", "num"],
    ["style-spacing", "style", "spacing_mm", "optnum"],
    ["style-amplitude", "style", "amplitude_mm", "optnum"],
    ["style-outline-detail", "style", "outline_detail", "str"],
    ["style-xdog", "style", "outline_xdog", "bool"],
    ["style-linefill-fill", "style", "linefill_fill", "str"],
    ["style-linefill-color", "style", "linefill_color", "str"],
    ["style-linefill-color-style", "style", "linefill_color_style", "str"],
    ["style-linefill-degrid", "style", "linefill_degrid", "bool"],
    ["style-linefill-shade", "style", "linefill_shade", "bool"],
    ["palette-mode", "palette", "mode", "str"],
    ["palette-colors", "palette", "colors", "int"],
    ["palette-ink-set", "palette", "ink_set", "str"], ["palette-ink-boost", "palette", "ink_boost", "num"],
    ["palette-ink-c1", "palette", "ink_c1", "str"], ["palette-ink-c2", "palette", "ink_c2", "str"],
    ["palette-ink-c3", "palette", "ink_c3", "str"], ["palette-ink-c4", "palette", "ink_c4", "str"],
    ["palette-ink-w1", "palette", "ink_w1", "optnum"], ["palette-ink-w2", "palette", "ink_w2", "optnum"],
    ["palette-ink-w3", "palette", "ink_w3", "optnum"], ["palette-ink-w4", "palette", "ink_w4", "optnum"]
];

// Các ô thuộc từng bản vẽ cụ thể (vị trí/khung): không nhớ giữa các lần mở trang.
const PER_DRAWING = new Set(["drawing-offset-x", "drawing-offset-y", "drawing-width", "drawing-height",
    "drawing-rotate", "drawing-center", "drawing-flip-x", "drawing-flip-y", "drawing-reverse"]);

let schema = null;

function read(id, type) {
    const el = $(id);
    if (!el) return undefined;
    if (type === "bool") return el.checked;
    if (type === "str") return el.value;
    if (el.value.trim() === "") return undefined;        // trống: bỏ qua, backend dùng mặc định / tự tính
    const v = Number(el.value);
    if (!Number.isFinite(v)) return undefined;
    return type === "int" || type === "optint" ? Math.round(v) : v;
}

function group(name) {
    const out = {};
    for (const [id, g, key, type] of FIELDS) {
        if (g !== name) continue;
        const v = read(id, type);
        if (v !== undefined) out[key] = v;
    }
    return out;
}

/* ---------- đọc dữ liệu để gửi ---------- */

export function papers() {
    return schema?.papers ?? PAPERS_FALLBACK;
}

// Bề rộng nét ĐO TRÊN GIẤY (mm). Mỗi bút dựng sẵn ghi số đó ở data-mm của <option> (index.html, khớp spec.PENS);
// "custom" lấy ô nhập tay. Backend dùng thẳng số này làm bề rộng nét (styles.LINE_WIDTH_RATIO = 1).
const PEN_FALLBACK_MM = 0.5;
export function penWidthMm() {
    const select = $("draw-pen-width");
    if (select?.value === "custom") {
        const v = Number($("draw-pen-width-custom")?.value);
        return Number.isFinite(v) && v > 0 ? v : PEN_FALLBACK_MM;
    }
    const mm = Number(select?.selectedOptions?.[0]?.dataset.mm);
    return Number.isFinite(mm) && mm > 0 ? mm : PEN_FALLBACK_MM;
}

export function paperSize() {
    const name = $("drawing-paper")?.value ?? "a4";
    if (name === "custom") {
        const w = Number($("drawing-paper-width")?.value);
        const h = Number($("drawing-paper-height")?.value);
        return { name, w: w > 0 ? w : 210, h: h > 0 ? h : 297 };
    }
    // "work" = cả vùng máy; gửi backend như khổ tùy chọn đúng bằng vùng máy (lề vẫn trừ ở ô Lề an toàn)
    if (name === "work") return { name: "custom", w: MACHINE.travelX, h: MACHINE.travelY };
    const p = papers()[name] ?? PAPERS_FALLBACK.a4;
    return { name, w: p.w, h: p.h };
}

// Dữ liệu cho lib/paper.js (canvas). width/height null = lấp đầy phần trong lề.
export function layoutInput() {
    const p = paperSize();
    const num = (id, fallback = 0) => { const v = Number($(id)?.value); return Number.isFinite(v) ? v : fallback; };
    const opt = (id) => { const raw = $(id)?.value.trim(); const v = Number(raw); return raw && Number.isFinite(v) ? v : null; };
    return {
        paperW: p.w, paperH: p.h, paperX: 0, paperY: 0,
        margin: num("drawing-margin", 5),
        width: opt("drawing-width"), height: opt("drawing-height"),
        fit: $("drawing-fit-mode")?.value ?? "contain",
        center: $("drawing-center")?.checked ?? true,
        offsetX: num("drawing-offset-x"), offsetY: num("drawing-offset-y"),
        flipX: $("drawing-flip-x")?.checked ?? false, flipY: $("drawing-flip-y")?.checked ?? false,
        rotate: Number($("drawing-rotate")?.value) || 0
    };
}

export function machineInput() {
    return { workW: MACHINE.travelX, workH: MACHINE.travelY };
}

// Nhóm `layout` gửi backend (đúng tên spec.LAYOUT).
export function layoutPayload() {
    const out = group("layout");
    const p = paperSize();
    out.paper = p.name;
    if (p.name === "custom") {
        out.paper_width_mm = p.w;
        out.paper_height_mm = p.h;
    }
    return out;
}

export function gcodePayload() {
    return { ...group("gcode"), pen_feed: MACHINE.penFeed };
}

export function machinePayload() {
    return {
        work_w: MACHINE.travelX, work_h: MACHINE.travelY,
        z_travel: MACHINE.travelZ ?? 5, rapid_feed: MACHINE.rapidFeed ?? 6000
    };
}

function referenceLayout(box) {
    const full = layoutPayload();
    const out = { paper: full.paper };
    for (const key of ["paper_width_mm", "paper_height_mm", "margin_mm"]) if (full[key] !== undefined) out[key] = full[key];
    if (box) {
        out.width_mm = Math.max(1, round2(box.w));
        out.height_mm = Math.max(1, round2(box.h));
    }
    return out;
}

// Khung vừa phần trong lề, theo hướng của ẢNH GỐC (đã trừ xoay 90/270): kích thước tham chiếu khi nạp mới.
export function innerBox() {
    const L = layoutInput();
    const w = L.paperW - 2 * L.margin;
    const h = L.paperH - 2 * L.margin;
    return L.rotate === 90 || L.rotate === 270 ? { w: h, h: w } : { w, h };
}

export function importOptions(quality, box) {
    return {
        optimize: group("optimize"),
        raster: { ...group("raster"), pen_width_mm: penWidthMm(), quality },
        style: group("style"),
        palette: group("palette"),
        layout: referenceLayout(box)
    };
}

/* ---------- ghi vào ô ---------- */

const round2 = (v) => Math.round(v * 100) / 100;
const floor2 = (v) => Math.floor(v * 100 + 1e-9) / 100;     // không bao giờ vượt phần trong lề do làm tròn

export function setLayoutFields({ width, height, offsetX, offsetY, center, rotate } = {}) {
    const set = (id, v) => { const el = $(id); if (el && v !== undefined) el.value = String(v); };
    if (width !== undefined) set("drawing-width", floor2(width));
    if (height !== undefined) set("drawing-height", floor2(height));
    if (offsetX !== undefined) set("drawing-offset-x", round2(offsetX));
    if (offsetY !== undefined) set("drawing-offset-y", round2(offsetY));
    if (center !== undefined && $("drawing-center")) $("drawing-center").checked = center;
    if (rotate !== undefined && $("drawing-rotate")) $("drawing-rotate").value = String(rotate);
    syncVisibility();
}

// Tờ nhấc bút (Cài đặt → "Dùng hàng N"): đặt thời gian chờ và tốc độ hạ cho lần sinh G-code sau, nhớ như người dùng gõ.
export function setTiming(delay, downFeed) {
    for (const id of ["pen-delay-down", "pen-delay-up"]) if ($(id)) $(id).value = String(delay);
    if ($("pen-down-feed")) $("pen-down-feed").value = String(downFeed);
    saveForm();
}

export function setPenZ(upZ, downZ) {
    if ($("draw-pen-up-z")) $("draw-pen-up-z").value = String(upZ);
    if ($("draw-pen-down-z")) $("draw-pen-down-z").value = String(downZ);
}

// Hiện/ẩn các ô phụ thuộc lựa chọn khác.
export function syncVisibility() {
    const center = $("drawing-center")?.checked ?? true;
    if ($("drawing-offset-row")) $("drawing-offset-row").hidden = center;
    if ($("drawing-paper-custom")) $("drawing-paper-custom").hidden = $("drawing-paper")?.value !== "custom";
    const customPen = $("draw-pen-width")?.value === "custom";
    const penLabel = $("draw-pen-width-custom")?.closest("label");
    if (penLabel) penLabel.hidden = !customPen;
    const kind = $("style-kind")?.value;
    const amp = $("style-amplitude")?.closest("label");
    if (amp) amp.hidden = kind !== "wave";                        // biên độ chỉ dùng cho kiểu Sóng
    // Nét viền và Nét + mảng không gạch theo mức: ẩn số mức / khoảng cách / sửa sai; Nét + mảng giữ góc nếu chọn gạch kín
    const outlineOnly = kind === "outline";
    const linefillOnly = kind === "linefill";
    const fillMethod = $("style-linefill-fill")?.value;
    for (const id of ["style-levels", "style-spacing"]) {
        const label = $(id)?.closest("label");
        if (label) label.hidden = outlineOnly || linefillOnly;
    }
    const angleLabel = $("style-angle")?.closest("label");
    if (angleLabel) angleLabel.hidden = outlineOnly || (linefillOnly && fillMethod !== "hatch");
    const refine = $("style-refine")?.closest("label");
    if (refine) refine.hidden = outlineOnly || linefillOnly || kind === "flow";   // vòng sửa sai không áp cho Nét viền, Nét + mảng và Theo dáng ảnh (backend styles.REFINE_KINDS)
    // Sóng biến thiên và Theo dáng ảnh không chia mức: ẩn số mức và ô chuyển mức mềm
    const unlimitedLabel = $("style-unlimited")?.closest("label");
    if (unlimitedLabel) unlimitedLabel.hidden = !["crosshatch", "flow", "wave_am"].includes(kind);   // Nét viền, Nét + mảng và Xoắn ốc chỉ có một chế độ
    const unlimited = Boolean($("style-unlimited")?.checked) && !unlimitedLabel?.hidden;
    const levelless = outlineOnly || linefillOnly || kind === "wave_am" || kind === "flow" || unlimited; // Bỏ giới hạn luôn dùng 8 mức
    const levels = $("style-levels")?.closest("label");
    if (levels) levels.hidden = levelless;
    const soft = $("style-soft")?.closest("label");
    if (soft) soft.hidden = levelless;
    const amFill = $("style-am-fill")?.closest("label");
    if (amFill) amFill.hidden = kind !== "wave_am";                    // chỉ sóng biến thiên bớt đường ở vùng sáng
    const xdog = $("style-xdog")?.closest("label");
    if (xdog) xdog.hidden = !outlineOnly;                         // lớp viền phủ lên kiểu tô luôn dùng XDoG (backend)
    const overlay = $("style-outline")?.closest("label");
    if (overlay) overlay.hidden = outlineOnly || linefillOnly;
    const detail = $("style-outline-detail")?.closest("label");
    if (detail) detail.hidden = linefillOnly || !(outlineOnly || $("style-outline")?.checked);
    const paletteMode = $("palette-mode")?.value;
    // Nét + mảng nhiều bút: backend đi nhánh raster._linefill_color_prep, KHÔNG đọc "Loại ảnh đầu vào" (linefill_color)
    // và "Tô khối vùng xám" (linefill_shade) -> ẩn; vẫn đọc linefill_fill, linefill_degrid -> giữ
    const lfMulti = linefillOnly && paletteMode !== "mono";
    const lfMonoOnly = ["style-linefill-color", "style-linefill-shade"];
    for (const id of ["style-linefill-fill", "style-linefill-color", "style-linefill-degrid", "style-linefill-shade"]) {
        const lf = $(id)?.closest("label");
        if (lf) lf.hidden = !linefillOnly || (lfMulti && lfMonoOnly.includes(id));
    }
    const lfColorStyle = $("style-linefill-color-style")?.closest("label");
    if (lfColorStyle) lfColorStyle.hidden = !lfMulti;
    const colors = $("palette-colors")?.closest("label");
    if (colors) colors.hidden = paletteMode !== "multi";
    const inkSet = $("palette-ink-set")?.closest("label");
    if (inkSet) inkSet.hidden = paletteMode !== "inks";
    const inkBoost = $("palette-ink-boost")?.closest("label");
    if (inkBoost) inkBoost.hidden = paletteMode !== "inks";
    const inkSetVal = $("palette-ink-set")?.value;
    const customInks = paletteMode === "inks" && inkSetVal === "custom";
    const fourInks = inkSetVal === "cmyk" || inkSetVal === "rybk";
    for (let i = 1; i <= 4; i++) {                                         // bề rộng riêng từng bút: 3 bút ẩn ô 4; tự chọn ẩn ô màu trống
        const cLabel = $(`palette-ink-c${i}`)?.closest("label");
        if (cLabel) cLabel.hidden = !customInks;
        const w = $(`palette-ink-w${i}`)?.closest("label");
        if (w) {
            const customColor = $(`palette-ink-c${i}`)?.value ?? "";
            w.hidden = paletteMode !== "inks" || (customInks ? !customColor : (i === 4 && !fourInks));
            const colorKey = customInks ? COLOR_KEY_MAP[customColor] : INK_SET_COLOR_KEYS[inkSetVal]?.[i - 1];
            const span = w.querySelector("span");
            if (span && colorKey) {
                const fmt = t("drawing.palette.inkWidthFmt");
                if (fmt !== "drawing.palette.inkWidthFmt") {
                    span.textContent = fmt.replace("{n}", String(i)).replace("{color}", t(`drawing.palette.${colorKey}`));
                }
            }
        }
    }                    // Tách mực: chọn bộ bút (backend palette.INK_SETS)
    const lock = $("drawing-lock-ratio")?.checked;
    document.body.classList.toggle("draw-lock-ratio", Boolean(lock));
}

// Thông số sáng/tối để xem trước ngay trong trình duyệt (khớp tone.py; không có CLAHE / khử nhiễu).
export function toneSettings() {
    const num = (id, d) => { const v = Number($(id)?.value); return Number.isFinite(v) && $(id)?.value.trim() !== "" ? v : d; };
    return {
        auto: $("image-auto-levels")?.checked ?? true,
        black: num("image-black-point", 0), white: num("image-white-point", 255), gamma: num("image-gamma", 1) || 1,
        contrast: num("image-contrast", 1) || 1,
        invert: $("style-invert")?.checked ?? false
    };
}

// Cạnh dài tự chọn (điểm ảnh) nếu người dùng đặt, ngược lại null (backend tự tính).
export function maxSideOverride() {
    const v = Math.round(Number($("image-max-side")?.value));
    return Number.isFinite(v) && v > 0 ? v : null;
}

/* ---------- gửi / nhận qua "ảnh khách gửi" (views/customer.js) ---------- */
// Chỉ các ô tiền xử lý, kiểu nét, màu, bố trí, cỡ bút (KHÔNG có tốc độ / Z / chờ của G-code: khách không được đặt chúng).
// Thông số của khách là dữ liệu không tin cậy: khi nhận chỉ ghi vào đúng các ô trong danh sách này.
const CUSTOMER_GROUPS = new Set(["layout", "raster", "style", "palette"]);
const CUSTOMER_EXTRA = ["drawing-paper", "drawing-paper-width", "drawing-paper-height", "draw-pen-width", "draw-pen-width-custom",
    "drawing-lock-ratio", "draw-preset"];
const customerIds = () => [...FIELDS.filter(([, g]) => CUSTOMER_GROUPS.has(g)).map(([id]) => id), ...CUSTOMER_EXTRA];

export function customerSnapshot() {
    const values = {};
    for (const id of customerIds()) {
        const el = $(id);
        if (el) values[id] = el.type === "checkbox" ? el.checked : el.value;
    }
    return values;
}

export function customerRestore(values) {
    const allowed = new Set(customerIds());
    const safe = {};
    for (const [id, v] of Object.entries(values ?? {})) {
        if (allowed.has(id) && (typeof v === "string" || typeof v === "number" || typeof v === "boolean")) safe[id] = v;
    }
    setValues(safe);
}

// Ghi nhiều ô cùng lúc (bộ thông số dựng sẵn). Không phát sự kiện: drawing.js tự tạo lại nét sau đó.
export function setValues(values) {
    // Bản đã lưu trước 22/11/2026: "siêu chi tiết" là hai kiểu riêng, nay là kiểu gốc + ô Bỏ giới hạn
    const old = { crosshatch_detail: "crosshatch", flow_detail: "flow" }[values["style-kind"]];
    if (old) values = { ...values, "style-kind": old, "style-unlimited": true };
    for (const [id, v] of Object.entries(values)) {
        const el = $(id);
        if (!el) continue;
        if (el.type === "checkbox") el.checked = Boolean(v);
        else if (el.tagName !== "SELECT" || [...el.options].some((o) => o.value === String(v))) el.value = String(v);
    }
    syncToneSliders();
    syncVisibility();
    saveForm();
}

/* ---------- thanh trượt cạnh các ô tông ảnh (24/11/2026) ---------- */
// Ô số vẫn là chủ ghi và nguồn sự thật. Thanh trượt chỉ phản chiếu: kéo -> ghi vào ô số rồi phát "input" như khi gõ
// (xem trước tông chạy ngay trong trình duyệt, chưa tạo lại nét). Ô cần chính xác (khổ giấy, tốc độ, Z...) giữ nguyên ô số.
const TONE_SLIDER_IDS = ["image-black-point", "image-white-point", "image-gamma", "image-contrast", "image-sharpen"];

function syncToneSliders() {
    for (const id of TONE_SLIDER_IDS) {
        const number = $(id);
        const slider = number?.parentElement?.querySelector(".tone-slider");
        if (!slider) continue;
        for (const attr of ["min", "max", "step"]) slider[attr] = number[attr];      // min / max có thể vừa đổi theo schema
        slider.value = number.value.trim() === "" ? number.defaultValue : number.value;   // ô trống: hiện mặc định; ngoài khoảng: trình duyệt tự kẹp
    }
}

function initToneSliders() {
    for (const id of TONE_SLIDER_IDS) {
        const number = $(id);
        const label = number?.parentElement;
        if (!number || label.querySelector(".tone-slider")) continue;
        const slider = document.createElement("input");
        slider.type = "range";
        slider.className = "tone-slider";
        const name = label.querySelector("span");
        if (name) {
            name.id ||= `${id}-label`;
            slider.setAttribute("aria-labelledby", name.id);                        // theo cả khi đổi ngôn ngữ
        }
        slider.addEventListener("input", () => {
            number.value = slider.value;
            number.dispatchEvent(new Event("input", { bubbles: true }));
        });
        number.addEventListener("input", syncToneSliders);                          // gõ số -> thanh trượt theo
        label.classList.add("has-slider");                                          // CSS xếp ô số (trái) và thanh trượt (phải) cùng một hàng
        number.after(slider);                                                       // thứ tự DOM = thứ tự trên màn hình (Tab đi ô số rồi thanh trượt)
    }
    syncToneSliders();
}

/* ---------- schema, nhớ giá trị ---------- */

export function applySchema(data) {
    schema = data;
    for (const [id, g, key] of FIELDS) {
        const row = data.params?.[g]?.find((p) => p.name === key);
        const el = $(id);
        if (!row || !el || el.type !== "number") continue;
        if (row.min !== null && row.min !== undefined) el.min = String(row.min);
        if (row.max !== null && row.max !== undefined) el.max = String(row.max);
    }
    // Ô tốc độ chỉ chặn theo schema (20000), không theo tốc độ tối đa của máy: vượt thì backend cảnh báo
    // (feed_above_rapid), firmware tự chặn ở max_rate. Để thử tốc độ cao không bị ô nhập báo sai.
    syncToneSliders();
}

function saveForm() {
    const values = {};
    for (const [id, , , type] of FIELDS) {
        if (PER_DRAWING.has(id) || id === "draw-pen-up-z" || id === "draw-pen-down-z") continue;
        const el = $(id);
        if (el) values[id] = type === "bool" ? el.checked : el.value;
    }
    for (const id of ["drawing-paper", "drawing-paper-width", "drawing-paper-height", "draw-pen-width",
        "draw-pen-width-custom", "drawing-lock-ratio"]) {
        const el = $(id);
        if (el) values[id] = el.type === "checkbox" ? el.checked : el.value;
    }
    try { localStorage.setItem(FORM_KEY, JSON.stringify(values)); } catch { /* bị chặn */ }
}

function restoreForm() {
    let values = null;
    try { values = JSON.parse(localStorage.getItem(FORM_KEY) ?? "null"); } catch { /* hỏng */ }
    if (!values || typeof values !== "object") return;
    for (const [id, v] of Object.entries(values)) {
        const el = $(id);
        if (!el) continue;
        if (el.type === "checkbox") el.checked = Boolean(v);
        else if (el.tagName !== "SELECT" || [...el.options].some((o) => o.value === String(v))) el.value = String(v);
    }
}

/* ---------- mặc định của nhóm Tối ưu nét ---------- */

// Mặc định = giá trị trong schema backend (spec.OPTIMIZE); chưa có schema thì giá trị ghi sẵn trong index.html.
function optimizeDefault(id, key, type) {
    const el = $(id);
    const row = schema?.params?.optimize?.find((p) => p.name === key);
    if (type === "bool") return row ? Boolean(row.default) : el.defaultChecked;
    return row && row.default !== null && row.default !== undefined ? String(row.default) : el.defaultValue;
}

function setOptimizeField(id, key, type) {
    const el = $(id);
    if (!el) return;
    const value = optimizeDefault(id, key, type);
    if (type === "bool") el.checked = value;
    else el.value = value;
}

// Nút "Về mặc định": đặt lại cả nhóm Tối ưu nét (gộp nét, đơn giản hóa, bỏ nét ngắn, 2-opt, ...).
export function resetOptimize(onChange) {
    for (const [id, g, key, type] of FIELDS) if (g === "optimize") setOptimizeField(id, key, type);
    saveForm();
    onChange("import", "optimize-reset");
}

// `onChange(kind, id)` kind: "layout" (chỉ bố trí lại) | "import" (phải vector hóa lại) | "gcode" (chỉ tạo lại G-code)
export function initParams(onChange) {
    restoreForm();
    initToneSliders();
    setPenZ(MACHINE.gcodeUpZ, MACHINE.penDownZ);
    syncVisibility();

    const watch = (id, kind, eventName) => {
        $(id)?.addEventListener(eventName, () => {
            syncVisibility();
            saveForm();
            onChange(kind, id);
        });
    };
    for (const [id, g, , type] of FIELDS) {
        const kind = g === "layout" ? "layout" : g === "gcode" ? "gcode" : "import";
        watch(id, kind, type === "bool" || $(id)?.tagName === "SELECT" ? "change" : "input");
    }
    for (const id of ["drawing-paper", "drawing-paper-width", "drawing-paper-height"]) {
        watch(id, "layout", id === "drawing-paper" ? "change" : "input");
    }
    // Ô Tối ưu nét bị xóa trống hoặc chứa chữ: rời ô thì trả về mặc định (không để trống mà không biết đang dùng gì)
    for (const [id, g, key, type] of FIELDS) {
        if (g !== "optimize" || type === "bool") continue;
        $(id)?.addEventListener("change", () => {
            if (read(id, type) !== undefined) return;
            setOptimizeField(id, key, type);
            saveForm();
            onChange("import", id);
        });
    }
    $("optimize-reset-btn")?.addEventListener("click", () => resetOptimize(onChange));
    for (const id of ["draw-pen-width", "draw-pen-width-custom"]) watch(id, "import", id === "draw-pen-width" ? "change" : "input");
    $("drawing-lock-ratio")?.addEventListener("change", () => { syncVisibility(); saveForm(); });
    window.addEventListener("extruxy:language-changed", syncVisibility);
}
