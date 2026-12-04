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

test("ảnh nét đen nền trắng sạch ra linefill (Nét + mảng)", () => {
    const data = makeCanvas(80, 80, (x, y) => (x % 12 === 0 || y % 12 === 0 ? [20, 20, 20] : [250, 250, 250]));
    const res = analyzeRgba(data, 80, 80);
    assert.equal(res.kind, "linefill");
    assert.equal(res.preset, "linefill");
    assert.equal(res.values["style-kind"], "linefill");
    assert.equal(res.values["style-linefill-color"], "mono");
});

test("ảnh scan nền xám bẩn nhiều xám trung gian ra schematic (outline)", () => {
    const data = makeCanvas(80, 80, (x, y) => (x % 12 === 0 ? [30, 30, 30] : (x + y) % 5 === 0 ? [185, 185, 185] : [245, 245, 245]));
    const res = analyzeRgba(data, 80, 80);
    assert.equal(res.kind, "schematic");
    assert.equal(res.values["style-kind"], "outline");
});

test("ảnh blueprint nền xanh vân tổ ong nét trắng ra blueprint (tự đảo màu + cắt nền)", () => {
    const data = makeCanvas(100, 100, (x, y) => {
        if (x === 25 || y === 40 || (x >= 10 && x <= 30 && y >= 10 && y <= 18)) return [245, 245, 245];
        return (x + y) % 8 === 0 ? [35, 75, 130] : [20, 62, 118];
    });
    const res = analyzeRgba(data, 100, 100);
    assert.equal(res.kind, "blueprint");
    assert.equal(res.preset, "linefill");
    assert.equal(res.values["style-kind"], "linefill");
    assert.equal(res.values["style-invert"], true);
    assert.equal(res.values["image-clahe"], false);
    assert.equal(res.values["image-auto-levels"], false);
    const bp = Number(res.values["image-black-point"]);
    assert.ok(bp >= 75 && bp <= 115, `black_point=${bp}`);
});

test("sơ đồ nhiều màu trên nền trắng sạch ra linefillColor (ảnh màu -> 1 bút)", () => {
    const data = makeCanvas(100, 100, (x, y) => {
        if (x % 15 === 0) return [220, 40, 40];
        if (y % 15 === 0) return [30, 130, 220];
        return [252, 252, 252];
    });
    const res = analyzeRgba(data, 100, 100);
    assert.equal(res.kind, "linefillColor");
    assert.equal(res.preset, "linefill");
    assert.equal(res.values["style-kind"], "linefill");
    assert.equal(res.values["style-linefill-color"], "color_mono");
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
