// views/beta/fonteditor.js — Trang con "Soạn font" trong tab Viết chữ (P15 B6 Bước 4–5).
// Dùng chung pointer events (`pointerdown`/`pointermove`/`pointerup`) cho chuột và bút cảm ứng; hàm thuần ở ./fontmodel.js.
import { api, ApiError } from "../../core/api.js";
import { t } from "../../core/i18n.js";
import {
    clampCoord,
    createHistory,
    deletePoint,
    deleteStroke,
    findNearestSegment,
    glyphGridGroups,
    insertPoint,
    movePoint,
    reverseStroke,
    simplifyStroke,
    validateGlyphDraft
} from "./fontmodel.js";

const $ = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";
const HIT_RADIUS = 1.8;

const F = {
    loaded: false,
    exists: false,
    font: null,
    metrics: { x_height: 9.9, cap_height: 18.9, ascender: 23.1 },
    license: "",
    kind: "glyph",          // "glyph" | "mark"
    key: String("a".charCodeAt(0)),
    tool: "move",           // "move" | "draw" | "add" | "del"
    draft: null,            // { lt?, rt?, strokes, solo? }
    history: null,
    selectedStroke: 0,
    dirty: false,
    drag: null,             // { mode: "point"|"lt"|"rt"|"draw", si?, pi?, pts?, pointerId }
    previewTimer: 0
};

function el(tag, attrs = {}, text = "") {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    if (text) node.textContent = text;
    return node;
}

function setStatus(key, detail = "", isError = false) {
    const box = $("fe-status");
    if (!box) return;
    const base = t(key) === key ? key : t(key);
    box.textContent = detail ? `${base}: ${detail}` : base;
    box.classList.toggle("is-error", isError);
}

function entryFor(kind, key) {
    if (!F.font) return null;
    if (kind === "mark") return F.font.marks?.[key] ?? null;
    return F.font.glyphs?.[key] ?? null;
}

function cloneEntryDraft(kind, entry) {
    if (!entry) return { lt: -6, rt: 6, strokes: [], solo: false };
    const strokes = (entry.strokes ?? []).map((s) => s.map((p) => [p[0], p[1]]));
    return kind === "mark"
        ? { strokes }
        : { lt: Number(entry.lt ?? -6), rt: Number(entry.rt ?? 6), strokes, solo: Boolean(entry.solo) };
}

function selectTarget(kind, key) {
    const entry = entryFor(kind, key);
    if (!entry) return;
    F.kind = kind;
    F.key = String(key);
    F.draft = cloneEntryDraft(kind, entry);
    F.history = createHistory(F.draft);
    F.selectedStroke = F.draft.strokes.length > 0 ? 0 : -1;
    F.dirty = false;
    renderAll();
    schedulePreview();
}

function commitDraft(nextDraft, pushHistory = true) {
    const err = validateGlyphDraft(nextDraft, F.kind === "mark");
    if (err) {
        setStatus(`beta.fe.err.${err}`, "", true);
        return false;
    }
    F.draft = nextDraft;
    if (pushHistory && F.history) F.history.push(F.draft);
    if (F.draft.strokes.length === 0) F.selectedStroke = -1;
    else if (F.selectedStroke < 0 || F.selectedStroke >= F.draft.strokes.length) F.selectedStroke = F.draft.strokes.length - 1;
    F.dirty = true;
    renderCanvas();
    renderToolbar();
    schedulePreview();
    return true;
}

/* ---------- lưới chọn chữ ---------- */
function markDisplayLabel(name) {
    const map = { acute: "´", grave: "`", hook: "̉", tilde: "~", circ: "^", breve: "˘", dot: "̣" };
    const lbl = t(`beta.fe.mark.${name}`);
    const short = lbl === `beta.fe.mark.${name}` ? name : lbl;
    return `${map[name] ?? ""} ${short}`.trim();
}

