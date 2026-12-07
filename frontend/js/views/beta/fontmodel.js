// views/beta/fontmodel.js — hàm thuần cho trình soạn font Hershey (test: frontend/tests/fonteditor.test.mjs).
// Không đụng DOM, không gọi mạng.

// Giới hạn đồng bộ với backend font editor để tránh glyph quá nặng hoặc vượt khung chuẩn.
export const FONT_LIMITS = Object.freeze({
    maxStrokes: 12,
    maxPoints: 300,
    coordLimit: 60
});

// Danh sách tên dấu ghép tiếng Việt / Latinh theo đúng thứ tự dữ liệu font.
export const MARK_NAMES = Object.freeze(["acute", "grave", "hook", "tilde", "circ", "breve", "dot"]);

// Làm tròn 2 chữ số thập phân (tránh -0) để tọa độ SVG/JSON gọn.
export function round2(v) {
    const r = Math.round((Number(v) || 0) * 100) / 100;
    return r === 0 ? 0 : r;
}

export function clampCoord(v) {
    return Math.max(-FONT_LIMITS.coordLimit, Math.min(FONT_LIMITS.coordLimit, round2(v)));
}

export function clampPoint(pt = []) {
    return [clampCoord(pt[0]), clampCoord(pt[1])];
}

function cloneStrokes(strokes) {
    if (!Array.isArray(strokes)) return [];
    return strokes.map((s) => (Array.isArray(s) ? s.map((p) => [p[0], p[1]]) : []));
}

function pointSegmentDist(p, a, b) {
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const lenSq = dx * dx + dy * dy;
    if (lenSq === 0) return Math.hypot(p[0] - a[0], p[1] - a[1]);
    const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / lenSq));
    return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy));
}

function rdp(pts, tol) {
    if (pts.length <= 2) return pts;
    const first = pts[0];
    const last = pts[pts.length - 1];
    let maxDist = -1;
    let maxIdx = 0;
    for (let i = 1; i < pts.length - 1; i++) {
        const d = pointSegmentDist(pts[i], first, last);
        if (d > maxDist) {
            maxDist = d;
            maxIdx = i;
        }
    }
    if (maxDist > tol) {
        const left = rdp(pts.slice(0, maxIdx + 1), tol);
        const right = rdp(pts.slice(maxIdx), tol);
        return left.slice(0, -1).concat(right);
    }
    return [first, last];
}

// Rút gọn nét vẽ bằng Ramer–Douglas–Peucker: khử điểm trùng liên tiếp (nếu không làm mất dưới 2 điểm), giữ đầu/cuối.
export function simplifyStroke(pts, tol = 0.6) {
    if (!Array.isArray(pts) || pts.length === 0) return [];
    const clamped = pts.map((p) => clampPoint(p));
    if (clamped.length === 1) return clamped;

    const dedup = [clamped[0]];
    for (let i = 1; i < clamped.length; i++) {
        const prev = dedup[dedup.length - 1];
        if (clamped[i][0] !== prev[0] || clamped[i][1] !== prev[1]) {
            dedup.push(clamped[i]);
        }
    }

    if (dedup.length < 2) {
        return [clamped[0], clamped[clamped.length - 1]];
    }
    return rdp(dedup, Math.max(0, Number(tol) || 0)).map((p) => [p[0], p[1]]);
}

export function movePoint(strokes, si, pi, pt) {
    const out = cloneStrokes(strokes);
    if (si < 0 || si >= out.length) return out;
    if (pi < 0 || pi >= out[si].length) return out;
    out[si][pi] = clampPoint(pt);
    return out;
}

export function findNearestSegment(strokes, pt, maxDist = 2.5) {
    if (!Array.isArray(strokes) || !Array.isArray(pt) || pt.length < 2) return null;
    const px = Number(pt[0]);
    const py = Number(pt[1]);
    if (!Number.isFinite(px) || !Number.isFinite(py)) return null;

    let best = null;
    for (let si = 0; si < strokes.length; si++) {
        const stroke = strokes[si];
        if (!Array.isArray(stroke) || stroke.length < 2) continue;
        for (let segIdx = 0; segIdx < stroke.length - 1; segIdx++) {
            const a = stroke[segIdx];
            const b = stroke[segIdx + 1];
            const dx = b[0] - a[0];
            const dy = b[1] - a[1];
            const lenSq = dx * dx + dy * dy;
            const t = lenSq === 0
                ? 0
                : Math.max(0, Math.min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / lenSq));
            const rawX = a[0] + t * dx;
            const rawY = a[1] + t * dy;
            const dist = Math.hypot(px - rawX, py - rawY);
            if (dist <= maxDist && (best === null || dist < best.dist)) {
                best = { si, segIdx, proj: clampPoint([rawX, rawY]), dist };
            }
        }
    }
    return best;
}

