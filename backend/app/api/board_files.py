"""API bộ nhớ tệp của mạch (services/board_files.py). Chỉ quản lý (không có trong GUEST_ROUTES).
Chạy tệp không có route riêng: giao diện gửi `$LocalFS/Run=/<tệp>` qua POST /api/command (giữ khóa chuyển động)."""
from __future__ import annotations

from fastapi import APIRouter, File, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response

from ..services import board_files
from ..services.machine import ServiceError, machine

router = APIRouter(prefix="/api")


def _wrap(fn, *args):
    try:
        return fn(*args)
    except board_files.BoardFilesError as exc:
        raise ServiceError(exc.code, exc.message, exc.status) from exc


@router.get("/board/files")
def board_files_list():
    return _wrap(board_files.list_files, machine)


@router.get("/board/files/{name}")
def board_file_download(name: str):
    data = _wrap(board_files.read_file, machine, name)
    safe = board_files.check_name(name)
    return Response(data, media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{safe}"'})


@router.post("/board/files")
async def board_file_upload(file: UploadFile = File(...)):
    data = await file.read(board_files.MAX_UPLOAD_BYTES + 1)
    # gửi lên mạch mất tới UPLOAD_TIMEOUT_S: chạy ở luồng phụ để luồng SSE / API khác không bị chặn
    return await run_in_threadpool(_wrap, board_files.write_file, machine, file.filename or "", data)


@router.delete("/board/files/{name}")
def board_file_delete(name: str):
    return _wrap(board_files.delete_file, machine, name)
