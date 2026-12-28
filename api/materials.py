"""F2 · Upload course materials: PDFs, text notes, pasted text, photos.

PDF text comes from pypdf. Photos are stored, but reading them needs Azure
AI Document Intelligence, which isn't connected yet, so they're marked
needs_ocr. Files are kept under the data directory (Blob Storage later).
"""
import io
import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import DATA_DIR, get_session
from models import Material, User
from sample_materials import SAMPLE_PAGES, SAMPLE_TITLE

router = APIRouter(prefix="/api", tags=["materials"])

MAX_BYTES = 20 * 1024 * 1024
TEXT_EXT = {".txt", ".md"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".heic", ".webp"}


def material_out(m: Material) -> dict:
    return {
        "id": m.id,
        "filename": m.filename,
        "kind": m.kind,
        "status": m.status,
        "page_count": m.page_count,
        "created_at": m.created_at,
    }


def material_pages(m: Material) -> list[str]:
    return json.loads(m.pages_json or "[]")


def course_pages(session: Session, course_id: int):
    """All readable pages for a course as (material_id, page_number, text)."""
    out = []
    mats = session.exec(select(Material).where(Material.course_id == course_id).order_by(Material.id)).all()
    for m in mats:
        for i, text in enumerate(material_pages(m), start=1):
            if text.strip():
                out.append((m.id, i, text))
    return out


def _pdf_pages(data: bytes) -> list[str]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        return [(page.extract_text() or "") for page in reader.pages]
    except Exception:
        raise HTTPException(422, "That PDF couldn't be read. Try exporting it again, or upload the text instead.")


def _text_pages(data: bytes) -> list[str]:
    text = data.decode("utf-8", errors="replace")
    pages = text.split("\f")
    return [p for p in pages if p.strip()] or [text]


def _save(course_id: int, filename: str, data: bytes) -> str:
    folder = DATA_DIR / "uploads" / str(course_id)
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch for ch in Path(filename).name if ch.isalnum() or ch in "._- ")[:80] or "file"
    path = folder / f"{uuid.uuid4().hex[:10]}_{safe}"
    path.write_bytes(data)
    return str(path)


def _add(session: Session, course_id: int, filename: str, kind: str, pages: list[str], stored_path: str = "") -> Material:
    has_text = any(p.strip() for p in pages)
    status = "needs_ocr" if kind == "image" else ("ready" if has_text else "empty")
    m = Material(
        course_id=course_id,
        filename=filename,
        kind=kind,
        status=status,
        stored_path=stored_path,
        pages_json=json.dumps(pages),
        page_count=len(pages),
    )
    session.add(m)
    session.commit()
    session.refresh(m)
    return m


@router.get("/courses/{course_id}/materials")
def list_materials(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    get_owned_course(course_id, user, session)
    mats = session.exec(select(Material).where(Material.course_id == course_id).order_by(Material.id)).all()
    return [material_out(m) for m in mats]


@router.post("/courses/{course_id}/materials")
async def upload_materials(
    course_id: int,
    files: list[UploadFile] = File(...),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    get_owned_course(course_id, user, session)
    added = []
    for f in files:
        data = await f.read()
        name = f.filename or "upload"
        ext = Path(name).suffix.lower()
        if len(data) > MAX_BYTES:
            raise HTTPException(413, f"{name} is larger than 20 MB.")
        if ext == ".pdf":
            pages, kind = _pdf_pages(data), "pdf"
        elif ext in TEXT_EXT:
            pages, kind = _text_pages(data), "text"
        elif ext in IMAGE_EXT:
            pages, kind = [], "image"
        else:
            raise HTTPException(415, f"{name}: upload PDF, text (.txt, .md) or photo files.")
        added.append(material_out(_add(session, course_id, name, kind, pages, _save(course_id, name, data))))
    return added


class PastedText(BaseModel):
    title: str = PField(default="Pasted notes", max_length=120)
    text: str = PField(min_length=20, max_length=200_000)


@router.post("/courses/{course_id}/materials/text")
def paste_text(course_id: int, body: PastedText, user: User = Depends(current_user), session: Session = Depends(get_session)):
    get_owned_course(course_id, user, session)
    return material_out(_add(session, course_id, body.title.strip() or "Pasted notes", "paste", _text_pages(body.text.encode())))


@router.post("/courses/{course_id}/materials/sample")
def add_sample(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    get_owned_course(course_id, user, session)
    return material_out(_add(session, course_id, SAMPLE_TITLE, "sample", SAMPLE_PAGES))


@router.delete("/materials/{material_id}")
def delete_material(material_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    m = session.get(Material, material_id)
    if not m:
        raise HTTPException(404, "File not found.")
    get_owned_course(m.course_id, user, session)
    if m.stored_path:
        Path(m.stored_path).unlink(missing_ok=True)
    session.delete(m)
    session.commit()
    return {"ok": True}
