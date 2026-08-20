import React, { useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { api, ApiRequestError } from "../services/api";
import { Button, Card } from "../components/ui";
import type { DocumentOut, SignatureFieldOut } from "../types/api";

export default function SignConfirm() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const fieldId: string | undefined = (location.state as any)?.fieldId;

  const [doc, setDoc] = useState<DocumentOut | null>(null);
  const [fields, setFields] = useState<SignatureFieldOut[]>([]);
  const [signing, setSigning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    api.getDocument(id).then(setDoc);
    api.listSignatureFields(id).then(setFields);
  }, [id]);

  const field = fields.find((f) => f.id === fieldId) ?? fields[fields.length - 1];

  const handleSign = async () => {
    if (!id || !field) return;
    setSigning(true);
    setError(null);
    try {
      await api.signDocument(id, field.id);
      navigate(`/documents/${id}/result`);
    } catch (e) {
      setError(e instanceof ApiRequestError ? e.message : "Signing failed. Please try again.");
    } finally {
      setSigning(false);
    }
  };

  if (!doc || !field) {
    return <div className="mx-auto max-w-xl px-4 py-14 text-ink-500">Loading…</div>;
  }

  return (
    <div className="mx-auto max-w-xl px-4 sm:px-6 py-14">
      <h1 className="text-2xl font-semibold text-ink-900 mb-1">Confirm and sign</h1>
      <p className="text-ink-500 mb-6">
        Review the details below. Signing applies a real cryptographic signature and cannot be
        undone on this document.
      </p>

      <Card className="p-5 divide-y divide-ink-100">
        <Row label="Document" value={doc.original_filename} />
        <Row label="Signer" value={field.signer_name} />
        <Row label="Reason" value={field.reason || "—"} />
        <Row label="Location" value={field.location || "—"} />
        <Row label="Page" value={`${field.page_number + 1} of ${doc.page_count}`} />
      </Card>

      <Card className="mt-4 p-4 bg-warn-50/60 border-warn-500/20">
        <p className="text-xs text-ink-700">
          This document will be signed using the local <strong>development</strong> certificate.
          The result will be cryptographically valid but not publicly trusted — see the result
          page for details.
        </p>
      </Card>

      {error && (
        <div className="mt-4 rounded-lg border border-danger-500/30 bg-danger-50 px-4 py-3 text-sm text-danger-700">
          {error}
        </div>
      )}

      <div className="mt-6 flex items-center gap-3">
        <Button variant="secondary" onClick={() => navigate(`/documents/${id}`)} disabled={signing}>
          Back
        </Button>
        <Button variant="primary" className="flex-1" onClick={handleSign} disabled={signing}>
          {signing ? "Signing document…" : "Sign document"}
        </Button>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-2.5 text-sm first:pt-0 last:pb-0">
      <span className="text-ink-500">{label}</span>
      <span className="text-ink-900 font-medium text-right truncate max-w-[60%]">{value}</span>
    </div>
  );
}
