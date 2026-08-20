import React, { useCallback, useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";
import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { pixelRectToNormalized, type NormalizedRect } from "../utils/coordinates";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl;

interface PdfSignaturePlacerProps {
  fileUrl: string;
  pageCount: number;
  /** Called whenever the user finishes drawing/resizing/moving the box. */
  onPlacementChange: (placement: { pageNumber: number; rect: NormalizedRect } | null) => void;
  initialPageNumber?: number;
}

const MIN_BOX_PX = 40;

export function PdfSignaturePlacer({
  fileUrl,
  pageCount,
  onPlacementChange,
  initialPageNumber = 0,
}: PdfSignaturePlacerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const pdfDocRef = useRef<pdfjsLib.PDFDocumentProxy | null>(null);

  const [pageNumber, setPageNumber] = useState(initialPageNumber);
  const [zoom, setZoom] = useState(1.1);
  const [renderedSize, setRenderedSize] = useState({ width: 0, height: 0 });
  const [rect, setRect] = useState<{ x: number; y: number; width: number; height: number } | null>(
    null
  );
  const [dragState, setDragState] = useState<{
    startX: number;
    startY: number;
    mode: "draw" | "move";
    origRect?: { x: number; y: number; width: number; height: number };
  } | null>(null);
  const [loading, setLoading] = useState(true);

  // Load the PDF document once.
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    pdfjsLib.getDocument(fileUrl).promise.then((doc) => {
      if (cancelled) return;
      pdfDocRef.current = doc;
      setLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, [fileUrl]);

  // Render the current page whenever page/zoom changes.
  useEffect(() => {
    let cancelled = false;
    async function render() {
      const doc = pdfDocRef.current;
      if (!doc) return;
      const page = await doc.getPage(pageNumber + 1);
      const viewport = page.getViewport({ scale: zoom });
      const canvas = canvasRef.current;
      if (!canvas || cancelled) return;
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      const ctx = canvas.getContext("2d")!;
      await page.render({ canvasContext: ctx, viewport }).promise;
      if (cancelled) return;
      setRenderedSize({ width: viewport.width, height: viewport.height });
    }
    render();
    return () => {
      cancelled = true;
    };
  }, [pageNumber, zoom, loading]);

  // Clear the placement box when switching pages (a field belongs to one page).
  useEffect(() => {
    setRect(null);
    onPlacementChange(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pageNumber]);

  const getRelativePoint = useCallback((e: React.PointerEvent) => {
    const bounds = containerRef.current!.getBoundingClientRect();
    return { x: e.clientX - bounds.left, y: e.clientY - bounds.top };
  }, []);

  const handlePointerDown = (e: React.PointerEvent) => {
    const point = getRelativePoint(e);
    // If clicking inside an existing box, move it; otherwise start drawing a new one.
    if (
      rect &&
      point.x >= rect.x &&
      point.x <= rect.x + rect.width &&
      point.y >= rect.y &&
      point.y <= rect.y + rect.height
    ) {
      setDragState({ startX: point.x, startY: point.y, mode: "move", origRect: rect });
    } else {
      setDragState({ startX: point.x, startY: point.y, mode: "draw" });
      setRect({ x: point.x, y: point.y, width: 0, height: 0 });
    }
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    if (!dragState) return;
    const point = getRelativePoint(e);
    if (dragState.mode === "draw") {
      const x = Math.min(dragState.startX, point.x);
      const y = Math.min(dragState.startY, point.y);
      const width = Math.abs(point.x - dragState.startX);
      const height = Math.abs(point.y - dragState.startY);
      setRect({ x, y, width, height });
    } else if (dragState.mode === "move" && dragState.origRect) {
      const dx = point.x - dragState.startX;
      const dy = point.y - dragState.startY;
      const maxX = renderedSize.width - dragState.origRect.width;
      const maxY = renderedSize.height - dragState.origRect.height;
      setRect({
        ...dragState.origRect,
        x: Math.min(Math.max(0, dragState.origRect.x + dx), Math.max(0, maxX)),
        y: Math.min(Math.max(0, dragState.origRect.y + dy), Math.max(0, maxY)),
      });
    }
  };

  const finishDrag = () => {
    setDragState(null);
    setRect((current) => {
      if (!current) return current;
      // Enforce a sane minimum size so tiny/accidental clicks don't register.
      if (current.width < MIN_BOX_PX || current.height < MIN_BOX_PX) {
        const normalized = { x: current.x, y: current.y, width: MIN_BOX_PX * 2.2, height: MIN_BOX_PX };
        emitPlacement(normalized);
        return normalized;
      }
      emitPlacement(current);
      return current;
    });
  };

  const emitPlacement = (r: { x: number; y: number; width: number; height: number }) => {
    if (!renderedSize.width || !renderedSize.height) return;
    const norm = pixelRectToNormalized(r, renderedSize.width, renderedSize.height);
    onPlacementChange({ pageNumber, rect: norm });
  };

  const clearBox = () => {
    setRect(null);
    onPlacementChange(null);
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-2 text-sm">
          <button
            className="rounded-md border border-ink-300 px-2 py-1 hover:bg-ink-100 disabled:opacity-40"
            disabled={pageNumber === 0}
            onClick={() => setPageNumber((p) => Math.max(0, p - 1))}
          >
            ← Prev
          </button>
          <span className="text-ink-700 tabular-nums">
            Page {pageNumber + 1} / {pageCount}
          </span>
          <button
            className="rounded-md border border-ink-300 px-2 py-1 hover:bg-ink-100 disabled:opacity-40"
            disabled={pageNumber >= pageCount - 1}
            onClick={() => setPageNumber((p) => Math.min(pageCount - 1, p + 1))}
          >
            Next →
          </button>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <button
            className="rounded-md border border-ink-300 px-2 py-1 hover:bg-ink-100"
            onClick={() => setZoom((z) => Math.max(0.5, z - 0.15))}
          >
            −
          </button>
          <span className="w-12 text-center text-ink-700 tabular-nums">{Math.round(zoom * 100)}%</span>
          <button
            className="rounded-md border border-ink-300 px-2 py-1 hover:bg-ink-100"
            onClick={() => setZoom((z) => Math.min(2.5, z + 0.15))}
          >
            +
          </button>
          <button className="rounded-md border border-ink-300 px-2 py-1 hover:bg-ink-100" onClick={() => setZoom(1.1)}>
            Fit
          </button>
          {rect && (
            <button
              className="rounded-md border border-danger-500/40 text-danger-700 px-2 py-1 hover:bg-danger-50"
              onClick={clearBox}
            >
              Clear box
            </button>
          )}
        </div>
      </div>

      <div className="overflow-auto rounded-lg border border-ink-300 bg-ink-100/60 p-4">
        <div
          ref={containerRef}
          className="relative mx-auto touch-none select-none"
          style={{ width: renderedSize.width || undefined }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={finishDrag}
          onPointerLeave={() => dragState && finishDrag()}
        >
          <canvas ref={canvasRef} className="block shadow-md rounded-sm bg-white" />
          {loading && (
            <div className="absolute inset-0 flex items-center justify-center text-ink-500 text-sm">
              Loading document…
            </div>
          )}
          {rect && (
            <div
              className="absolute cursor-move rounded border-2 border-brand-600 bg-brand-500/10"
              style={{ left: rect.x, top: rect.y, width: rect.width, height: rect.height }}
            >
              <div className="absolute -top-6 left-0 rounded bg-brand-600 px-1.5 py-0.5 text-[11px] font-medium text-white whitespace-nowrap">
                Signature will appear here
              </div>
              <div className="absolute bottom-1 right-2 h-3 w-3 rounded-sm border border-white bg-brand-600" />
            </div>
          )}
        </div>
      </div>
      <p className="text-xs text-ink-500">
        Click and drag on the page to place the signature box. Drag an existing box to move it.
      </p>
    </div>
  );
}
