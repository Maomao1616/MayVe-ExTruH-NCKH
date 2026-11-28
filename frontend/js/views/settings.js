// views/settings.js — Tab Cài đặt. Một hàm vào cửa, mỗi khối trên giao diện một hàm:
//   1. initConnection     Kết nối máy (sim / cổng COM)
//   2. initBehavior       Hoạt động: nhịp cập nhật, xác nhận Home, phím tắt (trình duyệt -> PREFS)
//   3. initFirmwareInfo   Cấu hình máy: dòng Firmware
//      initMachineConfig  Cấu hình máy: YAML trên mạch + hồ sơ phần mềm (backend -> MACHINE)
//   4. initDraftSettings  Bản thảo: hạn mức (GET/PUT /api/draw/settings); thư mục cố định, xem ở views/storage.js
//   5. initPinChange      PIN quản lý: đổi (POST /api/auth/pin), ghi data/pin.txt
//   6. initTestSheets     Tờ thử / hiệu chỉnh: tờ nhấc bút (chọn hàng → ghi Z / chờ / tốc độ hạ), tờ hiệu chỉnh bút, bài 7.2–7.5
// Các view khác KHÔNG import file này: chúng đọc MACHINE / PREFS trong core/config.js.
// (Ngôn ngữ và sáng/tối ở khối "Giao diện chung" do app.js lo vì phải chạy trước mọi view.)
import { api, ApiError } from "../core/api.js";
import { auth, isAdmin } from "../core/auth.js";
import { MACHINE, PREFS } from "../core/config.js";
import { t } from "../core/i18n.js";
import { subscribe, setPollInterval, firmwareLabel, isConnected, isStale } from "../core/state.js";
import { refreshDrafts } from "../stores/draftstore.js";

export function initSettings() {
    initConnection();
    initBehavior();
    initFirmwareInfo();
    initMachineConfig();
    initDraftSettings();
    initPinChange();
    initTestSheets();
}

