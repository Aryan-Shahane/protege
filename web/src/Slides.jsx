// Your original slides, while you learn: one page at a time, the real PDF
// page when there is one, otherwise the page's text laid out like a slide.
import { useEffect, useRef, useState } from "react";
import * as pdfjs from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { api, apiBytes } from "./api.js";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

const docs = new Map(); // material id -> Promise<PDFDocumentProxy>
function loadPdf(id) {
  if (!docs.has(id)) {
    const p = apiBytes(`/materials/${id}/file`).then((buf) => pdfjs.getDocument({ data: buf }).promise);
    p.catch(() => docs.delete(id));
    docs.set(id, p);
  }
  return docs.get(id);
}

function PdfPage({ materialId, page, width, onError }) {
  const canvas = useRef(null);
  useEffect(() => {
    let task;
    let cancelled = false;
    loadPdf(materialId)
      .then((doc) => doc.getPage(Math.min(page, doc.numPages)))
      .then((pg) => {
        if (cancelled || !canvas.current) return;
        const ratio = window.devicePixelRatio || 1;
        const base = pg.getViewport({ scale: 1 });
        const vp = pg.getViewport({ scale: (width / base.width) * ratio });
        const c = canvas.current;
        c.width = vp.width;
        c.height = vp.height;
        c.style.width = `${width}px`;
        c.style.height = `${vp.height / ratio}px`;
        task = pg.render({ canvasContext: c.getContext("2d"), viewport: vp });
        return task.promise;
      })
      .catch((e) => {
        if (!cancelled && e?.name !== "RenderingCancelledException") onError?.(e);
      });
    return () => {
      cancelled = true;
      task?.cancel();
    };
  }, [materialId, page, width]);
  return <canvas ref={canvas} className="slide-canvas" aria-label={`Page ${page} of your slides`} />;
}

function TextPage({ materialId, page }) {
  const [data, setData] = useState(null);
  useEffect(() => {
    setData(null);
    api(`/materials/${materialId}/pages/${page}`).then(setData).catch(() => setData({ text: "" }));
  }, [materialId, page]);
  if (!data) return <div className="slide-text muted">Loading…</div>;
  const lines = data.text.split("\n").map((l) => l.trim()).filter(Boolean);
  const [title, ...rest] = lines;
  return (
    <div className="slide-text">
      <p className="slide-text-title">{title || "Empty page"}</p>
      {rest.slice(0, 14).map((l, i) => <p key={i}>{l}</p>)}
    </div>
  );
}

/** One page of a material: the original PDF page if there is one, otherwise its text. */
export function SlidePage({ material, page, width = 520, text = false }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [material?.id]);
  if (!material) return null;
  if (material.has_file && !text && !failed) return <PdfPage materialId={material.id} page={page} width={width} onError={() => setFailed(true)} />;
  return <TextPage materialId={material.id} page={page} />;
}

/** Load the course's slide files once. */
export function useSlideFiles(courseId) {
  const [files, setFiles] = useState(null);
  useEffect(() => {
    api(`/courses/${courseId}/materials`)
      .then((all) => setFiles(all.filter((m) => m.role !== "exam" && m.page_count > 0)))
      .catch(() => setFiles([]));
  }, [courseId]);
  return files;
}

/** A side panel with your slides: pick a file, flip pages. */
export function SlideViewer({ courseId, start, onClose, files: given }) {
  const loaded = useSlideFiles(courseId);
  const files = given || loaded;
  const [materialId, setMaterialId] = useState(start?.materialId || null);
  const [page, setPage] = useState(start?.page || 1);
  const [text, setText] = useState(false);
  const body = useRef(null);
  const [width, setWidth] = useState(480);

  useEffect(() => {
    if (start?.materialId) setMaterialId(start.materialId);
    if (start?.page) setPage(start.page);
  }, [start?.materialId, start?.page]);
  useEffect(() => {
    if (files?.length && !files.some((f) => f.id === materialId)) setMaterialId(files[0].id);
  }, [files]);
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
      if (e.target.closest?.("textarea, input, select")) return;
      if (e.key === "ArrowRight") setPage((p) => p + 1);
      if (e.key === "ArrowLeft") setPage((p) => Math.max(1, p - 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  useEffect(() => {
    const el = body.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setWidth(Math.max(240, el.clientWidth - 40)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const material = files?.find((f) => f.id === materialId);
  const count = material?.page_count || 1;
  const p = Math.min(Math.max(1, page), count);

  return (
    <aside className="slide-drawer" role="dialog" aria-label="Your slides">
      <div className="slide-drawer-head">
        <span className="mono">{material?.role === "exam" ? "Your past exam" : "Your slides"}</span>
        <button className="btn-link" onClick={onClose} aria-label="Close slides">Close ✕</button>
      </div>
      {files && files.length === 0 ? (
        <p className="muted" style={{ padding: 20 }}>No slides uploaded for this course yet.</p>
      ) : (
        <>
          <div className="slide-drawer-bar">
            <select className="input" value={materialId || ""} onChange={(e) => { setMaterialId(Number(e.target.value)); setPage(1); }} aria-label="File">
              {(files || []).map((f) => <option key={f.id} value={f.id}>{f.filename}</option>)}
            </select>
            {material?.has_file && (
              <div className="seg" role="group" aria-label="View">
                <button className={!text ? "on" : ""} onClick={() => setText(false)}>Original</button>
                <button className={text ? "on" : ""} onClick={() => setText(true)}>Text</button>
              </div>
            )}
          </div>
          <div className="slide-drawer-body" ref={body}>
            {material && <SlidePage material={material} page={p} width={width} text={text} />}
          </div>
          <div className="slide-drawer-nav">
            <button className="btn btn-ghost" onClick={() => setPage(p - 1)} disabled={p <= 1}>← Prev</button>
            <span className="mono">p. {p} of {count}</span>
            <button className="btn btn-ghost" onClick={() => setPage(p + 1)} disabled={p >= count}>Next →</button>
          </div>
          {start?.page && (start.materialId === materialId) && start.page !== p && (
            <button className="btn-link slide-back" onClick={() => setPage(start.page)}>Back to p. {start.page}, where this concept is</button>
          )}
        </>
      )}
    </aside>
  );
}
