import React, { useCallback, useRef, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useNavigate } from "react-router-dom";
import { api, ApiRequestError } from "../services/api";
import { Card, Button } from "../components/ui";

export default function Upload() {
  const navigate = useNavigate();
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const uploadFile = useCallback(
    async (file: File) => {
      setError(null);
      setUploading(true);
      try {
        const doc = await api.uploadDocument(file);
        navigate(`/documents/${doc.id}`);
      } catch (e) {
        setError(e instanceof ApiRequestError ? e.message : "Upload failed. Please try again.");
      } finally {
        setUploading(false);
      }
    },
    [navigate]
  );

  const onDrop = useCallback(
    (accepted: File[], rejected: any[]) => {
      if (rejected.length > 0) {
        setError("Only PDF files are supported.");
        return;
      }
      if (accepted[0]) uploadFile(accepted[0]);
    },
    [uploadFile]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    maxFiles: 1,
    multiple: false,
  });

  const fileInputRef = useRef<HTMLInputElement>(null);

  return (
    <div className="mx-auto max-w-2xl px-4 sm:px-6 py-14">
      <h1 className="text-2xl font-semibold text-ink-900 mb-1">Upload a document</h1>
      <p className="text-ink-500 mb-8">PDF files only. Nothing is signed until you confirm.</p>

      <Card
        {...getRootProps()}
        className={`p-12 text-center cursor-pointer transition-colors border-2 border-dashed ${
          isDragActive ? "border-brand-500 bg-brand-50" : "border-ink-300 hover:border-brand-500/60"
        }`}
      >
        <input {...getInputProps()} />
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path
              d="M12 16V4m0 0-4 4m4-4 4 4M5 20h14"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        {uploading ? (
          <p className="text-ink-700 font-medium">Uploading…</p>
        ) : (
          <>
            <p className="text-ink-900 font-medium">Drop a PDF here, or click to browse</p>
            <p className="text-sm text-ink-500 mt-1">Maximum size configured on the server (default 25MB)</p>
          </>
        )}
      </Card>

      {error && (
        <div className="mt-4 rounded-lg border border-danger-500/30 bg-danger-50 px-4 py-3 text-sm text-danger-700">
          {error}
        </div>
      )}

      <div className="mt-8 flex justify-end">
        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && uploadFile(e.target.files[0])}
        />
        <Button
          variant="secondary"
          className="w-full sm:w-auto"
          onClick={() => fileInputRef.current?.click()}
        >
          Choose file instead
        </Button>
      </div>
    </div>
  );
}