/* ==================== 1. KẾT NỐI MÁY (sim / cổng COM) ==================== */
function initConnection() {
    const form = document.getElementById("connection-form");
    const modeSelect = document.getElementById("connection-mode");
    const portSelect = document.getElementById("serial-port");
    const baudSelect = document.getElementById("serial-baud");
    const refreshButton = document.getElementById("refresh-ports-btn");
    const connectButton = document.getElementById("connect-btn");
    const disconnectButton = document.getElementById("disconnect-btn");
    const help = document.getElementById("connection-help");
    const hostInput = document.getElementById("wifi-host");
    const hostRow = document.getElementById("wifi-host-row");
    const HOST_RE = /^[A-Za-z0-9.-]{1,253}$/;       // cùng luật với backend (api/machine.py ConnectRequest.host)

    if (
        !form || !modeSelect || !portSelect || !baudSelect ||
        !refreshButton || !connectButton || !disconnectButton || !help || !hostInput || !hostRow
    ) {
        console.error("Không tìm thấy đầy đủ phần tử kết nối trong HTML.");
        return;
    }

    let busy = false;
    let backendAvailable = false;
    let connected = false;
    let currentMode = null;
    let lastActionAt = 0;

    // Nhớ lần kết nối thành công gần nhất (trình duyệt này) để không phải chọn lại cổng.
    const CONN_KEY = "extruxy-connection-v1";
    const remembered = (() => {
        try { return JSON.parse(localStorage.getItem(CONN_KEY) ?? "null"); } catch { return null; }
    })();
    const remember = (mode, port, baud, host) => {
        try { localStorage.setItem(CONN_KEY, JSON.stringify({ mode, port, baud, host })); } catch { /* bị chặn */ }
    };
    const MODES = ["sim", "serial", "wifi", "esp"];
    if (MODES.includes(remembered?.mode)) modeSelect.value = remembered.mode;
    if (typeof remembered?.host === "string" && HOST_RE.test(remembered.host)) hostInput.value = remembered.host;
    if ([...baudSelect.options].some((o) => o.value === String(remembered?.baud))) {
        baudSelect.value = String(remembered.baud);
    }

    function setMessage(key, fallback) {
        const translated = t(key);
        help.textContent =
            translated && translated !== key ? translated : fallback;
    }

    function setBusy(value) {
    busy = value;
    if (!value) lastActionAt = Date.now();
    updateControls();
}

    function updateControls() {
        const isSerial = modeSelect.value === "serial";
        const isWifi = modeSelect.value === "wifi";
        const isEsp = modeSelect.value === "esp";

        // Wi-Fi: hiện ô địa chỉ, ẩn cổng COM / baud. ESP32-S3 tự gọi vào máy chủ: không cần ô nào.
        hostRow.hidden = !isWifi;
        portSelect.closest("label").hidden = isWifi || isEsp;
        baudSelect.closest("label").hidden = isWifi || isEsp;
        hostInput.disabled = busy || connected || !isWifi;

        modeSelect.disabled = busy || connected;
        portSelect.disabled =
            busy || connected || !backendAvailable ||
            !isSerial || portSelect.options.length <= 1;

        baudSelect.disabled = busy || connected || !isSerial;
        refreshButton.disabled = busy || !backendAvailable || !isSerial;
        connectButton.disabled = busy || connected || !backendAvailable;
        disconnectButton.disabled = busy || !connected;
    }

    function showError(error) {
        console.error("Lỗi kết nối:", error);

        const code = error instanceof ApiError ? error.code : "";
        const keys = {
            backend_unreachable: [
                "error.backendUnavailable",
                "Không thể kết nối backend."
            ],
            already_connected: [
                "error.already_connected",
                "Bộ điều khiển đã được kết nối."
            ],
            not_connected: [
                "error.not_connected",
                "Bộ điều khiển chưa được kết nối."
            ],
            link_error: [
                "error.link_error",
                "Không thể mở cổng kết nối hoặc kết nối đã bị mất."
            ],
            pyserial_missing: [
                "error.pyserial_missing",
                "Backend chưa có thư viện pyserial."
            ],
            validation_error: [
                "error.validation",
                "Dữ liệu kết nối không hợp lệ."
            ]
        };

        const [key, fallback] = keys[code] || [
            "error.connectionFailed",
            "Kết nối thất bại. Hãy kiểm tra backend và cấu hình."
        ];

        setMessage(key, fallback);
    }

    function updateConnectionDisplay(data) {
        // Chỉ cập nhật khi API thực sự trả về trạng thái kết nối.
        if (!data || typeof data !== "object") return;

        const isConnected =
            data.connected ??
            data.is_connected ??
            data.connection?.connected;

        if (typeof isConnected !== "boolean") return;

        connected = isConnected;

        const mode =
            data.mode ??
            data.connection?.mode ??
            currentMode;

        if (connected) {
            currentMode = mode;
            if (MODES.includes(mode)) {
                modeSelect.value = mode;
            }
            setMessage(
                "settings.connection.connected",
                `Đã kết nối${mode ? ` (${mode})` : ""}.`
            );
        } else {
            currentMode = null;
            setMessage(
                "settings.connection.disconnected",
                "Chưa kết nối bộ điều khiển."
            );
        }

        updateControls();
    }

    function syncFromState(snapshot) {
        // Chưa có kết quả thăm dò đầu tiên, hoặc đang/vừa bấm nút: bỏ qua
        // để không ghi đè kết quả của thao tác bằng dữ liệu thăm dò cũ.
        if (!snapshot.backendOnline && !snapshot.error) return;
        if (busy || Date.now() - lastActionAt < 800) return;

        const wasAvailable = backendAvailable;
        const wasConnected = connected;
        const connection = snapshot.status?.connection;

        backendAvailable = snapshot.backendOnline;
        connected = backendAvailable && connection?.connected === true;

        if (connected && MODES.includes(connection.mode)) {
            currentMode = connection.mode;
            modeSelect.value = connection.mode;
            if (connection.mode === "wifi" && connection.host) hostInput.value = connection.host;
        }
        if (!connected) currentMode = null;

        // Chỉ đổi thông báo khi trạng thái thật sự đổi, để không ghi đè mỗi 0,4 giây.
        if (!backendAvailable) {
            if (wasAvailable) {
                setMessage("error.backendUnavailable", "Không thể kết nối backend.");
            }
        } else if (!wasAvailable || connected !== wasConnected) {
            setMessage(
                connected
                    ? "settings.connection.connected"
                    : "settings.connection.disconnected",
                connected ? "Đã kết nối." : "Chưa kết nối bộ điều khiển."
            );
        }

        updateControls();
    }

    async function checkBackend() {
        try {
            await api.health();
            backendAvailable = true;
            return true;
        } catch (error) {
            backendAvailable = false;
            connected = false;
            currentMode = null;
            showError(error);
            updateControls();
            return false;
        }
    }

    async function loadPorts() {
        if (busy || !backendAvailable) return;

        refreshButton.disabled = true;

        try {
            const result = await api.ports();

            // Hỗ trợ phản hồi dạng mảng hoặc {ports: [...]}
            const ports = Array.isArray(result)
                ? result
                : Array.isArray(result?.ports)
                    ? result.ports
                    : null;

            if (!ports) {
                throw new Error("API danh sách cổng không đúng định dạng.");
            }

            portSelect.replaceChildren();

            if (ports.length === 0) {
                const option = document.createElement("option");
                option.value = "";
                option.textContent = t("settings.connection.noPort");
                portSelect.append(option);
            } else {
                for (const item of ports) {
                    const device =
                        typeof item === "string"
                            ? item
                            : item?.device ?? item?.port ?? item?.name;

                    if (typeof device !== "string" || !device) continue;

                    const option = document.createElement("option");
                    option.value = device;

                    const description =
                        typeof item === "object"
                            ? item.description
                            : null;

                    option.textContent = description
                        ? `${device} — ${description}`
                        : device;

                    portSelect.append(option);
                }

                if (portSelect.options.length === 0) {
                    const option = document.createElement("option");
                    option.value = "";
                    option.textContent = t("settings.connection.noPort");
                    portSelect.append(option);
                }
            }

            // Chọn lại cổng của lần trước nếu vẫn còn cắm.
            if ([...portSelect.options].some((o) => o.value === remembered?.port)) {
                portSelect.value = remembered.port;
            }

            setMessage(
                "settings.connection.portsLoaded",
                `Đã tải danh sách cổng: ${portSelect.options.length} mục.`
            );
        } catch (error) {
                    if (error instanceof ApiError) {
                    showError(error);
                } else {
                    setMessage("settings.connection.portsFailed", "Không thể tải danh sách cổng COM.");
                }
        } finally {
            updateControls();
        }
    }

    async function refreshConnection() {
        try {
            const result = await api.connection();
            updateConnectionDisplay(result);
        } catch (error) {
            console.error("Không thể đọc trạng thái kết nối:", error);
            // Không tự giả định đã kết nối nếu API không đọc được.
        }
    }

    modeSelect.addEventListener("change", async () => {
        updateControls();

        if (modeSelect.value === "serial" && backendAvailable) {
            await loadPorts();
        } else if (modeSelect.value === "wifi") {
            setMessage(
                "settings.connection.wifiHelp",
                "Laptop và mạch phải cùng một mạng Wi-Fi. Gõ fluidnc.local hoặc IP của mạch ($System/IP)."
            );
        } else if (modeSelect.value === "esp") {
            setMessage(
                "settings.connection.espHelp",
                "ESP32-S3 phải đang bật và đã tự nối vào máy chủ (đèn xanh trên ESP). Chưa nối thì bấm Kết nối sẽ báo lỗi."
            );
        } else {
            setMessage(
                "settings.connection.help",
                "Hãy kiểm tra chế độ và cổng kết nối trước khi điều khiển máy thật."
            );
        }
    });

    refreshButton.addEventListener("click", loadPorts);

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (busy || connected) return;

        setBusy(true);

        try {
            if (!await checkBackend()) return;

            const mode = modeSelect.value;
            const port = mode === "serial" ? portSelect.value : null;
            const baud = Number(baudSelect.value);
            const host = mode === "wifi" ? hostInput.value.trim() : null;

            if (mode === "wifi" && !HOST_RE.test(host)) {
                setMessage(
                    "settings.connection.badHost",
                    "Địa chỉ mạch chỉ gồm chữ, số, dấu chấm, gạch ngang (vd fluidnc.local hoặc 192.168.43.20)."
                );
                return;
            }

            if (mode === "serial" && !port) {
                setMessage(
                    "settings.connection.selectPort",
                    "Hãy chọn cổng COM trước khi kết nối."
                );
                return;
            }

            // Baud chỉ có nghĩa với cổng COM; Wi-Fi và máy giả bỏ qua (ô baud đã ẩn), gửi giá trị mặc định.
            if (mode === "serial" && (!Number.isFinite(baud) || baud <= 0)) {
                setMessage(
                    "settings.connection.invalidBaud",
                    "Baud rate không hợp lệ."
                );
                return;
            }
            const sendBaud = Number.isFinite(baud) && baud > 0 ? baud : 115200;

            // Dùng đúng API hiện có; không tự tạo endpoint.
            const result = await api.connect(mode, port, sendBaud, 1, host);

            updateConnectionDisplay(result);

            // Một số backend có thể trả về phản hồi không chứa trạng thái.
            // Đọc lại trạng thái thật trước khi kết luận.
            await refreshConnection();

            if (connected) remember(mode, port, sendBaud, host ?? remembered?.host ?? null);
            if (!connected) {
                setMessage(
                    "settings.connection.verifyFailed",
                    "Backend đã nhận yêu cầu nhưng chưa xác nhận trạng thái kết nối."
                );
            }
        } catch (error) {
            showError(error);
        } finally {
            setBusy(false);
        }
    });

    disconnectButton.addEventListener("click", async () => {
        if (busy || !connected) return;

        setBusy(true);

        try {
            await api.disconnect();
            await refreshConnection();

            if (connected) {
                setMessage(
                    "settings.connection.disconnectVerifyFailed",
                    "Đã gửi yêu cầu ngắt kết nối nhưng backend chưa xác nhận."
                );
            }
        } catch (error) {
            showError(error);
            await refreshConnection();
        } finally {
            setBusy(false);
        }
    });

    // Khởi tạo trạng thái thật từ backend.
    updateControls();

    void (async () => {
        if (await checkBackend()) {
            await refreshConnection();

            if (modeSelect.value === "serial") {
                await loadPorts();
            }
        }
        subscribe(syncFromState);
        updateControls();
    })();
}

