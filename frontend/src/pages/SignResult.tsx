import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiRequestError } from "../services/api";
import { Badge, Button, Card } from "../components/ui";
import type { DocumentOut, ShareLinkOut, VerificationResultOut } from "../types/api";

export default function SignResult() {
  const { id } = useParams<{ id: string }>();
  const [doc, setDoc] = useState<DocumentOut | null>(null);
  const [verification, setVerification] = useState<VerificationResultOut | null>(null);
  const [share, setShare] = useState<ShareLinkOut | null>(null);
  const [shareError, setShareError] = useState<string | null>(null);
  const [sharing, setSharing] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!id) return;
    api.getDocument(id).then(setDoc);
    api.verifyById(id).then(setVerification).catch(() => {});
  }, [id]);

  if (!doc || !id) {
    return <div className="mx-auto max-w-xl px-4 py-14 text-ink-500">Loading…</div>;
  }

  const sig = verification?.signatures?.[0];

  const handleShare = async () => {
    setSharing(true);
    setShareError(null);
    try {
      const link = await api.createShareLink(id);
      setShare(link);
    } catch (e) {
      setShareError(e instanceof ApiRequestError ? e.message : "Could not create share link");
    } finally {
      setSharing(false);
    }
  };

  const copyLink = async () => {
    if (!share) return;
    await navigator.clipboard.writeText(window.location.origin.replace(/:\d+$/, ":5173") + `/shared/${share.token}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const shareUrl = share ? `${window.location.origin}/shared/${share.token}` : "";
  const mailHref = share
    ? `mailto:?subject=${encodeURIComponent(`Signed document: ${doc.original_filename}`)}&body=${encodeURIComponent(
        `Here is the signed document: ${shareUrl}`
      )}`
    : "#";
  const whatsappHref = share
    ? `https://wa.me/?text=${encodeURIComponent(`Signed document: ${shareUrl}`)}`
    : "#";

  return (
    <div className="mx-auto max-w-2xl px-4 sm:px-6 py-14">
      <div className="text-center mb-8">
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-ok-50 text-ok-700">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
            <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
        <h1 className="text-2xl font-semibold text-ink-900">Document signed</h1>
        <p className="text-ink-500 mt-1">{doc.original_filename}</p>
      </div>

      <Card className="p-5">
        <h2 className="font-semibold text-ink-900 mb-3 text-sm">Signature status</h2>
        <div className="space-y-2.5 text-sm">
          <StatusRow
            ok={!!sig?.cryptographically_valid}
            label="Cryptographic signature"
            value={sig?.cryptographically_valid ? "Valid" : "Checking…"}
          />
          <StatusRow
            ok={!!sig?.document_intact}
            label="Document integrity"
            value={sig?.document_intact ? "Unchanged" : "Checking…"}
          />
          <div className="flex items-center justify-between">
            <span className="text-ink-500">Certificate</span>
            <Badge tone={sig?.certificate_trusted ? "success" : "warning"}>
              {sig?.certificate_trusted ? "Trusted" : "Untrusted (development)"}
            </Badge>
          </div>
        </div>

        {sig && !sig.certificate_trusted && (
          <div className="mt-4 rounded-md bg-warn-50 px-3 py-2.5 text-xs text-ink-700">
            ⚠ This certificate is a local development certificate and is not publicly trusted.
            {" "}{sig.trust_note}
          </div>
        )}

        <dl className="mt-4 pt-4 border-t border-ink-100 grid grid-cols-2 gap-y-2 text-xs">
          <dt className="text-ink-500">Signer</dt>
          <dd className="text-ink-900 text-right">{sig?.certificate_subject?.split(",")[0] || "—"}</dd>
          <dt className="text-ink-500">Signing time</dt>
          <dd className="text-ink-900 text-right">
            {doc.signed_at ? new Date(doc.signed_at).toLocaleString() : "—"}
          </dd>
        </dl>
      </Card>

      <div className="mt-4 flex items-center gap-3">
        <a href={api.downloadUrl(id)} className="flex-1">
          <Button variant="primary" className="w-full">
            Download signed PDF
          </Button>
        </a>
        <Link to="/verify" className="flex-1">
          <Button variant="secondary" className="w-full">
            Verify again
          </Button>
        </Link>
      </div>

      <Card className="mt-4 p-5">
        <h2 className="font-semibold text-ink-900 mb-3 text-sm">Share</h2>
        {!share ? (
          <Button variant="secondary" onClick={handleShare} disabled={sharing}>
            {sharing ? "Creating link…" : "Create secure share link"}
          </Button>
        ) : (
          <div>
            <div className="flex items-center gap-2">
              <input
                readOnly
                value={shareUrl}
                className="flex-1 rounded-md border border-ink-300 px-3 py-2 text-xs text-ink-700 bg-ink-100"
              />
              <Button variant="secondary" onClick={copyLink}>
                {copied ? "Copied" : "Copy"}
              </Button>
            </div>
            <p className="text-xs text-ink-500 mt-2">
              Expires {new Date(share.expires_at).toLocaleString()}
            </p>
            <div className="mt-3 flex gap-2">
              <a href={mailHref} className="flex-1">
                <Button variant="secondary" className="w-full">
                  Email
                </Button>
              </a>
              <a href={whatsappHref} target="_blank" rel="noreferrer" className="flex-1">
                <Button variant="secondary" className="w-full">
                  WhatsApp
                </Button>
              </a>
            </div>
          </div>
        )}
        {shareError && <p className="mt-2 text-xs text-danger-700">{shareError}</p>}
      </Card>
    </div>
  );
}

function StatusRow({ ok, label, value }: { ok: boolean; label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-ink-500">{label}</span>
      <span className={`font-medium flex items-center gap-1.5 ${ok ? "text-ok-700" : "text-ink-500"}`}>
        {ok && (
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none">
            <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        )}
        {value}
      </span>
    </div>
  );
}
