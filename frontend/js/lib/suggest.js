// lib/suggest.js — phân tích ảnh thuần JS (không cần mạng / mô hình AI) để gợi ý thông số vẽ.
// Chỉ phụ thuộc chuẩn JS; hàm sampleImageRgba chỉ gọi từ trình duyệt.

const BASE_SUGGEST = {
    "image-auto-levels": true, "image-clahe": false, "image-denoise": false,
    "image-black-point": "0", "image-white-point": "255", "image-gamma": "1", "image-contrast": "1", "image-sharpen": "0",
    "style-levels": "5", "style-angle": "45", "style-spacing": "", "style-amplitude": "",
    "style-outline": false, "style-outline-detail": "medium", "style-xdog": false,
    "style-linefill-fill": "concentric", "style-linefill-color": "mono", "style-invert": false,
    "style-soft": true, "style-am-fill": false, "style-unlimited": false,
    "palette-mode": "mono", "palette-ink-set": "kdn", "palette-ink-boost": 0.5
};

function hsvOf(r, g, b) {
    const rn = r / 255, gn = g / 255, bn = b / 255;
    const max = Math.max(rn, gn, bn), min = Math.min(rn, gn, bn);
    const d = max - min;
    let h = 0;
    if (d > 1e-6) {
        if (max === rn) h = ((gn - bn) / d) % 6;
        else if (max === gn) h = (bn - rn) / d + 2;
        else h = (rn - gn) / d + 4;
        h *= 60;
        if (h < 0) h += 360;
    }
    return { h, s: max > 0 ? d / max : 0, v: max };
}

function isSkin(r, g, b, s) {
    if (r > 225 && g > 225 && b > 225) return false;
    if (!(r > 95 && g > 40 && b > 20 && r > g && r > b && Math.abs(r - g) > 15 && s < 0.65)) return false;
    const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
    const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
    return cb >= 80 && cb <= 125 && cr >= 135 && cr <= 170;
}

function pickColorSet(buckets, vividCount) {
    if (vividCount <= 0) return null;
    const f = (k) => buckets[k] / vividCount;
    const hasRed = f("red") + f("warm") * 0.4 >= 0.18;
    const hasWarm = f("warm") >= 0.15;
    const hasGreen = f("green") >= 0.12;
    const hasCyan = f("cyan") >= 0.15;
    const hasBlue = f("blue") >= 0.15;
    const hasMagenta = f("magenta") >= 0.15;

    if ((hasMagenta && hasCyan) || (hasMagenta && hasWarm && !hasGreen)) {
        return { penSetKey: "cmyk", patch: { "palette-mode": "inks", "palette-ink-set": "cmyk" } };
    }
    if (hasGreen || (hasWarm && hasRed && (hasBlue || hasCyan))) {
        return { penSetKey: "rybk", patch: { "palette-mode": "inks", "palette-ink-set": "rybk" } };
    }
    if (hasWarm && (hasRed || !hasBlue && !hasCyan && !hasGreen)) {
        return {
            penSetKey: "customYrk",
            patch: {
                "palette-mode": "inks", "palette-ink-set": "custom",
                "palette-ink-c1": "yellow", "palette-ink-c2": "red", "palette-ink-c3": "black", "palette-ink-c4": ""
            }
        };
    }
    if (hasRed && (hasBlue || hasCyan)) {
        return { penSetKey: "kdn", patch: { "palette-mode": "inks", "palette-ink-set": "kdn" } };
    }
    return { penSetKey: "rybk", patch: { "palette-mode": "inks", "palette-ink-set": "rybk" } };
}

function percentileFromHist(hist, total, q) {
    const target = Math.floor((total - 1) * q);
    let acc = 0;
    for (let i = 0; i < 256; i++) {
        acc += hist[i];
        if (acc > target) return i;
    }
    return 255;
}