/* ==================== 2. HOẠT ĐỘNG (lưu ở trình duyệt -> PREFS) ==================== */
const PREFS_KEY = "extruxy-prefs-v1";
const POLL_CHOICES = [300, 500, 1000];

// Đọc tùy chọn đã lưu vào PREFS; giá trị lạ thì giữ mặc định trong config.js.
function loadPrefs() {
    let saved = {};
    try {
        saved = JSON.parse(localStorage.getItem(PREFS_KEY) ?? "{}") ?? {};
    } catch { /* hỏng hoặc bị chặn: dùng mặc định */ }
    if (POLL_CHOICES.includes(Number(saved.pollMs))) PREFS.pollMs = Number(saved.pollMs);
    if (typeof saved.confirmHome === "boolean") PREFS.confirmHome = saved.confirmHome;
    if (typeof saved.shortcuts === "boolean") PREFS.shortcuts = saved.shortcuts;
    if (typeof saved.notify === "boolean") PREFS.notify = saved.notify;
}

function savePref(key, value) {
    PREFS[key] = value;
    try {
        localStorage.setItem(PREFS_KEY, JSON.stringify(PREFS));
    } catch { /* trình duyệt chặn lưu: vẫn dùng trong phiên này */ }
}

function initBehavior() {
    const poll = document.getElementById("poll-interval");
    const confirmHome = document.getElementById("confirm-home");
    const shortcuts = document.getElementById("shortcuts-enabled");
    const notify = document.getElementById("notify-enabled");

    loadPrefs();
    setPollInterval(PREFS.pollMs);
    if (poll) poll.value = String(PREFS.pollMs);
    if (confirmHome) confirmHome.value = PREFS.confirmHome ? "on" : "off";
    if (shortcuts) shortcuts.value = PREFS.shortcuts ? "on" : "off";
    if (notify) notify.value = PREFS.notify ? "on" : "off";

    poll?.addEventListener("change", () => {
        const ms = Number(poll.value);
        if (!POLL_CHOICES.includes(ms)) return;
        savePref("pollMs", ms);
        setPollInterval(ms);
    });
    confirmHome?.addEventListener("change", () => savePref("confirmHome", confirmHome.value === "on"));
    shortcuts?.addEventListener("change", () => savePref("shortcuts", shortcuts.value === "on"));
    notify?.addEventListener("change", () => savePref("notify", notify.value === "on"));
}

/* ==================== 3. CẤU HÌNH MÁY ==================== */
// Gộp hai nguồn:
//   "Máy": YAML trên mạch, backend đọc/ghi qua serial (/api/machine/config).
//   "App": hồ sơ phần mềm ở backend (/api/profile): Z bút 3 nấc, tốc độ bút, bước jog tối đa.
// Hồ sơ được ghi vào MACHINE (core/config.js) rồi phát `extruxy:profile-changed`,
// nên control.js / preview.js tự dùng giá trị mới mà không cần import file này.

