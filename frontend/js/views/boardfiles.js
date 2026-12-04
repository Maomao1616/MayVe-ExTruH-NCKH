// views/boardfiles.js — Cài đặt → Bộ nhớ mạch: tệp trong flash (LocalFS) của mạch MKS, như trình quản lý tệp của WebUI.
// Xem / tải về / nạp / xóa qua /api/board/files (backend gọi máy chủ web của mạch, hoặc kho giả khi sim).
// Chạy = gửi `$LocalFS/Run=/<tệp>` qua /api/command, nên khóa chuyển động của máy thật vẫn áp như lệnh Terminal.
// Không tự làm mới theo nhịp: mỗi lần đọc là một lượt Wi-Fi tới mạch. Đọc khi mở tab Cài đặt, khi nối mạch, khi bấm Làm mới.
import { api, ApiError } from "../core/api.js";
import { t } from "../core/i18n.js";
import { subscribe } from "../core/state.js";
import { formatSize } from "../lib/drafts.js";
import { askConfirm } from "../core/confirm.js";

const $ = (id) => document.getElementById(id);
const RUNNABLE = /\.(gcode|gc|nc|ngc|txt)$/i;                 // tệp G-code: có nút Chạy
const HIGH_PCT = 90;                                          // từ 90 % dùng: thanh chuyển màu cảnh báo
const isCritical = (name) => /\.ya?ml$/i.test(name) || name === "index.html.gz";

let data = null;
let busy = false;
let connectionKey = "";

const fill = (template, vars) => Object.entries(vars).reduce((s, [k, v]) => s.replace(`{${k}}`, String(v)), template);

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

function errorText(error) {
    const key = error instanceof ApiError ? `settings.board.error.${error.code}` : "";
    if (key && t(key) !== key) return t(key);
    return error instanceof ApiError && error.message ? error.message : String(error?.message ?? error);
}

function say(text, isError = false) {
    const status = $("board-files-status");
    if (!status) return;
    status.textContent = text;
    status.classList.toggle("is-error", isError);
}

export function initBoardFiles() {
    if (!$("board-files-list")) return;
    $("board-files-refresh-btn")?.addEventListener("click", load);
    $("board-files-input")?.addEventListener("change", updateUploadButton);
    $("board-files-upload-btn")?.addEventListener("click", upload);
    $("tab-settings")?.addEventListener("click", () => { if (!data) load(); });
    window.addEventListener("extruxy:language-changed", render);
    subscribe((state) => {
        const c = state.status?.connection;
        const key = c?.connected ? `${c.mode}:${c.port ?? c.host ?? ""}` : "";
        if (key === connectionKey) return;
        connectionKey = key;
        data = null;
        render();
        if (key && !$("panel-settings")?.hidden) load();       // vừa nối mạch khi đang ở tab Cài đặt
    });
}

async function load() {
    if (busy) return;
    busy = true;
    say(t("settings.board.loading"));
    try {
        data = await api.boardFiles();
        say("");
    } catch (error) {
        data = null;
        say(errorText(error), error?.code !== "not_connected");     // chưa nối mạch là bình thường, không tô đỏ
    } finally {
        busy = false;
        render();
    }
}

function render() {
    const usage = $("board-files-usage");
    const meter = $("board-files-meter");
    const source = $("board-files-source");
    const list = $("board-files-list");
    if (!list) return;
    updateUploadButton();
    if (!data) {
        if (usage) usage.textContent = "—";
        if (meter) meter.style.width = "0";
        if (source) source.textContent = t("settings.board.notLoaded");
        list.replaceChildren();
        return;
    }
    const pct = data.occupation ?? (data.total ? Math.round(data.used * 100 / data.total) : 0);
    if (usage) {
        usage.textContent = data.total
            ? fill(t("settings.board.usage"), { used: formatSize(data.used ?? 0), total: formatSize(data.total), pct })
            : "—";
    }
    if (meter) {
        meter.style.width = `${Math.min(100, Math.max(0, pct))}%`;
        meter.parentElement?.classList.toggle("is-high", pct >= HIGH_PCT);
    }
    if (source) {
        source.textContent = data.source === "sim" ? t("settings.board.sourceSim")
            : fill(t("settings.board.sourceBoard"), { host: data.source, n: data.files.length });
    }
    if (!data.files.length) {
        list.replaceChildren(el("li", "muted-text", t("settings.board.empty")));
        return;
    }
    list.replaceChildren(...data.files.map(fileRow));
}