function renderGrid() {
    const host = $("fe-grid");
    if (!host || !F.font) return;
    const groups = glyphGridGroups();
    const sections = [
        ["beta.fe.group.lower", "glyph", groups.lower.map((ch) => ({ key: String(ch.charCodeAt(0)), label: ch }))],
        ["beta.fe.group.upper", "glyph", groups.upper.map((ch) => ({ key: String(ch.charCodeAt(0)), label: ch }))],
        ["beta.fe.group.digits", "glyph", groups.digits.map((ch) => ({ key: String(ch.charCodeAt(0)), label: ch }))],
        ["beta.fe.group.punct", "glyph", groups.punct.map((ch) => ({ key: String(ch.charCodeAt(0)), label: ch }))],
        ["beta.fe.group.marks", "mark", groups.marks.map((name) => ({ key: name, label: markDisplayLabel(name) }))]
    ];

    const nodes = [];
    for (const [titleKey, kind, items] of sections) {
        const wrap = document.createElement("div");
        wrap.className = "fe-group";
        const heading = document.createElement("p");
        heading.className = "help-text fe-group-title";
        heading.textContent = t(titleKey);
        wrap.appendChild(heading);

        const row = document.createElement("div");
        row.className = kind === "mark" ? "fe-grid fe-grid-marks" : "fe-grid";
        for (const item of items) {
            const entry = entryFor(kind, item.key);
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "fe-cell";
            btn.dataset.feKind = kind;
            btn.dataset.feKey = item.key;
            if (entry?.origin === "edited") btn.classList.add("is-edited");
            if (F.kind === kind && F.key === item.key) btn.classList.add("is-active");
            btn.textContent = item.label;
            btn.addEventListener("click", () => selectTarget(kind, item.key));
            row.appendChild(btn);
        }
        wrap.appendChild(row);
        nodes.push(wrap);
    }
    host.replaceChildren(...nodes);
}

/* ---------- khung vẽ SVG & đường mốc ---------- */
function canvasViewBox() {
    let minX = -26, maxX = 26, minY = -30, maxY = 14;
    if (F.kind === "glyph" && F.draft) {
        minX = Math.min(minX, F.draft.lt - 6);
        maxX = Math.max(maxX, F.draft.rt + 6);
    }
    if (F.draft?.strokes) {
        for (const s of F.draft.strokes) {
            for (const [x, y] of s) {
                minX = Math.min(minX, x - 5);
                maxX = Math.max(maxX, x + 5);
                minY = Math.min(minY, y - 5);
                maxY = Math.max(maxY, y + 5);
            }
        }
    }
    const w = Math.max(52, maxX - minX);
    const h = Math.max(44, maxY - minY);
    const side = Math.max(w, h);
    const cx = (minX + maxX) / 2;
    const cy = (minY + maxY) / 2;
    return { x: cx - side / 2, y: cy - side / 2, w: side, h: side };
}

function svgCoords(svg, event) {
    const vb = svg.viewBox.baseVal;
    const rect = svg.getBoundingClientRect();
    if (!rect.width || !rect.height) return [0, 0];
    const x = vb.x + ((event.clientX - rect.left) / rect.width) * vb.width;
    const y = vb.y + ((event.clientY - rect.top) / rect.height) * vb.height;
    return [clampCoord(x), clampCoord(y)];
}