const PROFILE_TO_MACHINE = {
    pen_up_z: "penUpZ", pen_mid_z: "penMidZ", pen_down_z: "penDownZ", gcode_up_z: "gcodeUpZ",
    pen_feed: "penFeed", jog_max_step: "jogMaxStep"
};
let profileLimits = null;           // {khóa: [min, max]} do backend trả về

const currentProfile = () => Object.fromEntries(
    Object.entries(PROFILE_TO_MACHINE).map(([key, field]) => [key, MACHINE[field]]));

function applyProfile(result) {
    const profile = result?.profile ?? {};
    for (const [key, field] of Object.entries(PROFILE_TO_MACHINE)) {
        if (Number.isFinite(profile[key])) MACHINE[field] = profile[key];
    }
    profileLimits = result?.limits ?? profileLimits;
    window.dispatchEvent(new CustomEvent("extruxy:profile-changed", { detail: currentProfile() }));
}

// Backend chưa chạy: giữ giá trị mặc định trong config.js.
async function loadProfile() {
    if (!isAdmin()) return;                  // hồ sơ máy chỉ dành cho quản lý: khách gọi sẽ bị 401
    try {
        applyProfile(await api.profile());
    } catch (error) {
        console.warn("Chưa đọc được hồ sơ máy, dùng giá trị mặc định:", error);
    }
}

async function saveProfile(partial) {
    applyProfile(await api.profileSave({ ...currentProfile(), ...partial }));
}

// Firmware: lấy từ banner hoặc dòng [VER:...] của $I (state.firmwareLabel).
function initFirmwareInfo() {
    const firmware = document.getElementById("settings-firmware-version");
    if (!firmware) return;
    subscribe(() => {
        firmware.textContent = isConnected()
            ? (firmwareLabel() ?? t("common.status.unknown"))
            : t("common.status.disconnected");
    });
}

const GROUPS = ["x", "y", "z", "general"];
const APP_FIELDS = [
    { key: "pen_up_z", group: "z", unit: "mm" },
    { key: "pen_mid_z", group: "z", unit: "mm" },
    { key: "pen_down_z", group: "z", unit: "mm" },
    { key: "gcode_up_z", group: "z", unit: "mm" },
    { key: "pen_feed", group: "z", unit: "mm/min" },
    { key: "jog_max_step", group: "general", unit: "mm" }
];
const Z_TRAVEL = "axes/z/max_travel_mm";

// "axes/x/homing/seek_mm_per_min" -> khóa dịch "mc.field.homing.seek_mm_per_min"
const boardLabelKey = (path) => `mc.field.${path.replace(/^axes\/[xyz]\//, "").replaceAll("/", ".")}`;
const show = (value) => (Number.isFinite(value) ? String(Number(value.toFixed(6))) : "");

