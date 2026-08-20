import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, ApiRequestError } from "../services/api";
import { PdfSignaturePlacer } from "../components/PdfSignaturePlacer";
import { Button, Card, StatusBadge } from "../components/ui";
import type { DocumentOut } from "../types/api";
import type { NormalizedRect } from "../utils/coordinates";

export default function DocumentViewer() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [doc, setDoc] = useState<DocumentOut | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [placement, setPlacement] = useState<{ pageNumber: number; rect: NormalizedRect } | null>(
    null
  );

  const [signerName, setSignerName] = useState("");
  const [reason, setReason] = useState("Document approval");
  const [location, setLocation] = useState("India");

  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    api
      .getDocument(id)
      .then(setDoc)
      .catch((e) => setLoadError(e instanceof ApiRequestError ? e.message : "Failed to load document"));
  }, [id]);

  if (loadError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-14">
        <Card className="p-6 border-danger-500/30 bg-danger-50">
          <p className="text-danger-700 text-sm">{loadError}</p>
        </Card>
      </div>
    );
  }

  if (!doc || !id) {
    return <div className="mx-auto max-w-2xl px-4 py-14 text-ink-500">Loading document…</div>;
  }

  const canProceed = placement !== null && signerName.trim().length > 0;

  const handleConfirmPlacement = async () => {
    if (!placement || !signerName.trim()) return;
    setSaving(true);
    setSaveError(null);
    try {
      const field = await api.createSignatureField(id, {
        page_number: placement.pageNumber,
        norm_x: placement.rect.norm_x,
        norm_y: placement.rect.norm_y,
        norm_width: placement.rect.norm_width,
        norm_height: placement.rect.norm_height,
        signer_name: signerName.trim(),
        reason: reason.trim() || undefined,
        location: location.trim() || undefined,
      });
      navigate(`/documents/${id}/sign`, { state: { fieldId: field.id } });
    } catch (e) {
      setSaveError(e instanceof ApiRequestError ? e.message : "Could not save signature placement");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6 py-8">
      <div className="flex flex-col lg:flex-row gap-6">
        {/* Document + placement */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-lg font-semibold text-ink-900 truncate max-w-md">
                {doc.original_filename}
              </h1>
              <p className="text-xs text-ink-500 mt-0.5">
                {doc.page_count} page{doc.page_count !== 1 ? "s" : ""} · {(doc.file_size / 1024).toFixed(0)} KB
              </p>
            </div>
            <StatusBadge status={doc.status} />
          </div>

          <Card className="p-4">
            <PdfSignaturePlacer
              fileUrl={api.documentFileUrl(id)}
              pageCount={doc.page_count}
              onPlacementChange={setPlacement}
            />
          </Card>
        </div>

        {/* Signer info sidebar */}
        <div className="w-full lg:w-80 shrink-0">
          <Card className="p-5 sticky top-6">
            <h2 className="font-semibold text-ink-900 mb-1">Signer details</h2>
            <p className="text-xs text-ink-500 mb-4">
              This information appears in the visible signature and is embedded in the
              cryptographic signature.
            </p>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-ink-700 mb-1">
                  Signer name <span className="text-danger-500">*</span>
                </label>
                <input
                  className="w-full rounded-md border border-ink-300 px-3 py-2 text-sm focus:border-brand-500 outline-none"
                  placeholder="John Smith"
                  value={signerName}
                  onChange={(e) => setSignerName(e.target.value)}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-ink-700 mb-1">Reason</label>
                <input
                  className="w-full rounded-md border border-ink-300 px-3 py-2 text-sm focus:border-brand-500 outline-none"
                  placeholder="Document approval"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-ink-700 mb-1">Location</label>
                <input
                  className="w-full rounded-md border border-ink-300 px-3 py-2 text-sm focus:border-brand-500 outline-none"
                  placeholder="India"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                />
              </div>
            </div>

            <div className="mt-5 rounded-md bg-ink-100 px-3 py-2 text-xs text-ink-700">
              {placement
                ? `Signature placed on page ${placement.pageNumber + 1}.`
                : "Drag a box on the document to place the signature."}
            </div>

            {saveError && (
              <div className="mt-3 rounded-md bg-danger-50 px-3 py-2 text-xs text-danger-700">
                {saveError}
              </div>
            )}

            <Button
              variant="primary"
              className="w-full mt-4"
              disabled={!canProceed || saving}
              onClick={handleConfirmPlacement}
            >
              {saving ? "Saving…" : "Continue to sign"}
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}