function renderCanvas() {
    const svg = $("fe-canvas");
    if (!svg || !F.draft) return;
    const vb = canvasViewBox();
    svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
    const out = [];

    // Đường mốc
    const x0 = vb.x;
    const x1 = vb.x + vb.w;
    if (F.kind === "glyph") {
        out.push(el("line", { x1: 0, y1: vb.y, x2: 0, y2: vb.y + vb.h, stroke: "#d4d4d8", "stroke-width": 0.25 }));
        out.push(el("line", { x1: x0, y1: 0, x2: x1, y2: 0, stroke: "#475569", "stroke-width": 0.4 }));
        out.push(el("text", { x: x0 + 1, y: -0.8, fill: "#334155", "font-size": 2.2 }, t("beta.fe.guide.baseline")));
        const guides = [
            [-F.metrics.x_height, "beta.fe.guide.xHeight", "#64748b", "1.4 1.4"],
            [-F.metrics.cap_height, "beta.fe.guide.capHeight", "#57534e", "2 1.2"],
            [-F.metrics.ascender, "beta.fe.guide.ascender", "#64748b", "1 1.5"]
        ];
        for (const [gy, key, color, dash] of guides) {
            out.push(el("line", { x1: x0, y1: gy, x2: x1, y2: gy, stroke: color, "stroke-width": 0.3, "stroke-dasharray": dash }));
            out.push(el("text", { x: x0 + 1, y: gy - 0.7, fill: "#475569", "font-size": 2.0 }, t(key)));
        }
        // Hai mép ô chữ lt / rt kéo được
        for (const [edge, val] of [["lt", F.draft.lt], ["rt", F.draft.rt]]) {
            out.push(el("line", {
                x1: val, y1: vb.y, x2: val, y2: vb.y + vb.h,
                stroke: "#d97706", "stroke-width": 0.4, "stroke-dasharray": "1.6 1.2",
                "data-fe-handle": edge
            }));
            out.push(el("rect", {
                x: val - 1.8, y: vb.y + 1, width: 3.6, height: 3.2, rx: 0.8,
                fill: "#d97706", "data-fe-handle": edge, style: "cursor: ew-resize"
            }));
            out.push(el("text", {
                x: val, y: vb.y + 3.2, fill: "#ffffff", "font-size": 2.0,
                "text-anchor": "middle", "pointer-events": "none"
            }, edge));
        }
    } else {
        out.push(el("line", { x1: x0, y1: 0, x2: x1, y2: 0, stroke: "#94a3b8", "stroke-width": 0.35, "stroke-dasharray": "1.5 1.5" }));
        out.push(el("line", { x1: 0, y1: vb.y, x2: 0, y2: vb.y + vb.h, stroke: "#94a3b8", "stroke-width": 0.35, "stroke-dasharray": "1.5 1.5" }));
    }

    // Các nét
    F.draft.strokes.forEach((stroke, si) => {
        if (stroke.length < 2) return;
        const selected = si === F.selectedStroke;
        const d = stroke.map((p, idx) => `${idx === 0 ? "M" : "L"}${p[0]} ${p[1]}`).join(" ");
        out.push(el("path", {
            d,
            fill: "none",
            stroke: selected ? "#1d4ed8" : "#18181b",
            "stroke-width": selected ? 0.9 : 0.65,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "data-fe-stroke": si
        }));
        // Số thứ tự nét gần điểm đầu (lệch nhẹ ra ngoài để không đè chấm xanh)
        out.push(el("text", {
            x: stroke[0][0] - 2.0, y: stroke[0][1] - 1.8,
            fill: selected ? "#1d4ed8" : "#52525b", "font-size": 2.4, "font-weight": "700",
            "pointer-events": "none"
        }, String(si + 1)));

        // Điểm trong nét: đầu xanh lá, cuối đỏ, giữa xanh/xám
        stroke.forEach(([px, py], pi) => {
            const isStart = pi === 0;
            const isEnd = pi === stroke.length - 1;
            const fill = isStart ? "#16a34a" : isEnd ? "#dc2626" : (selected ? "#2563eb" : "#71717a");
            out.push(el("circle", {
                cx: px, cy: py, r: isStart || isEnd ? 1.1 : 0.85,
                fill, stroke: "#ffffff", "stroke-width": 0.25,
                "data-fe-si": si, "data-fe-pi": pi, style: "cursor: grab"
            }));
        });
    });

    // Nét đang vẽ dở bằng con trỏ
    if (F.drag?.mode === "draw" && F.drag.pts.length >= 2) {
        const d = F.drag.pts.map((p, i) => `${i === 0 ? "M" : "L"}${p[0]} ${p[1]}`).join(" ");
        out.push(el("path", { d, fill: "none", stroke: "#0284c7", "stroke-width": 0.75, "stroke-dasharray": "1.2 1" }));
    }

    svg.replaceChildren(...out);

    const curTitle = $("fe-current-title");
    if (curTitle) {
        if (F.kind === "mark") {
            curTitle.textContent = markDisplayLabel(F.key);
        } else {
            const ch = String.fromCharCode(Number(F.key));
            curTitle.textContent = `"${ch}" (ASCII ${F.key}) · [${F.draft.lt}, ${F.draft.rt}]`;
        }
    }
}