function initMachineConfig() {
    const $ = (id) => document.getElementById(id);
    const groupsBox = $("mc-groups");
    const status = $("mc-status");
    const readBtn = $("mc-read-btn");
    const applyBtn = $("mc-apply-btn");
    const saveBtn = $("mc-save-btn");
    const revertBtn = $("mc-revert-btn");
    const modal = $("custom-config-save-modal");
    const backupSelect = $("mc-backup-select");
    const backupLoadBtn = $("mc-backup-load-btn");
    if (!groupsBox || !status || !readBtn || !applyBtn || !saveBtn || !revertBtn) return;

    let board = null;            // kết quả /api/machine/config gần nhất (null: chưa đọc)
    let busy = false;
    let snapshot = null;
    let readFor = null;          // phiên kết nối đã tự đọc cấu hình

    const setStatus = (text, kind = "") => {
        status.textContent = text;
        status.className = `mc-status${kind ? ` is-${kind}` : ""}`;
    };
    const errorText = (error) => (error instanceof ApiError ? error.message : String(error));

    /* --- vẽ các ô --- */
    function row({ kind, id, label, unit, min, max, integer }) {
        const wrap = document.createElement("label");
        wrap.className = "mc-row";
        wrap.dataset.kind = kind;
        wrap.dataset.id = id;

        const name = document.createElement("span");
        name.className = "mc-label";
        const text = document.createElement("span");
        text.textContent = label;
        name.append(text);
        if (kind === "app") {           // mục trên mạch là đa số: không gắn nhãn cho đỡ rối
            const badge = document.createElement("span");
            badge.className = "mc-badge mc-badge-app";
            badge.textContent = t("mc.badge.app");
            name.append(badge);
        }

        const input = document.createElement("input");
        input.type = "number";
        input.inputMode = "decimal";
        input.step = integer ? "1" : "any";
        if (Number.isFinite(min)) input.min = String(min);
        if (Number.isFinite(max)) input.max = String(max);
        input.addEventListener("input", refreshState);

        const unitEl = document.createElement("span");
        unitEl.className = "mc-unit";
        unitEl.textContent = unit;

        const flag = document.createElement("span");
        flag.className = "mc-flag";
        flag.title = t("mc.legend.unsaved");
        flag.textContent = "●";

        wrap.append(name, input, unitEl, flag);
        return wrap;
    }

    function render() {
        const fields = board?.fields ?? [];
        groupsBox.replaceChildren();
        for (const group of GROUPS) {
            const set = document.createElement("fieldset");
            set.className = "mc-group";
            const legend = document.createElement("legend");
            legend.textContent = t(`mc.group.${group}`);
            set.append(legend);
            for (const f of fields.filter((item) => item.group === group)) {
                set.append(row({ kind: "board", id: f.path, label: t(boardLabelKey(f.path)),
                    unit: f.unit, min: f.min, max: f.max, integer: f.integer }));
            }
            for (const f of APP_FIELDS.filter((item) => item.group === group)) {
                const [min, max] = profileLimits?.[f.key] ?? [];
                set.append(row({ kind: "app", id: f.key, label: t(`mc.field.${f.key}`),
                    unit: f.unit, min, max }));
            }
            groupsBox.append(set);
        }
        fillInputs();
    }

    const rows = () => [...groupsBox.querySelectorAll(".mc-row")];
    const original = (r) => (r.dataset.kind === "board"
        ? board?.values?.[r.dataset.id]
        : currentProfile()[r.dataset.id]);

    function fillInputs() {
        for (const r of rows()) {
            r.querySelector("input").value = show(original(r));
        }
        refreshState();
    }

    function edits(kind) {
        const out = {};
        for (const r of rows().filter((item) => item.dataset.kind === kind)) {
            const raw = r.querySelector("input").value.trim();
            const value = Number(raw);
            if (raw === "" || !Number.isFinite(value)) continue;
            const before = original(r);
            if (!Number.isFinite(before) || Math.abs(value - before) > 1e-9) out[r.dataset.id] = value;
        }
        return out;
    }

    /* --- bật/tắt theo trạng thái máy --- */
    function boardBlockReason() {
        const s = snapshot?.status;
        if (!isConnected() || isStale()) return t("mc.block.notConnected");
        const job = s.job?.state;
        if (job === "running" || job === "finishing") return t("mc.block.job");
        if (s.stopping) return t("mc.block.stopping");
        if (!["Idle", "Alarm"].includes(s.machine?.state)) return t("mc.block.notIdle");
        // Máy thật = USB hoặc Wi-Fi (giống REAL_MODES ở services/machine.py)
        const real = s.connection?.mode === "serial" || s.connection?.mode === "wifi";
        if (real && !s.connection?.motion_unlocked) return t("mc.block.locked");
        return null;
    }

    function refreshState() {
        const blocked = boardBlockReason();
        const canRead = isConnected() && !isStale() && !busy;
        const boardEdits = edits("board");
        const appEdits = edits("app");
        const unsaved = new Set(board?.unsaved ?? []);

        for (const r of rows()) {
            const isBoard = r.dataset.kind === "board";
            const input = r.querySelector("input");
            input.disabled = busy || (isBoard && (!board || !isConnected()));
            r.classList.toggle("is-dirty", r.dataset.id in (isBoard ? boardEdits : appEdits));
            r.classList.toggle("is-unsaved", isBoard && unsaved.has(r.dataset.id));
        }

        const dirty = Object.keys(boardEdits).length + Object.keys(appEdits).length;
        readBtn.disabled = !canRead;
        if (backupLoadBtn) backupLoadBtn.disabled = busy || !board || !backupSelect?.value;
        revertBtn.disabled = busy || dirty === 0;
        applyBtn.disabled = busy || dirty === 0 || (Object.keys(boardEdits).length > 0 && blocked !== null);
        // Lưu được bất cứ lúc nào đã đọc cấu hình và không còn ô "Máy" chưa áp dụng: kể cả khi các ô ở đây không khác tệp,
        // vì mục đổi bằng terminal ($/axes/x/homing/pulloff_mm=...) không có ô nên không hiện chấm "chưa lưu".
        saveBtn.disabled = busy || blocked !== null || !board || Object.keys(boardEdits).length > 0;
        $("mc-file").textContent = board?.file ?? "—";
        return blocked;
    }

    /* --- kiểm tra trước khi gửi (backend vẫn kiểm lại) --- */
    function validateEdits(boardEdits, appEdits) {
        const pen = { ...currentProfile(), ...appEdits };
        if (!(pen.pen_down_z < pen.pen_mid_z && pen.pen_mid_z < pen.pen_up_z)) return t("mc.err.penOrder");
        if (!(pen.gcode_up_z > pen.pen_down_z)) return t("mc.err.gcodeUp");
        const zTravel = boardEdits[Z_TRAVEL] ?? board?.values?.[Z_TRAVEL];
        if (Number.isFinite(zTravel) && (pen.pen_up_z > zTravel || pen.gcode_up_z > zTravel || pen.pen_down_z < 0)) {
            return `${t("mc.err.penTravel")} (0–${show(zTravel)} mm)`;
        }
        return null;
    }

    /* --- thao tác --- */
    async function run(task) {
        busy = true;
        refreshState();
        try {
            await task();
        } catch (error) {
            setStatus(errorText(error), "error");
        } finally {
            busy = false;
            refreshState();
        }
    }

    function useBoard(result) {
        board = result;
        const x = result?.values?.["axes/x/max_travel_mm"];
        const y = result?.values?.["axes/y/max_travel_mm"];
        if (Number.isFinite(x)) MACHINE.travelX = x;      // kiểm vượt vùng khi chạy tệp
        if (Number.isFinite(y)) MACHINE.travelY = y;
        // Tốc độ tối đa thật của máy (G0 chạy ở đây; G1 nhanh hơn cũng bị chặn ở đây): cảnh báo "cao hơn tốc độ tối đa"
        // và ước tính thời gian dùng số này thay cho số mặc định trong config.js.
        const rates = ["axes/x/max_rate_mm_per_min", "axes/y/max_rate_mm_per_min"].map((k) => result?.values?.[k]);
        if (rates.every(Number.isFinite)) MACHINE.rapidFeed = Math.min(...rates);
        render();
    }

    const readBoard = () => run(async () => {
        setStatus(t("mc.reading"));
        useBoard(await api.machineConfig());
        setStatus(board.unsaved.length ? t("mc.readUnsaved") : t("mc.readOk"),
            board.unsaved.length ? "" : "success");
    });

    readBtn.addEventListener("click", readBoard);

    // Bản sao lưu nằm trên máy tính (data/config_backups). Qua USB chỉ ghi được cấu hình
    // ĐANG CHẠY, nên khôi phục = nạp giá trị vào ô -> Áp dụng -> Lưu vào mạch (mất chú thích #).
    async function loadBackupList() {
        if (!backupSelect) return;
        try {
            const { backups } = await api.machineConfigBackups();
            const keep = backupSelect.value;
            backupSelect.replaceChildren(...(backups.length ? backups : [null]).map((item) => {
                const option = document.createElement("option");
                option.value = item?.name ?? "";
                option.textContent = item ? item.name.replace(/^(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})_/,
                    "$3/$2/$1 $4:$5:$6 · ") : t("mc.backup.none");
                return option;
            }));
            if ([...backupSelect.options].some((o) => o.value === keep)) backupSelect.value = keep;
        } catch { /* backend chưa chạy: giữ danh sách cũ */ }
        refreshState();
    }
    backupSelect?.addEventListener("change", refreshState);
    backupLoadBtn?.addEventListener("click", () => run(async () => {
        const { name, values } = await api.machineConfigBackup(backupSelect.value);
        let count = 0;
        for (const r of rows().filter((item) => item.dataset.kind === "board")) {
            const value = values[r.dataset.id];
            if (Number.isFinite(value)) { r.querySelector("input").value = show(value); count += 1; }
        }
        setStatus(`${t("mc.backup.loaded")} ${name} (${count}). ${t("mc.backup.next")}`);
    }));
    loadBackupList();

    revertBtn.addEventListener("click", () => {
        fillInputs();
        setStatus("");
    });

    applyBtn.addEventListener("click", () => {
        const boardEdits = edits("board");
        const appEdits = edits("app");
        const problem = validateEdits(boardEdits, appEdits);
        if (problem) { setStatus(problem, "error"); return; }
        run(async () => {
            const done = [];
            if (Object.keys(appEdits).length) {
                await saveProfile(appEdits);
                done.push(t("mc.appliedApp"));
            }
            if (Object.keys(boardEdits).length) {
                setStatus(t("mc.applying"));
                const result = await api.machineConfigApply(boardEdits);
                useBoard(result);
                if (result.failed?.length) {
                    throw new Error(`${t("mc.err.notConfirmed")} ${result.failed.map((f) => f.path).join(", ")}`);
                }
                done.push(t("mc.appliedBoard"));
            }
            fillInputs();
            setStatus(done.join(" "), "success");
        });
    });

    saveBtn.addEventListener("click", () => {
        if (!modal) return;
        $("modal-config-file").textContent = board?.file ?? "—";
        $("modal-config-changes").textContent = (board?.unsaved ?? [])
            .map((path) => `${t(boardLabelKey(path))} (${path.split("/")[1]?.toUpperCase() ?? ""})`)
            .join(", ") || "—";
        modal.hidden = false;
        $("modal-config-cancel-btn")?.focus();
    });
    $("modal-config-cancel-btn")?.addEventListener("click", () => { modal.hidden = true; });
    $("modal-config-confirm-btn")?.addEventListener("click", () => {
        modal.hidden = true;
        run(async () => {
            setStatus(t("mc.saving"));
            const result = await api.machineConfigSave();
            useBoard(await api.machineConfig());
            loadBackupList();                       // vừa có thêm một bản sao lưu
            setStatus(`${result.verified ? t("mc.savedOk") : t("mc.savedMismatch")} ${t("mc.backupAt")} ${result.backup}`,
                result.verified ? "success" : "error");
        });
    });

    window.addEventListener("extruxy:profile-changed", () => { if (!busy) render(); });
    loadProfile();

    subscribe((state) => {
        snapshot = state;
        const connection = state.status?.connection;
        const key = isConnected() ? `${connection.mode}:${connection.port}` : null;
        if (key === null) {
            if (board) { board = null; render(); }
            readFor = null;
        } else if (readFor !== key && !isStale() && !busy) {
            // Tự đọc một lần mỗi phiên kết nối (chỉ đọc, được phép cả khi máy đang khóa).
            const job = state.status?.job?.state;
            if (job !== "running" && job !== "finishing" && !state.status?.stopping) {
                readFor = key;
                readBoard();
            }
        }
        const blocked = refreshState();
        if (!busy && board && blocked && !status.textContent) setStatus(blocked);
    });

    render();
}

