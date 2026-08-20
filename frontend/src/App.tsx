import React from "react";
import { Routes, Route } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import Landing from "./pages/Landing";
import Upload from "./pages/Upload";
import DocumentViewer from "./pages/DocumentViewer";
import SignConfirm from "./pages/SignConfirm";
import SignResult from "./pages/SignResult";
import Verify from "./pages/Verify";
import SharedDocument from "./pages/SharedDocument";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/documents/:id" element={<DocumentViewer />} />
        <Route path="/documents/:id/sign" element={<SignConfirm />} />
        <Route path="/documents/:id/result" element={<SignResult />} />
        <Route path="/verify" element={<Verify />} />
        <Route path="/shared/:token" element={<SharedDocument />} />
      </Routes>
    </AppShell>
  );
}