function fileRow(file) {
    const li = el("li", "storage-file");
    li.append(el("span", "storage-file-name", file.name), el("span", "storage-meta", formatSize(file.size)));
    const actions = el("span", "board-file-actions");
    const download = el("a", "storage-download", t("settings.board.download"));
    download.href = api.boardFileUrl(file.name);
    download.download = file.name;
    actions.append(download);
    if (RUNNABLE.test(file.name)) {
        const run = el("button", "secondary-button", t("settings.board.run"));
        run.type = "button";
        run.addEventListener("click", () => runFile(file));
        actions.append(run);
    }
    const del = el("button", "secondary-button danger-button", t("settings.board.delete"));
    del.type = "button";
    del.addEventListener("click", () => removeFile(file));
    actions.append(del);
    li.append(actions);
    return li;
}

function updateUploadButton() {
    const btn = $("board-files-upload-btn");
    const picked = $("board-files-input")?.files?.[0];
    if (btn) btn.disabled = busy || !data || !picked;
    const label = $("board-files-picked");
    if (label) label.textContent = picked ? `${picked.name} · ${formatSize(picked.size)}` : t("settings.board.noFile");
}

function facts(name, size) {
    return [[t("settings.board.factName"), name], [t("settings.board.factSize"), formatSize(size)]];
}

async function upload() {
    const input = $("board-files-input");
    const file = input?.files?.[0];
    if (!file || busy) return;
    const exists = data?.files.some((f) => f.name === file.name);
    if (exists || isCritical(file.name)) {
        const ok = await askConfirm({
            title: t("settings.board.overwriteTitle"),
            text: isCritical(file.name) ? t("settings.board.critical") : t("settings.board.overwriteText"),
            facts: facts(file.name, file.size), confirm: t("settings.board.overwriteBtn"), icon: "💾"
        });
        if (!ok) return;
    }
    busy = true;
    updateUploadButton();
    say(fill(t("settings.board.uploading"), { name: file.name }));
    try {
        data = await api.boardFileUpload(file);
        say(fill(t("settings.board.uploaded"), { name: file.name }));
        input.value = "";
    } catch (error) {
        say(errorText(error), true);
    } finally {
        busy = false;
        render();
    }
}

async function removeFile(file) {
    if (busy) return;
    const ok = await askConfirm({
        title: t("settings.board.deleteTitle"),
        text: isCritical(file.name) ? t("settings.board.critical") : t("settings.board.deleteText"),
        facts: facts(file.name, file.size), confirm: t("settings.board.deleteBtn")
    });
    if (!ok) return;
    busy = true;
    try {
        data = await api.boardFileDelete(file.name);
        say(fill(t("settings.board.deleted"), { name: file.name }));
    } catch (error) {
        say(errorText(error), true);
    } finally {
        busy = false;
        render();
    }
}

async function runFile(file) {
    const ok = await askConfirm({
        title: t("settings.board.runTitle"), text: t("settings.board.runText"),
        facts: facts(file.name, file.size), confirm: t("settings.board.runBtn"), icon: "▶"
    });
    if (!ok) return;
    try {
        await api.command(`$LocalFS/Run=/${file.name}`);
        say(fill(t("settings.board.runSent"), { name: file.name }));
    } catch (error) {
        say(errorText(error), true);
    }
}