/* ==================== 4. BẢN THẢO (thư mục lưu + hạn mức) ==================== */
function initDraftSettings() {
    const $ = (id) => document.getElementById(id);
    const count = document.getElementById("draft-max-count");
    const size = document.getElementById("draft-max-mb");
    const save = document.getElementById("draft-settings-save-btn");
    const status = document.getElementById("draft-settings-status");
    const folder = document.getElementById("draft-settings-folder");
    if (!count || !size || !save || !status) return;

    const show = (result) => {
        count.value = String(result.settings.max_count);
        size.value = String(result.settings.max_mb);
        if ($("customer-days")) $("customer-days").value = String(result.settings.customer_days ?? 5);
        if (folder) { folder.textContent = result.folder; folder.title = result.folder; }
    };
    const say = (key, kind = "") => {
        status.textContent = t(key);
        status.classList.toggle("is-error", kind === "error");
        status.classList.toggle("is-success", kind === "success");
    };

    async function load() {
        try {
            show(await api.drawSettings());
        } catch { /* backend chưa chạy: giữ giá trị trong HTML */ }
    }

    save.addEventListener("click", async () => {
        save.disabled = true;
        try {
            show(await api.drawSettingsSave({
                max_count: Number(count.value), max_mb: Number(size.value), customer_days: Number($("customer-days")?.value || 5)
            }));
            say("settings.drafts.saved", "success");
            refreshDrafts();                          // đổi thư mục: danh sách bản thảo ở hai tab đọc lại
        } catch (error) {
            const key = error instanceof ApiError ? `drawing.error.${error.code}` : "drawing.error.internal_error";
            status.textContent = t(key) === key ? String(error.message) : t(key);
            if (error instanceof ApiError && error.code === "bad_param" && error.message) status.textContent += ` — ${error.message}`;
            status.classList.remove("is-success");
            status.classList.add("is-error");
        } finally {
            save.disabled = false;
        }
    });

    load();
}