// Phân tích mảng RGBA (Uint8Array / Uint8ClampedArray) -> gợi ý preset, thông số và bản màu thay thế.
export function analyzeRgba(rgba, width, height) {
    const total = width * height;
    const hist = new Uint32Array(256);
    const bins = new Uint32Array(4096);
    const buckets = { red: 0, warm: 0, green: 0, cyan: 0, blue: 0, magenta: 0 };
    let whiteCount = 0, darkCount = 0, midCount = 0, brightCount = 0;
    let vividCount = 0, skinCount = 0, centerSkinCount = 0, centerTotal = 0;
    let flatPairs = 0, pairTotal = 0;

    const cx0 = Math.floor(width * 0.2), cx1 = Math.ceil(width * 0.8);
    const cy0 = Math.floor(height * 0.1), cy1 = Math.ceil(height * 0.8);

    for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
            const idx = (y * width + x) * 4;
            const a = rgba[idx + 3];
            const mix = (c) => (a === 255 ? c : Math.round((c * a + 255 * (255 - a)) / 255));
            const r = mix(rgba[idx]), g = mix(rgba[idx + 1]), b = mix(rgba[idx + 2]);
            const lum = Math.min(255, Math.max(0, Math.round(0.299 * r + 0.587 * g + 0.114 * b)));
            hist[lum]++;
            if (lum >= 230) whiteCount++;
            else if (lum <= 60) darkCount++;
            if (lum > 60 && lum < 220) midCount++;
            if (lum >= 160) brightCount++;

            bins[((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4)]++;

            const { h, s, v } = hsvOf(r, g, b);
            if (s > 0.35 && v > 0.20) {
                vividCount++;
                if (h < 20 || h >= 340) buckets.red++;
                else if (h < 70) buckets.warm++;
                else if (h < 165) buckets.green++;
                else if (h < 205) buckets.cyan++;
                else if (h < 260) buckets.blue++;
                else buckets.magenta++;
            }

            const skin = isSkin(r, g, b, s);
            if (skin) skinCount++;
            if (x >= cx0 && x <= cx1 && y >= cy0 && y <= cy1) {
                centerTotal++;
                if (skin) centerSkinCount++;
            }

            if (x + 1 < width) {
                const j = idx + 4;
                const d = Math.abs(rgba[idx] - rgba[j]) + Math.abs(rgba[idx + 1] - rgba[j + 1]) + Math.abs(rgba[idx + 2] - rgba[j + 2]);
                if (d <= 3) flatPairs++;
                pairTotal++;
            }
            if (y + 1 < height) {
                const j = idx + width * 4;
                const d = Math.abs(rgba[idx] - rgba[j]) + Math.abs(rgba[idx + 1] - rgba[j + 1]) + Math.abs(rgba[idx + 2] - rgba[j + 2]);
                if (d <= 3) flatPairs++;
                pairTotal++;
            }
        }
    }

    const whiteRatio = whiteCount / total;
    const darkRatio = darkCount / total;
    const midRatio = midCount / total;
    const brightRatio = brightCount / total;
    const vividRatio = vividCount / total;
    const skinRatio = skinCount / total;
    const centerSkinRatio = centerTotal > 0 ? centerSkinCount / centerTotal : 0;
    const flatRatio = pairTotal > 0 ? flatPairs / pairTotal : 0;
    const p10 = percentileFromHist(hist, total, 0.10);
    const p75 = percentileFromHist(hist, total, 0.75);
    const p90 = percentileFromHist(hist, total, 0.90);
    const p99 = percentileFromHist(hist, total, 0.99);
    const spread = p90 - p10;
    let quantColors = 0;
    const minBin = Math.max(1, total * 0.005);
    for (let i = 0; i < 4096; i++) if (bins[i] >= minBin) quantColors++;

    const stats = { whiteRatio, darkRatio, midRatio, brightRatio, vividRatio, skinRatio, centerSkinRatio, flatRatio, quantColors, spread, p10, p75, p99 };
    const colorSet = pickColorSet(buckets, vividCount);
    const isBlueprint = p75 <= 105 && (p75 - p10) <= 50 && (p99 - p75) >= 85 && p99 >= 140 && brightRatio >= 0.004 && brightRatio <= 0.38 && skinRatio < 0.06;
    let kind = "landscape";
    if (isBlueprint) kind = "blueprint";
    else if (whiteRatio >= 0.58 && vividRatio < 0.08 && midRatio < 0.14) kind = "linefill";
    else if (whiteRatio >= 0.68 && vividRatio >= 0.08 && vividRatio < 0.30 && skinRatio < 0.05) kind = "linefillColor";
    else if (whiteRatio >= 0.58 && vividRatio < 0.08 && midRatio < 0.28) kind = "schematic";
    else if (flatRatio >= 0.72 && quantColors <= 14 && (vividRatio >= 0.15 || whiteRatio >= 0.35)) kind = "flat2d";
    else if (centerSkinRatio >= 0.10 || skinRatio >= 0.12) kind = "portrait";

    const lineartKind = kind === "blueprint" || kind === "linefill" || kind === "linefillColor";
    const darkBg = !lineartKind && darkRatio >= (kind === "portrait" ? 0.38 : 0.42);
    const lowContrast = !lineartKind && spread < 100;

    let values;
    let altColor = null;

    if (kind === "blueprint") {
        const bp = Math.min(180, Math.max(20, p75 + 22));
        values = {
            ...BASE_SUGGEST,
            "image-auto-levels": false, "image-clahe": false, "image-denoise": false,
            "image-black-point": String(bp), "image-white-point": "240",
            "image-gamma": "1", "image-contrast": "1.2", "image-sharpen": "0",
            "style-kind": "linefill", "style-linefill-fill": "concentric", "style-linefill-color": "mono",
            "style-invert": true
        };
    } else if (kind === "linefill") {
        values = {
            ...BASE_SUGGEST,
            "image-auto-levels": true, "image-clahe": false, "image-denoise": false,
            "style-kind": "linefill", "style-linefill-fill": "concentric", "style-linefill-color": "mono"
        };
    } else if (kind === "linefillColor") {
        values = {
            ...BASE_SUGGEST,
            "image-auto-levels": false, "image-clahe": false, "image-denoise": false,
            "style-kind": "linefill", "style-linefill-fill": "concentric", "style-linefill-color": "color_mono"
        };
    } else if (kind === "schematic") {
        values = {
            ...BASE_SUGGEST,
            "image-black-point": "60", "image-white-point": "200",
            "style-kind": "outline", "style-outline-detail": "high", "style-xdog": true
        };
    } else if (kind === "flat2d") {
        values = {
            ...BASE_SUGGEST, "image-denoise": true,
            "image-black-point": "40", "image-white-point": "250", "image-contrast": "1.5",
            "image-clahe": true, "image-sharpen": "1.5",
            "style-kind": "flow", "style-levels": "5", "style-outline": true
        };
        if (vividRatio >= 0.18 && colorSet) {
            altColor = {
                penSetKey: colorSet.penSetKey,
                values: { ...values, ...colorSet.patch, "palette-ink-boost": 0.5 }
            };
        }
    } else if (kind === "portrait") {
        values = {
            ...BASE_SUGGEST,
            "image-black-point": "20",
            "image-gamma": darkBg ? "1.1" : "1",
            "image-contrast": spread >= 140 ? "1.4" : "1.5",
            "image-clahe": true, "image-sharpen": "1.5",
            "style-kind": "wave_am", "style-angle": "135", "style-am-fill": true
        };
        if (vividRatio >= 0.20 && colorSet) {
            altColor = {
                penSetKey: colorSet.penSetKey,
                values: {
                    ...values,
                    ...colorSet.patch,
                    "style-kind": "crosshatch",
                    "style-angle": "45",
                    "style-am-fill": false,
                    "image-clahe": !darkBg,
                    "palette-ink-boost": 0.35
                }
            };
        }
    } else {
        values = {
            ...BASE_SUGGEST,
            "image-black-point": "15",
            "image-gamma": darkBg ? "1.2" : "1",
            "image-contrast": "1.4",
            "image-sharpen": "1.5",
            "image-clahe": lowContrast,
            "image-denoise": darkBg,
            "style-kind": "wave_am", "style-angle": "30"
        };
        if (vividRatio >= 0.18 && colorSet) {
            altColor = {
                penSetKey: colorSet.penSetKey,
                values: { ...values, ...colorSet.patch, "style-kind": "crosshatch", "style-angle": "45", "palette-ink-boost": 0.45 }
            };
        }
    }

    const preset = lineartKind ? "linefill" : kind;
    return { kind, preset, darkBg, lowContrast, vividRatio, values, altColor, stats };
}

// Lấy mẫu pixel từ <img> (theo vùng cắt nếu có), tối đa maxSide px cho nhanh.
export function sampleImageRgba(img, cropRect = null, maxSide = 160) {
    const nw = img.naturalWidth, nh = img.naturalHeight;
    const cx = Math.max(0, Math.round((cropRect?.x ?? 0) * nw));
    const cy = Math.max(0, Math.round((cropRect?.y ?? 0) * nh));
    const cw = Math.max(2, Math.min(nw - cx, Math.round((cropRect?.w ?? 1) * nw)));
    const ch = Math.max(2, Math.min(nh - cy, Math.round((cropRect?.h ?? 1) * nh)));
    const scale = Math.min(1, maxSide / Math.max(cw, ch));
    const w = Math.max(2, Math.round(cw * scale));
    const h = Math.max(2, Math.round(ch * scale));
    const cv = document.createElement("canvas");
    cv.width = w;
    cv.height = h;
    const ctx = cv.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(img, cx, cy, cw, ch, 0, 0, w, h);
    return { data: ctx.getImageData(0, 0, w, h).data, width: w, height: h };
}
