// Kiểm views/beta/fontmodel.js: node --test frontend/tests/fonteditor.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import {
    clampCoord,
    clampPoint,
    createHistory,
    deletePoint,
    deleteStroke,
    findNearestSegment,
    FONT_LIMITS,
    glyphGridGroups,
    insertPoint,
    MARK_NAMES,
    movePoint,
    reverseStroke,
    round2,
    simplifyStroke,
    validateGlyphDraft
} from "../js/views/beta/fontmodel.js";

test("hằng số giới hạn và làm tròn/kẹp tọa độ", () => {
    assert.deepEqual(FONT_LIMITS, { maxStrokes: 12, maxPoints: 300, coordLimit: 60 });
    assert.equal(MARK_NAMES.length, 7);
    assert.equal(round2(1.236), 1.24);
    assert.equal(Object.is(round2(-0.001), 0), true);
    assert.equal(clampCoord(95.123), 60);
    assert.equal(clampCoord(-80), -60);
    assert.equal(clampCoord("abc"), 0);
    assert.deepEqual(clampPoint([61.5, -62.4]), [60, -60]);
    assert.deepEqual(clampPoint([1.234, -4.567]), [1.23, -4.57]);
});

test("simplifyStroke: bỏ điểm thẳng hàng, giữ góc nhọn, khử trùng và kẹp tọa độ", () => {
    const collinear = [[0, 0], [2, 2], [5, 5], [10, 10]];
    assert.deepEqual(simplifyStroke(collinear, 0.6), [[0, 0], [10, 10]]);

    const corner = [[0, 0], [5, 0], [5, 5], [10, 5]];
    assert.deepEqual(simplifyStroke(corner, 0.6), [[0, 0], [5, 0], [5, 5], [10, 5]]);

    const withDupes = [[0, 0], [0, 0], [5, 0.1], [5, 0.1], [10, 0]];
    assert.deepEqual(simplifyStroke(withDupes, 0.6), [[0, 0], [10, 0]]);

    // Nếu khử trùng liên tiếp làm còn < 2 điểm thì vẫn giữ đầu/cuối (2 điểm).
    const allSame = [[5, 5], [5, 5], [5, 5]];
    assert.deepEqual(simplifyStroke(allSame, 0.6), [[5, 5], [5, 5]]);

    // Kẹp tọa độ vượt ngưỡng ±60 và kiểm tra ranh giới 0-1 điểm.
    assert.deepEqual(simplifyStroke([[-80, 0], [0, 0], [75, 0]], 0.6), [[-60, 0], [60, 0]]);
    assert.deepEqual(simplifyStroke([]), []);
    assert.deepEqual(simplifyStroke([[70, -70]]), [[60, -60]]);
});

test("thao tác điểm và nét bất biến: movePoint, findNearestSegment, insertPoint, deletePoint, reverseStroke, deleteStroke", () => {
    const orig = [
        [[0, 0], [10, 0]],
        [[0, 10], [10, 10], [20, 10]]
    ];
    const snapshot = structuredClone(orig);

    const moved = movePoint(orig, 0, 1, [99, 2.345]);
    assert.deepEqual(moved[0][1], [60, 2.35]);
    assert.deepEqual(orig, snapshot);

    // Chỉ số ngoài phạm vi trả về bản sao giữ nguyên.
    assert.deepEqual(movePoint(orig, 5, 0, [1, 1]), snapshot);
    assert.deepEqual(movePoint(orig, 0, 9, [1, 1]), snapshot);

    const hit = findNearestSegment(orig, [5, 1.2], 2.5);
    assert.ok(hit);
    assert.equal(hit.si, 0);
    assert.equal(hit.segIdx, 0);
    assert.deepEqual(hit.proj, [5, 0]);
    assert.ok(Math.abs(hit.dist - 1.2) < 1e-6);

    assert.equal(findNearestSegment(orig, [5, 4], 2.5), null);

    const inserted = insertPoint(orig, 0, 0, [5.126, 0]);
    assert.deepEqual(inserted[0], [[0, 0], [5.13, 0], [10, 0]]);
    assert.deepEqual(orig, snapshot);

    // deletePoint trên nét còn >= 2 điểm chỉ xóa 1 điểm.
    const delMid = deletePoint(orig, 1, 1);
    assert.deepEqual(delMid[1], [[0, 10], [20, 10]]);

    // deletePoint khiến nét còn < 2 điểm sẽ xóa luôn cả nét.
    const delDrop = deletePoint(orig, 0, 0);
    assert.equal(delDrop.length, 1);
    assert.deepEqual(delDrop[0], [[0, 10], [10, 10], [20, 10]]);

    const rev = reverseStroke(orig, 1);
    assert.deepEqual(rev[1], [[20, 10], [10, 10], [0, 10]]);

    const delStr = deleteStroke(orig, 0);
    assert.equal(delStr.length, 1);
    assert.deepEqual(delStr[0], [[0, 10], [10, 10], [20, 10]]);
    assert.deepEqual(orig, snapshot);
});