/* ==================== 5. PIN QUẢN LÝ ==================== */
function initPinChange() {
    const $ = (id) => document.getElementById(id);
    const oldPin = $("pin-old"), newPin = $("pin-new"), newPin2 = $("pin-new2");
    const save = $("pin-save-btn"), status = $("pin-status"), state = $("pin-state"), oldLabel = $("pin-old-label");
    if (!oldPin || !newPin || !newPin2 || !save || !status) return;

    const say = (text, kind = "") => {
        status.textContent = text;
        status.classList.toggle("is-error", kind === "error");
        status.classList.toggle("is-success", kind === "success");
    };
    // Chưa đặt PIN: ai cũng là quản lý, không cần PIN hiện tại.
    const showState = () => {
        if (state) state.textContent = auth.pinSet ? t("settings.pin.set") : t("settings.pin.notSet");
        if (oldLabel) oldLabel.hidden = !auth.pinSet;
    };
    showState();
    window.addEventListener("extruxy:language-changed", showState);

    // Dấu ✓ / ✕ ở ô "Nhập lại": hai lần nhập đã trùng chưa (chưa gõ ô nhập lại thì không hiện gì).
    const match = $("pin-match");
    const showMatch = () => {
        const typed = newPin2.value !== "";
        const same = newPin.value === newPin2.value;
        match.textContent = !typed ? "" : same ? "✓" : "✕";
        match.title = !typed ? "" : t(same ? "settings.pin.match" : "settings.pin.noMatch");
        match.classList.toggle("is-ok", typed && same);
        match.classList.toggle("is-bad", typed && !same);
        newPin2.classList.toggle("is-match", typed && same);
        newPin2.classList.toggle("is-mismatch", typed && !same);
    };
    newPin.addEventListener("input", showMatch);
    newPin2.addEventListener("input", showMatch);
    window.addEventListener("extruxy:language-changed", showMatch);

    save.addEventListener("click", async () => {
        if (newPin.value !== newPin2.value) return say(t("settings.pin.mismatch"), "error");
        save.disabled = true;
        try {
            await api.changePin(oldPin.value, newPin.value);
            say(t("settings.pin.done"), "success");
            setTimeout(() => window.location.reload(), 900);     // phiên mới đã được cấp: tải lại cho mọi view
        } catch (error) {
            const key = error instanceof ApiError ? `auth.error.${error.code}` : "";
            say(key && t(key) !== key ? t(key) : String(error.message ?? error), "error");
            save.disabled = false;
        }
    });
}

/* ==================== 6. TỜ THỬ / HIỆU CHỈNH ==================== */
// Mỗi nút tạo một bản thảo (POST /api/draw/testsheet, backend services/drawing/testsheets.py). Tờ nhấc bút trả thêm bảng
// hàng N ↔ (Z nhấc, chờ, tốc độ hạ); "Dùng hàng N" ghi Z nhấc vào hồ sơ (gcode_up_z) và chờ / tốc độ hạ vào ô tab Tạo bản vẽ.
const SHEET_KEY = "extruxy-liftsheet-v1";
const LIFT_MAX_ROWS = 24;                       // = testgcode.LIFT_MAX_ROWS

