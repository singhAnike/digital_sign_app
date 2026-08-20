import React from "react";
import { Link } from "react-router-dom";
import { Card, Button } from "../components/ui";

export default function Landing() {
  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6 py-16">
      <div className="text-center mb-14">
        <span className="inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700 mb-4">
          Real cryptographic PDF signatures — not an image overlay
        </span>
        <h1 className="text-4xl sm:text-5xl font-semibold tracking-tight text-ink-900">
          Sign PDFs with a genuine digital signature
        </h1>
        <p className="mt-4 text-lg text-ink-500 max-w-xl mx-auto">
          Upload a document, place where the signature goes, and get back a PDF signed with a
          real certificate-based cryptographic signature — verifiable in Adobe Acrobat.
        </p>
        <div className="mt-8 flex items-center justify-center gap-3">
          <Link to="/upload">
            <Button variant="primary" className="px-6 py-2.5 text-base">
              Sign a document
            </Button>
          </Link>
          <Link to="/verify">
            <Button variant="secondary" className="px-6 py-2.5 text-base">
              Verify a signature
            </Button>
          </Link>
        </div>
      </div>

      <div className="grid sm:grid-cols-3 gap-4">
        <Card className="p-5">
          <div className="text-brand-600 font-mono text-xs mb-2">01</div>
          <h3 className="font-semibold text-ink-900 mb-1">Place your signature</h3>
          <p className="text-sm text-ink-500">
            Drag a box anywhere on the page. Coordinates stay accurate at any zoom level.
          </p>
        </Card>
        <Card className="p-5">
          <div className="text-brand-600 font-mono text-xs mb-2">02</div>
          <h3 className="font-semibold text-ink-900 mb-1">Sign cryptographically</h3>
          <p className="text-sm text-ink-500">
            pyHanko embeds a certificate-based signature and a visible appearance in one step.
          </p>
        </Card>
        <Card className="p-5">
          <div className="text-brand-600 font-mono text-xs mb-2">03</div>
          <h3 className="font-semibold text-ink-900 mb-1">Verify &amp; share</h3>
          <p className="text-sm text-ink-500">
            Check integrity anytime, and share a secure, expiring link to the signed file.
          </p>
        </Card>
      </div>

      <Card className="mt-8 p-5 bg-warn-50/60 border-warn-500/20">
        <p className="text-sm text-ink-700">
          <strong>Development mode:</strong> documents are currently signed with a local,
          self-signed development certificate. Signatures will show as{" "}
          <em>cryptographically valid</em> but <em>not publicly trusted</em> — see{" "}
          <Link to="/verify" className="text-brand-700 underline">
            verification
          </Link>{" "}
          for details.
        </p>
      </Card>
    </div>
  );
}