test("createHistory: push, undo, redo, phân nhánh bỏ redo và giới hạn maxSteps", () => {
    const init = { lt: -5, rt: 5, strokes: [[[0, 0], [1, 1]]] };
    const h = createHistory(init, 3);

    assert.equal(h.canUndo(), false);
    assert.equal(h.canRedo(), false);
    assert.deepEqual(h.current(), init);

    // Đột biến object đầu vào hoặc kết quả trả ra không làm hỏng lịch sử.
    init.lt = -99;
    assert.equal(h.current().lt, -5);

    h.push({ lt: -5, rt: 6, strokes: [[[0, 0], [2, 2]]] });
    h.push({ lt: -5, rt: 7, strokes: [[[0, 0], [3, 3]]] });
    assert.equal(h.canUndo(), true);
    assert.equal(h.canRedo(), false);

    assert.equal(h.undo().rt, 6);
    assert.equal(h.canRedo(), true);
    assert.equal(h.redo().rt, 7);
    assert.equal(h.canRedo(), false);

    // Quay lại 1 bước rồi push nhánh mới -> xóa redo stack.
    h.undo();
    h.push({ lt: -5, rt: 8, strokes: [] });
    assert.equal(h.canRedo(), false);
    assert.equal(h.current().rt, 8);

    // Đẩy vượt quá maxSteps = 3 -> chỉ giữ tối đa maxSteps + 1 = 4 snapshot (tức undo tối đa 3 lần).
    h.push({ lt: -5, rt: 9, strokes: [] });
    h.push({ lt: -5, rt: 10, strokes: [] });
    let undoCount = 0;
    while (h.canUndo()) {
        h.undo();
        undoCount++;
    }
    assert.equal(undoCount, 3);
    assert.equal(h.current().rt, 6);

    h.reset({ lt: 0, rt: 4, strokes: [] });
    assert.equal(h.canUndo(), false);
    assert.equal(h.canRedo(), false);
    assert.equal(h.current().rt, 4);
});

test("validateGlyphDraft: hợp lệ và từng mã lỗi", () => {
    assert.equal(validateGlyphDraft({ lt: -6, rt: 6, strokes: [[[0, 0], [4, 4]]] }), null);
    assert.equal(validateGlyphDraft({ lt: -4, rt: 4, strokes: [] }), null);

    // Biên trái/phải không hợp lệ
    assert.equal(validateGlyphDraft({ lt: 5, rt: 5, strokes: [] }), "bad_bounds");
    assert.equal(validateGlyphDraft({ lt: 6, rt: 2, strokes: [] }), "bad_bounds");
    assert.equal(validateGlyphDraft({ lt: -61, rt: 5, strokes: [] }), "bad_bounds");
    assert.equal(validateGlyphDraft({ lt: Number.NaN, rt: 5, strokes: [] }), "bad_bounds");

    // Dấu (isMark = true) không kiểm tra lt/rt
    assert.equal(validateGlyphDraft({ strokes: [[[0, -10], [2, -12]]] }, true), null);

    // Quá số nét (> 12)
    const tooManyStrokes = Array.from({ length: 13 }, (_, i) => [[0, i], [1, i]]);
    assert.equal(validateGlyphDraft({ lt: -5, rt: 5, strokes: tooManyStrokes }), "too_many_strokes");

    // Quá tổng số điểm (> 300)
    const bigStroke = Array.from({ length: 301 }, (_, i) => [i % 60, 0]);
    assert.equal(validateGlyphDraft({ lt: -5, rt: 5, strokes: [bigStroke] }), "too_many_points");

    // Nét dưới 2 điểm
    assert.equal(validateGlyphDraft({ lt: -5, rt: 5, strokes: [[[0, 0]]] }), "bad_stroke");

    // Tọa độ ngoài [-60, 60]
    assert.equal(validateGlyphDraft({ lt: -5, rt: 5, strokes: [[[0, 0], [60.1, 0]]] }), "coord_out_of_range");
    assert.equal(validateGlyphDraft({ lt: -5, rt: 5, strokes: [[[0, -61], [5, 0]]] }), "coord_out_of_range");
});

test("glyphGridGroups: đủ 94 ký tự ASCII 33..126 và 7 dấu", () => {
    const groups = glyphGridGroups();
    assert.equal(groups.lower.length, 26);
    assert.equal(groups.upper.length, 26);
    assert.equal(groups.digits.length, 10);
    assert.equal(groups.punct.length, 32);
    assert.equal(groups.lower.length + groups.upper.length + groups.digits.length + groups.punct.length, 94);
    assert.deepEqual(groups.marks, MARK_NAMES);

    const allChars = [...groups.lower, ...groups.upper, ...groups.digits, ...groups.punct];
    assert.equal(new Set(allChars).size, 94);
    for (const ch of allChars) {
        const code = ch.charCodeAt(0);
        assert.ok(code >= 33 && code <= 126);
    }
    // punct giữ nguyên thứ tự mã ASCII
    for (let i = 1; i < groups.punct.length; i++) {
        assert.ok(groups.punct[i].charCodeAt(0) > groups.punct[i - 1].charCodeAt(0));
    }
});