function initTestSheets() {
    const $ = (id) => document.getElementById(id);
    const panel = $("testsheet-panel");
    if (!panel) return;
    const status = $("sheet-status");
    const say = (text, kind = "") => {
        status.textContent = text;
        status.classList.toggle("is-error", kind === "error");
        status.classList.toggle("is-success", kind === "success");
    };
    const errorText = (error) => {
        const key = error instanceof ApiError ? `sheet.error.${error.code}` : "";
        if (key && t(key) !== key) return t(key);
        return error instanceof ApiError && error.message ? error.message : String(error?.message ?? error);
    };

    const machine = () => ({ work_w: MACHINE.travelX, work_h: MACHINE.travelY, z_travel: MACHINE.travelZ, rapid_feed: MACHINE.rapidFeed });
    const gcode = () => {
        const num = (id, fallback) => { const v = Number($(id)?.value); return Number.isFinite(v) && v > 0 ? v : fallback; };
        const wait = (id) => { const v = Number($(id)?.value); return $(id)?.value.trim() !== "" && v >= 0 && v <= 5 ? v : 0.05; };
        return { pen_up_z: MACHINE.gcodeUpZ, pen_down_z: MACHINE.penDownZ, pen_feed: MACHINE.penFeed,
                 draw_feed: num("draw-feed", 5000), pen_down_feed: num("pen-down-feed", 2000),
                 delay_up_s: wait("pen-delay-up"), delay_down_s: wait("pen-delay-down") };   // chờ = ô ở tab Tạo bản vẽ
    };
    const group = (name) => [...panel.querySelectorAll(`[data-sheet-group="${name}"]:checked`)].map((e) => Number(e.value));

    async function create(kind, options, button) {
        button.disabled = true;
        say(t("sheet.creating"));
        try {
            const result = await api.drawTestSheet({ kind, machine: machine(), gcode: gcode(), options });
            refreshDrafts();
            say(t("sheet.created").replace("{name}", result.draft?.name ?? ""), "success");
            return result;
        } catch (error) {
            say(errorText(error), "error");
            return null;
        } finally {
            button.disabled = false;
            updateCount();
        }
    }

    /* --- tờ nhấc bút --- */
    const liftBtn = $("sheet-lift-btn");
    const count = $("sheet-lift-count");
    function updateCount() {
        const rows = group("ups").length * group("delays").length * group("down_feeds").length;
        count.textContent = t("sheet.lift.count").replace("{n}", String(rows)).replace("{max}", String(LIFT_MAX_ROWS));
        count.classList.toggle("is-error", rows === 0 || rows > LIFT_MAX_ROWS);
        liftBtn.disabled = rows === 0 || rows > LIFT_MAX_ROWS;
    }
    panel.addEventListener("change", (event) => { if (event.target.matches("[data-sheet-group]")) updateCount(); });
    window.addEventListener("extruxy:language-changed", () => { updateCount(); renderRows(); });
    updateCount();

    liftBtn.addEventListener("click", async () => {
        const result = await create("lift", { ups: group("ups"), delays: group("delays"), down_feeds: group("down_feeds") }, liftBtn);
        if (!result?.rows) return;
        saved = { name: result.draft?.name ?? "", created: Date.now(), rows: result.rows, used: null };
        persist();
        renderRows();
    });

    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(SHEET_KEY) ?? "null"); } catch { /* hỏng: bỏ */ }
    const persist = () => { try { localStorage.setItem(SHEET_KEY, JSON.stringify(saved)); } catch { /* bị chặn */ } };

    const fmt = (v) => String(Number(v)).replace(".", t("sheet.decimal"));
    function renderRows() {
        const box = $("sheet-lift-result");
        if (!saved?.rows?.length) { box.hidden = true; return; }
        box.hidden = false;
        $("sheet-lift-result-title").textContent = `${saved.name} · ${new Date(saved.created).toLocaleString()}`;
        const table = $("sheet-lift-table");
        const head = document.createElement("tr");
        for (const key of ["sheet.col.row", "sheet.col.up", "sheet.col.delay", "sheet.col.downFeed", "sheet.col.est", ""]) {
            const th = document.createElement("th");
            th.textContent = key ? t(key) : "";
            head.append(th);
        }
        const body = saved.rows.map((row) => {
            const tr = document.createElement("tr");
            tr.classList.toggle("is-used", saved.used === row.n);
            const cells = [row.n, `Z${fmt(row.up)}`, `${fmt(row.delay)} s`, fmt(row.down_feed), `${row.est_s.toFixed(1)} s`];
            for (const text of cells) { const td = document.createElement("td"); td.textContent = String(text); tr.append(td); }
            const action = document.createElement("td");
            const use = document.createElement("button");
            use.type = "button";
            use.className = "secondary-button sheet-use";
            use.textContent = saved.used === row.n ? t("sheet.used") : t("sheet.use");
            use.addEventListener("click", () => useRow(row, use));
            action.append(use);
            tr.append(action);
            return tr;
        });
        table.replaceChildren(head, ...body);
    }

    async function useRow(row, button) {
        button.disabled = true;
        try {
            await saveProfile({ gcode_up_z: row.up });
            window.dispatchEvent(new CustomEvent("extruxy:gcode-timing", { detail: { delay: row.delay, downFeed: row.down_feed } }));
            saved.used = row.n;
            persist();
            renderRows();
            say(t("sheet.usedDone").replace("{n}", String(row.n)).replace("{up}", fmt(row.up)).replace("{delay}", fmt(row.delay))
                .replace("{feed}", fmt(row.down_feed)), "success");
        } catch (error) {
            say(errorText(error), "error");
            button.disabled = false;
        }
    }
    renderRows();

    /* --- tờ hiệu chỉnh bút + bộ thử máy --- */
    const penButton = $("sheet-pen-btn");
    penButton.addEventListener("click", async () => {
        const width = Number($("sheet-pen-width").value);
        if (!(width >= 0.1 && width <= 2)) return say(t("sheet.error.pen"), "error");
        penButton.disabled = true;           // (không dùng event.currentTarget: sau await nó là null)
        try {
            const body = { machine: machine(), gcode: gcode(), pen_width_mm: width, paper: $("sheet-pen-paper").value };
            const result = await api.drawCalibration(body);
            refreshDrafts();
            say(t("sheet.created").replace("{name}", result.draft?.name ?? ""), "success");
        } catch (error) {
            say(errorText(error), "error");
        } finally {
            penButton.disabled = false;
        }
    });

    // Thang tông nạp ở tab Tạo bản vẽ (chọn bút / kiểu tô / preset ở đó): chuyển tab rồi nhờ drawing.js nạp ảnh.
    // 13/11/2026: gộp "Thang xám" và "Tờ hiệu chỉnh tông" (tờ tông sinh thẳng nét theo kiểu gạch, nay bỏ khỏi giao diện;
    // route POST /api/draw/calibration sheet = "tone" vẫn còn).
    $("sheet-tone-btn").addEventListener("click", () => {
        document.getElementById("tab-drawing")?.click();
        window.dispatchEvent(new CustomEvent("extruxy:tone-ramp", { detail: { paper: $("sheet-tone-paper").value } }));
    });

    for (const button of panel.querySelectorAll("[data-sheet-kind]")) {
        button.addEventListener("click", () => {
            const kind = button.dataset.sheetKind;
            let options = {};
            if (kind === "speed" || kind === "lost" || kind === "accel") {
                const speeds = $("sheet-speeds").value.split(/[,;\s]+/).filter(Boolean).map(Number);
                if (!speeds.length || speeds.some((v) => !Number.isFinite(v))) return say(t("sheet.error.speeds"), "error");
                options = { speeds };
            } else if (kind === "drag") {
                options = { delay: Number($("sheet-drag-delay").value) };
            }
            create(kind, options, button);
        });
    }
}
