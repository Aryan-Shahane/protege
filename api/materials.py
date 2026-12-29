"""F2 · Upload course materials: PDFs, text notes, pasted text, photos.

PDF text comes from pypdf. Photos are stored, but reading them needs Azure
AI Document Intelligence, which isn't connected yet, so they're marked
needs_ocr. Files are kept under the data directory (Blob Storage later).
"""
import io
import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from auth import current_user
from courses import get_owned_course
from db import DATA_DIR, get_session
from models import Material, PastQuestion, User
from sample_materials import SAMPLE_PAGES, SAMPLE_TITLE

router = APIRouter(prefix="/api", tags=["materials"])

MAX_BYTES = 20 * 1024 * 1024
TEXT_EXT = {".txt", ".md"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".heic", ".webp"}


def material_out(m: Material, session: Session | None = None) -> dict:
    out = {
        "id": m.id,
        "filename": m.filename,
        "kind": m.kind,
        "role": m.role,
        "status": m.status,
        "page_count": m.page_count,
        "has_file": m.kind == "pdf" and bool(m.stored_path) and Path(m.stored_path).exists(),
        "created_at": m.created_at,
    }
    if session is not None and m.role == "exam":
        out["question_count"] = len(session.exec(select(PastQuestion.id).where(PastQuestion.material_id == m.id)).all())
    return out


def material_pages(m: Material) -> list[str]:
    return json.loads(m.pages_json or "[]")


def course_pages(session: Session, course_id: int):
    """All readable slide and note pages for a course as (material_id,
    page_number, text). Past exams are left out: their questions aren't
    concepts and shouldn't be quoted as "your slides"."""
    out = []
    mats = session.exec(select(Material).where(Material.course_id == course_id, Material.role != "exam").order_by(Material.id)).all()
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


def _add(session: Session, course_id: int, filename: str, kind: str, pages: list[str], stored_path: str = "", role: str = "slides") -> Material:
    has_text = any(p.strip() for p in pages)
    status = "needs_ocr" if kind == "image" else ("ready" if has_text else "empty")
    m = Material(
        course_id=course_id,
        filename=filename,
        kind=kind,
        status=status,
        stored_path=stored_path,
        role=role,
        pages_json=json.dumps(pages),
        page_count=len(pages),
    )
    session.add(m)
    session.commit()
    session.refresh(m)
    if role == "exam":
        from pasttests import index_material

        index_material(session, m)
    return m


@router.get("/courses/{course_id}/materials")
def list_materials(course_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    get_owned_course(course_id, user, session)
    mats = session.exec(select(Material).where(Material.course_id == course_id).order_by(Material.id)).all()
    return [material_out(m, session) for m in mats]


@router.post("/courses/{course_id}/materials")
async def upload_materials(
    course_id: int,
    files: list[UploadFile] = File(...),
    role: str = Form("slides"),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    get_owned_course(course_id, user, session)
    if role not in ("slides", "exam"):
        raise HTTPException(422, "Role must be slides or exam.")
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
        added.append(material_out(_add(session, course_id, name, kind, pages, _save(course_id, name, data), role), session))
    return added


class PastedText(BaseModel):
    title: str = PField(default="Pasted notes", max_length=120)
    text: str = PField(min_length=20, max_length=200_000)
    role: str = PField(default="slides", pattern="^(slides|exam)$")


@router.post("/courses/{course_id}/materials/text")
def paste_text(course_id: int, body: PastedText, user: User = Depends(current_user), session: Session = Depends(get_session)):
    get_owned_course(course_id, user, session)
    return material_out(_add(session, course_id, body.title.strip() or "Pasted notes", "paste", _text_pages(body.text.encode()), role=body.role), session)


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
    for q in session.exec(select(PastQuestion).where(PastQuestion.material_id == m.id)).all():
        session.delete(q)
    session.delete(m)
    session.commit()
    return {"ok": True}


# ------------------------------------------------------------------ the original slides

def _owned_material(material_id: int, user: User, session: Session) -> Material:
    m = session.get(Material, material_id)
    if not m:
        raise HTTPException(404, "File not found.")
    get_owned_course(m.course_id, user, session)
    return m


@router.get("/materials/{material_id}/file")
def material_file(material_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """The original PDF, for the slide viewer. Only PDFs are served, always as
    application/pdf, so an upload can't be served back as a web page."""
    m = _owned_material(material_id, user, session)
    if m.kind != "pdf" or not m.stored_path or not Path(m.stored_path).exists():
        raise HTTPException(404, "There's no original file for this one. Showing its text instead.")
    return FileResponse(m.stored_path, media_type="application/pdf", headers={"Cache-Control": "private, max-age=600", "X-Content-Type-Options": "nosniff"})


@router.get("/materials/{material_id}/pages/{page}")
def material_page(material_id: int, page: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """One page's text, for materials with no original file (notes, pasted
    text, the sample) and as a text view of any slide."""
    m = _owned_material(material_id, user, session)
    pages = material_pages(m)
    if not pages:
        raise HTTPException(404, "This file has no readable pages.")
    page = min(max(1, page), len(pages))
    return {**material_out(m), "page": page, "text": pages[page - 1]}