function renderToolbar() {
    for (const btn of document.querySelectorAll("[data-fe-tool]")) {
        const active = btn.dataset.feTool === F.tool;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", String(active));
    }
    const hasSel = F.draft && F.selectedStroke >= 0 && F.selectedStroke < F.draft.strokes.length;
    if ($("fe-undo-btn")) $("fe-undo-btn").disabled = !F.history?.canUndo();
    if ($("fe-redo-btn")) $("fe-redo-btn").disabled = !F.history?.canRedo();
    if ($("fe-reverse-btn")) $("fe-reverse-btn").disabled = !hasSel;
    if ($("fe-del-stroke-btn")) $("fe-del-stroke-btn").disabled = !hasSel;
    if ($("fe-save-btn")) $("fe-save-btn").disabled = !F.draft;
    if ($("fe-reset-glyph-btn")) $("fe-reset-glyph-btn").disabled = !F.draft;
}

function renderMeta() {
    const lic = $("fe-license-text");
    if (lic) lic.textContent = F.license || "";
    const list = $("fe-log-list");
    if (list && F.font) {
        const rows = (F.font.log ?? []).slice(-30).reverse();
        if (!rows.length) {
            const li = document.createElement("li");
            li.textContent = t("beta.fe.logEmpty");
            list.replaceChildren(li);
        } else {
            list.replaceChildren(...rows.map((r) => {
                const li = document.createElement("li");
                li.textContent = `${r.at ?? ""} · ${r.target ?? ""} (${r.action ?? ""})`;
                return li;
            }));
        }
    }
    const badge = $("fe-file-state");
    if (badge) badge.textContent = F.exists ? t("beta.fe.fileReady") : t("beta.fe.fileMissing");
}

function renderAll() {
    renderGrid();
    renderCanvas();
    renderToolbar();
    renderMeta();
}

/* ---------- sự kiện con trỏ (chuột + bút cảm ứng) ---------- */
function findNearestPoint(pt) {
    let best = null;
    for (let si = 0; si < F.draft.strokes.length; si++) {
        for (let pi = 0; pi < F.draft.strokes[si].length; pi++) {
            const d = Math.hypot(pt[0] - F.draft.strokes[si][pi][0], pt[1] - F.draft.strokes[si][pi][1]);
            if (d <= HIT_RADIUS && (best === null || d < best.d)) best = { si, pi, d };
        }
    }
    return best;
}

function onPointerDown(event) {
    const svg = $("fe-canvas");
    if (!svg || !F.draft || event.button > 0) return;
    const pt = svgCoords(svg, event);

    if (F.tool === "draw") {
        F.drag = { mode: "draw", pts: [pt], pointerId: event.pointerId };
        svg.setPointerCapture(event.pointerId);
        renderCanvas();
        return;
    }

    if (F.tool === "add") {
        const hit = findNearestSegment(F.draft.strokes, pt, 3.5);
        if (hit) {
            F.selectedStroke = hit.si;
            commitDraft({
                ...F.draft,
                strokes: insertPoint(F.draft.strokes, hit.si, hit.segIdx, hit.proj)
            });
        }
        return;
    }

    if (F.tool === "del") {
        const targetPt = event.target?.closest("[data-fe-si]");
        let hit = targetPt ? { si: Number(targetPt.dataset.feSi), pi: Number(targetPt.dataset.fePi) } : findNearestPoint(pt);
        if (hit) {
            const nextStrokes = deletePoint(F.draft.strokes, hit.si, hit.pi);
            F.selectedStroke = Math.min(hit.si, nextStrokes.length - 1);
            commitDraft({ ...F.draft, strokes: nextStrokes });
        }
        return;
    }

    // F.tool === "move"
    const handle = event.target?.closest("[data-fe-handle]")?.dataset?.feHandle;
    if (handle && F.kind === "glyph") {
        F.drag = { mode: handle, pointerId: event.pointerId };
        svg.setPointerCapture(event.pointerId);
        return;
    }

    const ptEl = event.target?.closest("[data-fe-si]");
    const hit = ptEl ? { si: Number(ptEl.dataset.feSi), pi: Number(ptEl.dataset.fePi) } : findNearestPoint(pt);
    if (hit) {
        F.selectedStroke = hit.si;
        F.drag = { mode: "point", si: hit.si, pi: hit.pi, pointerId: event.pointerId };
        svg.setPointerCapture(event.pointerId);
        renderCanvas();
        renderToolbar();
        return;
    }

    const strokeEl = event.target?.closest("[data-fe-stroke]");
    if (strokeEl) {
        F.selectedStroke = Number(strokeEl.dataset.feStroke);
        renderCanvas();
        renderToolbar();
    }
}

