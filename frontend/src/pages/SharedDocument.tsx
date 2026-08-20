import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, ApiRequestError } from "../services/api";
import { Button, Card } from "../components/ui";

export default function SharedDocument() {
  const { token } = useParams<{ token: string }>();
  const [info, setInfo] = useState<{ filename: string; signed_at: string; expires_at: string } | null>(
    null
  );
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    api
      .getSharedInfo(token)
      .then(setInfo)
      .catch((e) =>
        setError(
          e instanceof ApiRequestError
            ? e.status === 410
              ? "This share link has expired."
              : "This share link is invalid."
            : "Could not load the shared document."
        )
      );
  }, [token]);

  if (error) {
    return (
      <div className="mx-auto max-w-md px-4 py-20 text-center">
        <Card className="p-8">
          <p className="text-danger-700 font-medium">{error}</p>
        </Card>
      </div>
    );
  }

  if (!info || !token) {
    return <div className="mx-auto max-w-md px-4 py-20 text-center text-ink-500">Loading…</div>;
  }

  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <Card className="p-8">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <path
              d="M9 21.5 22 9M22 9h-6M22 9v6"
              stroke="currentColor"
              strokeWidth="2.4"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        <h1 className="text-lg font-semibold text-ink-900 mb-1">{info.filename}</h1>
        <p className="text-sm text-ink-500 mb-6">
          Signed {new Date(info.signed_at).toLocaleString()}
        </p>
        <a href={api.sharedDownloadUrl(token)}>
          <Button variant="primary" className="w-full">
            Download signed PDF
          </Button>
        </a>
        <p className="text-xs text-ink-500 mt-4">
          Link expires {new Date(info.expires_at).toLocaleString()}
        </p>
      </Card>
    </div>
  );
}
