from __future__ import annotations

import base64

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from backend.models.pdf import FillFormRequest, FillRequest, FillResponse
from backend.routes.internal_pdf import PdfService
from backend.settings import get_settings

router = APIRouter(tags=["pdf"])


@router.post("/pdf/fill", response_model=FillResponse)
def fill(request: Request, req: FillRequest) -> FillResponse:
    try:
        original_bytes = base64.b64decode(req.file_base64)
        service = PdfService(get_settings())
        file_id = service.fill_and_save(original_bytes, req.fields)
        return FillResponse(file_id=file_id, download_url=f"/api/pdf/download/{file_id}")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"PDF fill failed: {exc} (request_id={getattr(request.state, 'request_id', None)})",
        ) from exc


@router.get("/pdf/download/{file_id}")
def download(request: Request, file_id: str) -> Response:
    try:
        if not file_id.replace("-", "").replace("_", "").isalnum():
            raise HTTPException(status_code=400, detail="Invalid file id")
        data = PdfService(get_settings()).download_bytes(file_id)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={file_id}.pdf"},
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"Download failed: {exc} (request_id={getattr(request.state, 'request_id', None)})",
        ) from exc


@router.post("/pdf/fill-form")
def fill_form(request: Request, req: FillFormRequest) -> Response:
    try:
        original_bytes = base64.b64decode(req.file_base64)
        filled = PdfService.fill_pdf(original_bytes, req.fields)
        return Response(
            content=filled,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=filled.pdf"},
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"PDF fill-form failed: {exc} (request_id={getattr(request.state, 'request_id', None)})",
        ) from exc