function onPointerMove(event) {
    const svg = $("fe-canvas");
    if (!svg || !F.drag || event.pointerId !== F.drag.pointerId) return;
    const pt = svgCoords(svg, event);

    if (F.drag.mode === "draw") {
        const last = F.drag.pts[F.drag.pts.length - 1];
        if (!last || Math.hypot(pt[0] - last[0], pt[1] - last[1]) >= 0.35) {
            F.drag.pts.push(pt);
            renderCanvas();
        }
        return;
    }

    if (F.drag.mode === "lt") {
        const nextLt = Math.min(clampCoord(pt[0]), clampCoord(F.draft.rt - 1));
        F.draft = { ...F.draft, lt: nextLt };
        renderCanvas();
        return;
    }

    if (F.drag.mode === "rt") {
        const nextRt = Math.max(clampCoord(pt[0]), clampCoord(F.draft.lt + 1));
        F.draft = { ...F.draft, rt: nextRt };
        renderCanvas();
        return;
    }

    if (F.drag.mode === "point") {
        F.draft = { ...F.draft, strokes: movePoint(F.draft.strokes, F.drag.si, F.drag.pi, pt) };
        renderCanvas();
    }
}

function onPointerUp(event) {
    if (!F.drag || event.pointerId !== F.drag.pointerId) return;
    const drag = F.drag;
    F.drag = null;
    if (drag.mode === "draw") {
        const simplified = simplifyStroke(drag.pts, 0.6);
        if (simplified.length >= 2) {
            const nextStrokes = [...F.draft.strokes, simplified];
            F.selectedStroke = nextStrokes.length - 1;
            commitDraft({ ...F.draft, strokes: nextStrokes });
        } else {
            renderCanvas();
        }
        return;
    }
    commitDraft(F.draft);
}

/* ---------- câu thử & gọi API ---------- */
function schedulePreview() {
    clearTimeout(F.previewTimer);
    F.previewTimer = setTimeout(updateSamplePreview, 120);
}

async function updateSamplePreview() {
    const svg = $("fe-sample-svg");
    const input = $("fe-sample-input");
    if (!svg || !input || !F.draft) return;
    const text = input.value || "Xin chào Tiếng Việt 123";
    const draftGlyph = F.kind === "glyph"
        ? { code: Number(F.key), lt: F.draft.lt, rt: F.draft.rt, strokes: F.draft.strokes, solo: Boolean(F.draft.solo) }
        : null;
    const draftMark = F.kind === "mark" ? { name: F.key, strokes: F.draft.strokes } : null;
    try {
        const res = await api.betaFontPreview(text, draftGlyph, draftMark);
        const b = res.bounds ?? { x: 0, y: 0, w: 60, h: 16 };
        const pad = 2.0;
        const w = Math.max(10, b.w + pad * 2);
        const h = Math.max(10, b.h + pad * 2);
        svg.setAttribute("viewBox", `${b.x - pad} ${b.y - pad} ${w} ${h}`);
        const paths = (res.strokes ?? []).filter((s) => s.length >= 2).map((s) => {
            const d = s.map((p, i) => `${i === 0 ? "M" : "L"}${p[0]} ${p[1]}`).join(" ");
            return el("path", { d, fill: "none", stroke: "#141414", "stroke-width": 0.4, "stroke-linecap": "round", "stroke-linejoin": "round" });
        });
        svg.replaceChildren(...paths);
    } catch {
        // bỏ qua lỗi tạm khi đang kéo điểm nhanh
    }
}

function applyServerState(res) {
    F.loaded = true;
    F.exists = Boolean(res.exists);
    F.font = res.font;
    if (res.metrics) F.metrics = res.metrics;
    if (typeof res.license === "string") F.license = res.license;
    selectTarget(F.kind, F.key);
}

export async function loadFontEditor() {
    setStatus("beta.fe.loading");
    try {
        const res = await api.betaFontGet();
        applyServerState(res);
        setStatus("beta.fe.ready");
    } catch (err) {
        setStatus("beta.fe.err.load", err instanceof ApiError ? err.message : "", true);
    }
}

