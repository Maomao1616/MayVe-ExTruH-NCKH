import test from "node:test";
import assert from "node:assert/strict";
import { analyzeRgba } from "../js/lib/suggest.js";

function makeCanvas(w, h, fillFn) {
    const data = new Uint8ClampedArray(w * h * 4);
    for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
            const [r, g, b] = fillFn(x, y, w, h);
            const i = (y * w + x) * 4;
            data[i] = r; data[i + 1] = g; data[i + 2] = b; data[i + 3] = 255;
        }
    }
    return data;
}

test("ảnh scan nền trắng nét đen ra schematic", () => {
    const data = makeCanvas(80, 80, (x, y) => (x % 12 === 0 || y % 12 === 0 ? [20, 20, 20] : [250, 250, 250]));
    const res = analyzeRgba(data, 80, 80);
    assert.equal(res.kind, "schematic");
    assert.equal(res.values["style-kind"], "outline");
});

test("ảnh 2D mảng phẳng nhiều màu (đỏ + vàng + xanh lá) ra flat2d và gợi ý RYBK", () => {
    const data = makeCanvas(90, 90, (x) => (x < 30 ? [220, 40, 40] : x < 60 ? [240, 210, 20] : [30, 150, 70]));
    const res = analyzeRgba(data, 90, 90);
    assert.equal(res.kind, "flat2d");
    assert.equal(res.values["style-kind"], "flow");
    assert.equal(res.altColor?.penSetKey, "rybk");
    assert.equal(res.altColor?.values["palette-ink-set"], "rybk");
});

test("ảnh chân dung nền tối đỏ vàng ra portrait, ưu tiên đơn sắc và gợi ý màu 3 bút vàng-đỏ-đen", () => {
    const data = makeCanvas(100, 100, (x, y) => {
        if (x >= 30 && x <= 70 && y >= 20 && y <= 65) return [195 + (x % 25), 145 + (y % 25), 120 + ((x + y) % 20)];
        if (x < 25 && y < 30) return [225 + (x % 20), 185 + (y % 20), 20 + ((x + y) % 15)];
        return x < 50 ? [95 + (x % 40), 12 + (y % 12), 18] : [20 + (x % 15), 22 + (y % 15), 25 + ((x + y) % 10)];
    });
    const res = analyzeRgba(data, 100, 100);
    assert.equal(res.kind, "portrait");
    assert.equal(res.darkBg, true);
    assert.equal(res.values["palette-mode"], "mono");
    assert.equal(res.values["style-kind"], "wave_am");
    assert.equal(res.altColor?.values["style-kind"], "crosshatch");
    assert.equal(res.altColor?.values["palette-ink-set"], "custom");
    assert.equal(res.altColor?.values["palette-ink-c1"], "yellow");
    assert.equal(res.altColor?.values["palette-ink-c2"], "red");
    assert.equal(res.altColor?.values["palette-ink-c3"], "black");
    assert.ok(res.altColor.values["palette-ink-boost"] <= 0.4);
});

test("ảnh phong cảnh chuyển sắc tự nhiên không có da ra landscape", () => {
    const data = makeCanvas(90, 90, (x, y) => {
        if (y < 45) return [60 + Math.round((x * 110) / 90), 105 + Math.round((y * 90) / 45), 185];
        return [45 + ((x * 7 + y * 5) % 45), 95 + ((x * 3 + y * 9) % 45), 50 + ((x + y) % 35)];
    });
    const res = analyzeRgba(data, 90, 90);
    assert.equal(res.kind, "landscape");
    assert.equal(res.values["style-kind"], "wave_am");
});
