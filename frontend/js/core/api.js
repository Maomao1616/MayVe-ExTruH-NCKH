// DUY NHẤT nơi gọi fetch. Chỉ dùng các endpoint có trong backend v0.2.0.

const BASE = "/api";

// Lỗi chuẩn hóa: code ổn định để i18n dịch, không hiển thị thẳng message.
export class ApiError extends Error {
    constructor(code, message, status) {
        super(message || code);
        this.code = code;
        this.status = status;
    }
}

async function request(method, path, body, { text = false } = {}) {
    const isForm = body instanceof FormData;       // tải tệp lên: để trình duyệt tự đặt Content-Type
    let response;
    try {
        response = await fetch(BASE + path, {
            method,
            headers: body && !isForm ? { "Content-Type": "application/json" } : undefined,
            body: body ? (isForm ? body : JSON.stringify(body)) : undefined
        });
    } catch {
        throw new ApiError("backend_unreachable", "Không gọi được backend", 0);
    }

    if (text && response.ok) return response.text();      // G-code / SVG: nội dung thô
    let data = null;
    try { data = await response.json(); } catch { /* không có JSON */ }

    if (!response.ok) {
        // Phiên quản lý hết hạn / bị đăng xuất: core/auth.js nghe sự kiện này và tải lại trang ở chế độ khách.
        if (data?.error?.code === "auth_required") window.dispatchEvent(new Event("extruxy:auth-lost"));
        if (data?.error) throw new ApiError(data.error.code, data.error.message, response.status);
        if (data?.detail) throw new ApiError("validation_error", "Dữ liệu không hợp lệ", response.status);
        throw new ApiError("http_error", `HTTP ${response.status}`, response.status);
    }
    return data;
}