async function saveCurrent() {
    if (!F.draft) return;
    const err = validateGlyphDraft(F.draft, F.kind === "mark");
    if (err) return setStatus(`beta.fe.err.${err}`, "", true);
    try {
        const res = F.kind === "glyph"
            ? await api.betaFontSaveGlyph(Number(F.key), F.draft)
            : await api.betaFontSaveMark(F.key, F.draft);
        applyServerState(res);
        setStatus("beta.fe.saved");
    } catch (e) {
        setStatus("beta.fe.err.save", e instanceof ApiError ? e.message : "", true);
    }
}

async function resetCurrent() {
    try {
        const res = F.kind === "glyph"
            ? await api.betaFontResetGlyph(Number(F.key))
            : await api.betaFontResetMark(F.key);
        applyServerState(res);
        setStatus("beta.fe.resetDone");
    } catch (e) {
        setStatus("beta.fe.err.save", e instanceof ApiError ? e.message : "", true);
    }
}

async function initFontFile() {
    try {
        const res = await api.betaFontInit(false);
        applyServerState(res);
        setStatus("beta.fe.inited");
    } catch (e) {
        setStatus("beta.fe.err.save", e instanceof ApiError ? e.message : "", true);
    }
}

async function onImportFile() {
    const input = $("fe-import-file");
    const file = input?.files?.[0];
    if (!file) return;
    try {
        const res = await api.betaFontImport(file);
        applyServerState(res);
        setStatus("beta.fe.imported");
    } catch (e) {
        setStatus("beta.fe.err.import", e instanceof ApiError ? e.message : "", true);
    } finally {
        input.value = "";
    }
}

export function initFontEditor() {
    if (!$("fe-canvas")) return;
    for (const btn of document.querySelectorAll("[data-fe-tool]")) {
        btn.addEventListener("click", () => {
            F.tool = btn.dataset.feTool;
            renderToolbar();
        });
    }
    $("fe-undo-btn")?.addEventListener("click", () => {
        if (!F.history?.canUndo()) return;
        F.draft = F.history.undo();
        F.selectedStroke = Math.min(F.selectedStroke, F.draft.strokes.length - 1);
        renderCanvas();
        renderToolbar();
        schedulePreview();
    });
    $("fe-redo-btn")?.addEventListener("click", () => {
        if (!F.history?.canRedo()) return;
        F.draft = F.history.redo();
        F.selectedStroke = Math.min(F.selectedStroke, F.draft.strokes.length - 1);
        renderCanvas();
        renderToolbar();
        schedulePreview();
    });
    $("fe-reverse-btn")?.addEventListener("click", () => {
        if (!F.draft || F.selectedStroke < 0) return;
        commitDraft({ ...F.draft, strokes: reverseStroke(F.draft.strokes, F.selectedStroke) });
    });
    $("fe-del-stroke-btn")?.addEventListener("click", () => {
        if (!F.draft || F.selectedStroke < 0) return;
        const nextStrokes = deleteStroke(F.draft.strokes, F.selectedStroke);
        F.selectedStroke = Math.min(F.selectedStroke, nextStrokes.length - 1);
        commitDraft({ ...F.draft, strokes: nextStrokes });
    });
    $("fe-save-btn")?.addEventListener("click", saveCurrent);
    $("fe-reset-glyph-btn")?.addEventListener("click", resetCurrent);
    $("fe-init-btn")?.addEventListener("click", initFontFile);
    $("fe-export-btn")?.addEventListener("click", () => {
        window.location.href = api.betaFontExportUrl();
    });
    $("fe-import-file")?.addEventListener("change", onImportFile);
    $("fe-sample-input")?.addEventListener("input", schedulePreview);

    const svg = $("fe-canvas");
    svg.addEventListener("pointerdown", onPointerDown);
    svg.addEventListener("pointermove", onPointerMove);
    svg.addEventListener("pointerup", onPointerUp);
    svg.addEventListener("pointercancel", onPointerUp);

    window.addEventListener("extruxy:language-changed", () => {
        if (F.loaded) renderAll();
    });
}
