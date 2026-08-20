import React from "react";
import { Link, useLocation } from "react-router-dom";

export function AppShell({ children }: { children: React.ReactNode }) {
  const location = useLocation();

  const nav = [
    { to: "/upload", label: "Sign a document" },
    { to: "/verify", label: "Verify a signature" },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-ink-300/60 bg-white">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 h-14 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 font-semibold text-ink-900">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-brand-600 text-white">
              <svg width="16" height="16" viewBox="0 0 32 32" fill="none">
                <path
                  d="M9 21.5 22 9M22 9h-6M22 9v6"
                  stroke="currentColor"
                  strokeWidth="2.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </span>
            Digital Signer
          </Link>
          <nav className="flex items-center gap-1">
            {nav.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                  location.pathname.startsWith(item.to)
                    ? "bg-brand-50 text-brand-700"
                    : "text-ink-700 hover:bg-ink-100"
                }`}
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <main className="flex-1">{children}</main>
      <footer className="border-t border-ink-300/60 py-4">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 text-xs text-ink-500">
          Signatures use a local development certificate unless a production eSign provider is
          configured. See the certificate details on any signed document for trust status.
        </div>
      </footer>
    </div>
  );
}