export const api = {
    health: () => request("GET", "/health"),
    share: () => request("GET", "/share"),
    me: () => request("GET", "/auth/me"),
    login: (pin) => request("POST", "/auth/login", { pin }),
    logout: () => request("POST", "/auth/logout"),
    changePin: (oldPin, newPin) => request("POST", "/auth/pin", { old_pin: oldPin, new_pin: newPin }),
    ports: () => request("GET", "/ports"),
    connection: () => request("GET", "/connection"),
    connect: (mode, port = null, baud = 115200, simSpeed = 1, host = null) =>
        request("POST", "/connect", host ? { mode, port, baud, sim_speed: simSpeed, host }
            : { mode, port, baud, sim_speed: simSpeed }),
    disconnect: () => request("POST", "/disconnect"),
    status: () => request("GET", "/status"),
    command: (line) => request("POST", "/command", { line }),
    realtime: (action) => request("POST", "/realtime", { action }),
    jobStart: (name, lines, client = null) => request("POST", "/jobs", client ? { name, lines, client } : { name, lines }),
    drawCalibration: (body) => request("POST", "/draw/calibration", body),
    drawTestSheet: (body) => request("POST", "/draw/testsheet", body),
    eventsUrl: (since = 0) => `${BASE}/events?since=${Number(since) || 0}`,          // luồng SSE (core/state.js)
    customerSend: (form) => request("POST", "/customer", form),                  // khách gửi ảnh (FormData: file + meta)
    customers: () => request("GET", "/customer"),
    customerSeen: (id) => request("POST", `/customer/${encodeURIComponent(id)}/seen`),
    customerDelete: (id) => request("DELETE", `/customer/${encodeURIComponent(id)}`),
    customerImageUrl: (id) => `${BASE}/customer/${encodeURIComponent(id)}/image`,
    async customerImage(id) {
        let response;
        try { response = await fetch(this.customerImageUrl(id)); } catch { throw new ApiError("backend_unreachable", "Không gọi được backend", 0); }
        if (!response.ok) throw new ApiError("not_found", "Không có ảnh này", response.status);
        return response.blob();
    },
    joblogs: () => request("GET", "/joblogs"),
    // window = chỉ lấy chừng này giây (0 / bỏ trống = cả lần chạy); end = giây kết thúc cửa sổ (bỏ trống = cuối lần chạy)
    joblog: (id, points = 3000, window = 0, end = null) => request("GET",
        `/joblogs/${encodeURIComponent(id)}?points=${points}${window > 0 ? `&window=${window}` : ""}${end !== null && window > 0 ? `&end=${end}` : ""}`),
    joblogDelete: (id) => request("DELETE", `/joblogs/${encodeURIComponent(id)}`),
    joblogCsvUrl: (id) => `${BASE}/joblogs/${encodeURIComponent(id)}/csv`,
    log: (since = 0) => request("GET", `/log?since=${since}`),
    motion: (on, pin = null) => request("POST", "/motion", { on, pin }),
    jobCancel: (mode = "reset", liftZ = null, liftFeed = 1000) =>
        request("POST", "/jobs/cancel", { mode, lift_z: liftZ, lift_feed: liftFeed }),
    jobResumeInfo: () => request("GET", "/jobs/resume"),
    jobResume: (acceptWcoChange = false) => request("POST", "/jobs/resume", { accept_wco_change: acceptWcoChange }),
    jobResumeDiscard: () => request("DELETE", "/jobs/resume"),
    // Bộ nhớ tệp (flash) của mạch — views/boardfiles.js. Tải về dùng liên kết thường (boardFileUrl).
    boardFiles: () => request("GET", "/board/files"),
    boardFileUpload: (file) => {
        const form = new FormData();
        form.append("file", file, file.name);
        return request("POST", "/board/files", form);
    },
    boardFileDelete: (name) => request("DELETE", `/board/files/${encodeURIComponent(name)}`),
    boardFileUrl: (name) => `${BASE}/board/files/${encodeURIComponent(name)}`,
    machineConfig: () => request("GET", "/machine/config"),
    machineConfigApply: (values) => request("POST", "/machine/config", { values }),
    machineConfigSave: () => request("POST", "/machine/config/save"),
    machineConfigBackups: () => request("GET", "/machine/config/backups"),
    machineConfigBackup: (name) => request("GET", `/machine/config/backups/${encodeURIComponent(name)}`),
    profile: () => request("GET", "/profile"),
    profileSave: (profile) => request("PUT", "/profile", profile),

    // --- lưu trữ trên máy chủ: macro, xem thư mục dữ liệu ---
    macros: () => request("GET", "/macros"),
    macroCreate: (macro) => request("POST", "/macros", macro),
    macroUpdate: (id, macro) => request("PUT", `/macros/${id}`, macro),
    macroDelete: (id) => request("DELETE", `/macros/${id}`),
    storage: () => request("GET", "/storage"),

    // --- tab Viết chữ / in trang PDF (docs/10_TAB_BETA_PDF.md; gỡ: xóa khối này) ---
    betaPdfUpload: (file) => {
        const form = new FormData();
        form.append("file", file);
        return request("POST", "/beta/pdf/upload", form);
    },
    betaPdfImport: (doc, options = {}) => request("POST", "/beta/pdf/import", { doc, options }),
    betaPdfImportAll: (doc, options = {}, machine = {}, gcode = {}, layout = {}) =>
        request("POST", "/beta/pdf/import-all", { doc, options, machine, gcode, layout }),
    betaPdfBatch: (task) => request("GET", `/beta/pdf/batch/${encodeURIComponent(task)}`),
    betaPdfPreviewUrl: (doc, page, dpi = 70) => `${BASE}/beta/pdf/${encodeURIComponent(doc)}/page/${page}/preview.png?dpi=${dpi}`,
    betaFontGet: () => request("GET", "/beta/font"),
    betaFontInit: (overwrite = false) => request("POST", "/beta/font/init", { overwrite }),
    betaFontSaveGlyph: (code, payload) => request("PUT", `/beta/font/glyph/${code}`, payload),
    betaFontResetGlyph: (code) => request("POST", `/beta/font/glyph/${code}/reset`),
    betaFontSaveMark: (name, payload) => request("PUT", `/beta/font/mark/${encodeURIComponent(name)}`, payload),
    betaFontResetMark: (name) => request("POST", `/beta/font/mark/${encodeURIComponent(name)}/reset`),
    betaFontPreview: (text, draft_glyph = null, draft_mark = null) =>
        request("POST", "/beta/font/preview", { text, draft_glyph, draft_mark }),
    betaFontExportUrl: () => `${BASE}/beta/font/export`,
    betaFontImport: (file) => {
        const form = new FormData();
        form.append("file", file);
        return request("POST", "/beta/font/import", form);
    },

    // --- tab Tạo bản vẽ (docs/05_TAB_TAO_BAN_VE.md mục 7) ---
    drawSchema: () => request("GET", "/draw/schema"),
    drawImport: (file, options = {}) => {
        const form = new FormData();
        form.append("file", file);
        form.append("options", JSON.stringify(options));
        return request("POST", "/draw/import", form);
    },
    drawTask: (task) => request("GET", `/draw/tasks/${task}`),
    drawTaskCancel: (task) => request("POST", `/draw/tasks/${task}/cancel`),
    drawTaskDrop: (task) => request("DELETE", `/draw/tasks/${task}`),
    drawPreview: (task, tol = 0.3) => request("GET", `/draw/tasks/${task}/preview?tol=${tol}`),
    drawGcode: (payload) => request("POST", "/draw/gcode", payload),
    drawDraftCreate: (payload) => request("POST", "/draw/drafts", payload),
    drawDrafts: () => request("GET", "/draw/drafts"),
    drawDraftGcode: (id, file) => request("GET", `/draw/drafts/${id}/gcode/${file}`, null, { text: true }),
    drawDraftPreview: (id) => request("GET", `/draw/drafts/${id}/preview.svg`, null, { text: true }),
    drawDraftUpdate: (id, patch) => request("PATCH", `/draw/drafts/${id}`, patch),
    drawDraftReorder: (ids) => request("POST", "/draw/drafts/reorder", { ids }),
    drawDraftDelete: (id) => request("DELETE", `/draw/drafts/${id}`),
    drawGcodeImport: (name, lines, workW, workH) => {
        const form = new FormData();
        form.append("file", new File([lines.join("\n") + "\n"], name, { type: "text/plain" }));
        form.append("work_w", String(workW));
        form.append("work_h", String(workH));
        return request("POST", "/draw/drafts/import-gcode", form);
    },
    drawSettings: () => request("GET", "/draw/settings"),
    drawSettingsSave: (settings) => request("PUT", "/draw/settings", settings),
};
