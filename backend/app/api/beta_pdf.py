"""Tab Beta (in trang PDF & chỉnh font nét đơn): tải PDF, xem trang gốc, nạp 1 hoặc nhiều trang, chỉnh font tự tạo.

  POST /api/beta/pdf/upload                       tải PDF (một lần) -> {doc, name, pages, sizes}
  GET  /api/beta/pdf/schema                       khai báo tham số của tab Beta
  GET  /api/beta/pdf/{doc}/page/{n}/preview.png   ảnh trang gốc (để so sánh)
  POST /api/beta/pdf/import                       {doc, options} -> 202 {task, state}; theo dõi bằng GET /api/draw/tasks/{task}
  POST /api/beta/pdf/import-all                   {doc, options, machine, gcode, layout} -> 202 {task, state}
  GET  /api/beta/pdf/batch/{task}                 báo cáo xử lý hàng loạt của tác vụ
  GET  /api/beta/font                             trạng thái + dữ liệu trình chỉnh font nét đơn
  POST /api/beta/font/init                        khởi tạo tệp font từ vpype
  PUT  /api/beta/font/glyph/{code}                lưu một chữ cái ASCII 33..126
  POST /api/beta/font/glyph/{code}/reset          khôi phục một chữ cái về gốc
  PUT  /api/beta/font/mark/{name}                 lưu một dấu tiếng Việt
  POST /api/beta/font/mark/{name}/reset           khôi phục một dấu tiếng Việt về gốc
  POST /api/beta/font/preview                     dựng nét mẫu chữ (hỗ trợ nháp chưa lưu)
  GET  /api/beta/font/export                      tải tệp JSON font (chu-tay-vmu.json)
  POST /api/beta/font/import                      nhập tệp JSON font
Mọi route ở đây chỉ dành cho quản lý (mặc định của app/auth.py). Gỡ tính năng: xem docs/10_TAB_BETA_PDF.md mục "Cách gỡ".
"""
from __future__ import annotations

import re

from fastapi import APIRouter, Body, File, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from ..services.beta_pdf import customfont, options, service
from ..services.beta_pdf.reader import MAX_PDF_BYTES
from ..services.beta_pdf.store import PDFS, Stored
from ..services.drawing import DrawError
from ..services.drawing.tasks import JOBS
from ..services.machine import ServiceError

router = APIRouter(prefix="/api/beta")


def _wrap(fn, *args):
    try:
        return fn(*args)
    except DrawError as exc:
        raise ServiceError(exc.code, exc.message, exc.status) from exc


def _name(filename: str | None) -> str:
    base = re.split(r"[\\/]", filename or "")[-1].strip() or "trang.pdf"
    return base[:80]


class ImportRequest(BaseModel):
    doc: str
    options: dict = Field(default_factory=dict)


class BatchImportRequest(BaseModel):
    doc: str
    options: dict = Field(default_factory=dict)
    machine: dict = Field(default_factory=dict)
    gcode: dict = Field(default_factory=dict)
    layout: dict = Field(default_factory=dict)


class FontInitRequest(BaseModel):
    overwrite: bool = False


class FontPreviewRequest(BaseModel):
    text: str = ""
    draft_glyph: dict | None = None
    draft_mark: dict | None = None


@router.get("/pdf/schema")
def schema():
    return {"params": options.describe()}


@router.post("/pdf/upload", status_code=201)
def upload(file: UploadFile = File(...)):
    def run():
        data = file.file.read(MAX_PDF_BYTES + 1)
        info = service.page_info(data)                       # kiểm PDF hợp lệ, đếm trang
        token = PDFS.put(Stored(data, _name(file.filename), info["pages"]))
        return {"doc": token, "name": _name(file.filename), **info}
    return _wrap(run)


@router.get("/pdf/{doc}/page/{page}/preview.png")
def page_preview(doc: str, page: int, dpi: float = 80.0):
    def run():
        item = PDFS.get(doc)
        if not 1 <= page <= item.pages:
            raise DrawError("bad_param", f"Trang {page} không có (PDF có {item.pages} trang).")
        return Response(service.page_preview(item.data, page, max(20.0, min(dpi, 300.0))), media_type="image/png",
                        headers={"Cache-Control": "no-store"})
    return _wrap(run)


@router.post("/pdf/import", status_code=202)
def import_page(req: ImportRequest):
    def run():
        item = PDFS.get(req.doc)
        opts = options.parse(req.options)                    # lỗi tham số báo ngay, không đợi tác vụ
        if opts.page > item.pages:
            raise DrawError("bad_param", f"Trang {opts.page} không có (PDF có {item.pages} trang).")
        work = lambda ctx, token: service.import_page(item.data, item.name, req.options, token, ctx)
        return JOBS.submit(work).view()
    return _wrap(run)


@router.post("/pdf/import-all", status_code=202)
def import_all(req: BatchImportRequest):
    def run():
        item = PDFS.get(req.doc)
        options.parse(req.options)
        work = lambda ctx, token: service.import_all_pages(
            item.data, item.name, req.options, req.machine, req.gcode, req.layout, token, ctx
        )
        return JOBS.submit(work).view()
    return _wrap(run)


@router.get("/pdf/batch/{task}")
def batch_report(task: str):
    def run():
        report = service.get_batch_report(task)
        if report is None:
            raise DrawError("unknown_task", "Không có tác vụ này.", 404)
        return report
    return _wrap(run)


@router.get("/font")
def font_state():
    return _wrap(customfont.get_editor_state)


@router.post("/font/init")
def font_init(req: FontInitRequest = Body(default_factory=FontInitRequest)):
    return _wrap(customfont.init_font, req.overwrite)


@router.put("/font/glyph/{code}")
def font_update_glyph(code: int, payload: dict = Body(...)):
    return _wrap(customfont.update_glyph, code, payload)


@router.post("/font/glyph/{code}/reset")
def font_reset_glyph(code: int):
    return _wrap(customfont.reset_glyph, code)


@router.put("/font/mark/{name}")
def font_update_mark(name: str, payload: dict = Body(...)):
    return _wrap(customfont.update_mark, name, payload)


@router.post("/font/mark/{name}/reset")
def font_reset_mark(name: str):
    return _wrap(customfont.reset_mark, name)


@router.post("/font/preview")
def font_preview(req: FontPreviewRequest):
    return _wrap(customfont.preview_sample, req.text, req.draft_glyph, req.draft_mark)


@router.get("/font/export")
def font_export():
    def run():
        body = customfont.export_font_json()
        return Response(
            body,
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{customfont.DEFAULT_FONT_SLUG}.json"',
                "Cache-Control": "no-store",
            },
        )
    return _wrap(run)


@router.post("/font/import")
def font_import(file: UploadFile = File(...)):
    def run():
        data = file.file.read(customfont.MAX_IMPORT_BYTES + 1)
        return customfont.import_font(data)
    return _wrap(run)
