from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from pydantic import BaseModel
from backend.repositories.doc_repo import (
    get_folders,
    get_documents,
    get_documents_count,
    get_docs_stats,
    create_folder,
    create_document,
    delete_document,
)

router = APIRouter(prefix="/documents")


class FolderCreate(BaseModel):
    name: str
    is_shared: bool = False


class DocumentCreate(BaseModel):
    name: str
    mime_type: str
    file_size: int
    file_url: str
    parent_document_id: Optional[str] = None
    uploaded_by: Optional[str] = None
    is_shared: bool = False


# ── Rutas literales PRIMERO (antes de /{id}) ──

@router.get("/stats")
def docs_stats():
    try:
        return get_docs_stats()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/folders")
def docs_folders():
    try:
        return get_folders() or []
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/folders")
def docs_create_folder(payload: FolderCreate):
    try:
        return create_folder(payload.name, payload.is_shared)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("")
def docs_list(
    folder_id: Optional[str] = Query(None),
    mime_type: Optional[str] = Query(None),
    is_shared: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    try:
        docs = get_documents(folder_id, mime_type, is_shared, search, page, page_size)
        total = get_documents_count(folder_id, mime_type, is_shared, search)
        return {
            "items": docs or [],
            "total": total["total"] if total else 0,
            "page": page,
            "page_size": page_size,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("")
def docs_create(payload: DocumentCreate):
    try:
        return create_document(
            payload.name, payload.mime_type, payload.file_size,
            payload.file_url, payload.parent_document_id,
            payload.uploaded_by, payload.is_shared
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── Rutas con parámetro DESPUÉS ──

@router.delete("/{id}")
def docs_delete(id: str):
    try:
        result = delete_document(id)
        if not result:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        return result
    except HTTPException as he:
        raise he
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))