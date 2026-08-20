import React, { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { api, ApiRequestError } from "../services/api";
import { Badge, Card } from "../components/ui";
import type { VerificationResultOut } from "../types/api";

export default function Verify() {
  const [result, setResult] = useState<VerificationResultOut | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback(async (accepted: File[]) => {
    const file = accepted[0];
    if (!file) return;
    setFileName(file.name);
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.verifyUpload(file);
      setResult(res);
    } catch (e) {
      setError(e instanceof ApiRequestError ? e.message : "Verification failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    maxFiles: 1,
  });

  return (
    <div className="mx-auto max-w-2xl px-4 sm:px-6 py-14">
      <h1 className="text-2xl font-semibold text-ink-900 mb-1">Verify a signature</h1>
      <p className="text-ink-500 mb-8">
        Upload a signed PDF to check its cryptographic signature and integrity.
      </p>

      <Card
        {...getRootProps()}
        className={`p-10 text-center cursor-pointer border-2 border-dashed transition-colors ${
          isDragActive ? "border-brand-500 bg-brand-50" : "border-ink-300 hover:border-brand-500/60"
        }`}
      >
        <input {...getInputProps()} />
        <p className="text-ink-900 font-medium">
          {loading ? "Verifying…" : "Drop a signed PDF here, or click to browse"}
        </p>
      </Card>

      {error && (
        <div className="mt-4 rounded-lg border border-danger-500/30 bg-danger-50 px-4 py-3 text-sm text-danger-700">
          {error}
        </div>
      )}

      {result && (
        <Card className="mt-6 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-ink-900 text-sm truncate">{fileName}</h2>
            <Badge tone={result.overall_valid ? "success" : "danger"}>
              {result.overall_valid ? "Valid signature" : "Invalid or unsigned"}
            </Badge>
          </div>

          {!result.is_valid_pdf && (
            <p className="text-sm text-danger-700">{result.error || "This file is not a readable PDF."}</p>
          )}

          {result.is_valid_pdf && result.signature_count === 0 && (
            <p className="text-sm text-ink-500">This PDF does not contain a digital signature.</p>
          )}

          {result.signatures.map((sig, i) => (
            <div key={i} className="border-t border-ink-100 pt-4 mt-4 first:border-0 first:pt-0 first:mt-0">
              <div className="space-y-2 text-sm">
                <StatusLine
                  ok={sig.cryptographically_valid}
                  label="Cryptographic signature"
                  value={sig.cryptographically_valid ? "VALID" : "INVALID"}
                />
                <StatusLine
                  ok={sig.document_intact}
                  label="Document integrity"
                  value={sig.document_intact ? "UNCHANGED" : "MODIFIED"}
                />
                <div className="flex items-center justify-between">
                  <span className="text-ink-500">Certificate</span>
                  <Badge tone={sig.certificate_trusted ? "success" : "warning"}>
                    {sig.certificate_trusted ? "TRUSTED" : "UNTRUSTED"}
                  </Badge>
                </div>
              </div>

              <dl className="mt-3 grid grid-cols-2 gap-y-1.5 text-xs">
                <dt className="text-ink-500">Signer</dt>
                <dd className="text-ink-900 text-right truncate">
                  {sig.certificate_subject?.split(",")[0] || "Unknown"}
                </dd>
                <dt className="text-ink-500">Signing time</dt>
                <dd className="text-ink-900 text-right">
                  {sig.signer_reported_time ? new Date(sig.signer_reported_time).toLocaleString() : "—"}
                </dd>
              </dl>

              <p className="mt-3 text-xs text-ink-500 bg-ink-100 rounded-md px-3 py-2">{sig.trust_note}</p>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}

function StatusLine({ ok, label, value }: { ok: boolean; label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-ink-500">{label}</span>
      <span className={`font-semibold ${ok ? "text-ok-700" : "text-danger-700"}`}>{value}</span>
    </div>
  );
}