export function insertPoint(strokes, si, segIdx, pt) {
    const out = cloneStrokes(strokes);
    if (si < 0 || si >= out.length) return out;
    if (segIdx < 0 || segIdx >= out[si].length) return out;
    out[si].splice(segIdx + 1, 0, clampPoint(pt));
    return out;
}

export function deletePoint(strokes, si, pi) {
    const out = cloneStrokes(strokes);
    if (si < 0 || si >= out.length) return out;
    if (pi < 0 || pi >= out[si].length) return out;
    out[si].splice(pi, 1);
    if (out[si].length < 2) {
        out.splice(si, 1);
    }
    return out;
}

export function reverseStroke(strokes, si) {
    const out = cloneStrokes(strokes);
    if (si < 0 || si >= out.length) return out;
    out[si].reverse();
    return out;
}

export function deleteStroke(strokes, si) {
    const out = cloneStrokes(strokes);
    if (si < 0 || si >= out.length) return out;
    out.splice(si, 1);
    return out;
}

// Quản lý undo/redo với bản sao sâu; giới hạn độ dài lịch sử ở maxSteps + 1.
export function createHistory(initial, maxSteps = 50) {
    const rawSteps = Number(maxSteps);
    const limit = Number.isFinite(rawSteps) ? Math.max(0, Math.floor(rawSteps)) : 50;
    let stack = [structuredClone(initial)];
    let idx = 0;

    return {
        push(state) {
            stack = stack.slice(0, idx + 1);
            stack.push(structuredClone(state));
            if (stack.length > limit + 1) {
                stack = stack.slice(stack.length - (limit + 1));
            }
            idx = stack.length - 1;
            return structuredClone(stack[idx]);
        },
        canUndo() {
            return idx > 0;
        },
        canRedo() {
            return idx < stack.length - 1;
        },
        undo() {
            if (idx > 0) idx--;
            return structuredClone(stack[idx]);
        },
        redo() {
            if (idx < stack.length - 1) idx++;
            return structuredClone(stack[idx]);
        },
        current() {
            return structuredClone(stack[idx]);
        },
        reset(state) {
            stack = [structuredClone(state)];
            idx = 0;
            return structuredClone(stack[idx]);
        }
    };
}

export function validateGlyphDraft(draft, isMark = false) {
    if (!draft || !Array.isArray(draft.strokes)) return "bad_stroke";
    const limit = FONT_LIMITS.coordLimit;

    if (!isMark) {
        const { lt, rt } = draft;
        if (!Number.isFinite(lt) || !Number.isFinite(rt)
            || lt < -limit || lt > limit || rt < -limit || rt > limit || rt <= lt) {
            return "bad_bounds";
        }
    }

    if (draft.strokes.length > FONT_LIMITS.maxStrokes) return "too_many_strokes";

    let totalPoints = 0;
    for (const stroke of draft.strokes) {
        if (!Array.isArray(stroke) || stroke.length < 2) return "bad_stroke";
        totalPoints += stroke.length;
        if (totalPoints > FONT_LIMITS.maxPoints) return "too_many_points";
        for (const pt of stroke) {
            if (!Array.isArray(pt) || pt.length < 2) return "bad_stroke";
            const [x, y] = pt;
            if (!Number.isFinite(x) || !Number.isFinite(y)) return "bad_stroke";
            if (x < -limit || x > limit || y < -limit || y > limit) return "coord_out_of_range";
        }
    }

    return null;
}

export function glyphGridGroups() {
    const lower = [];
    const upper = [];
    const digits = [];
    const punct = [];

    for (let code = 33; code <= 126; code++) {
        const ch = String.fromCharCode(code);
        if (code >= 97 && code <= 122) lower.push(ch);
        else if (code >= 65 && code <= 90) upper.push(ch);
        else if (code >= 48 && code <= 57) digits.push(ch);
        else punct.push(ch);
    }

    return {
        lower,
        upper,
        digits,
        punct,
        marks: [...MARK_NAMES]
    };
}
