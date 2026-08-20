import type {
  DocumentOut,
  PageInfoOut,
  SignatureFieldOut,
  SignResultOut,
  VerificationResultOut,
  ShareLinkOut,
  ApiError,
} from "../types/api";

const API_BASE = "/api";

class ApiRequestError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed with status ${res.status}`;
    try {
      const body: ApiError = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiRequestError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  async uploadDocument(file: File): Promise<DocumentOut> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${API_BASE}/documents`, { method: "POST", body: form });
    return handle<DocumentOut>(res);
  },

  async getDocument(id: string): Promise<DocumentOut> {
    const res = await fetch(`${API_BASE}/documents/${id}`);
    return handle<DocumentOut>(res);
  },

  documentFileUrl(id: string): string {
    return `${API_BASE}/documents/${id}/file`;
  },

  async getPageInfo(documentId: string, pageNumber: number): Promise<PageInfoOut> {
    const res = await fetch(`${API_BASE}/documents/${documentId}/pages/${pageNumber}`);
    return handle<PageInfoOut>(res);
  },

  async createSignatureField(
    documentId: string,
    payload: {
      page_number: number;
      norm_x: number;
      norm_y: number;
      norm_width: number;
      norm_height: number;
      signer_name: string;
      reason?: string;
      location?: string;
    }
  ): Promise<SignatureFieldOut> {
    const res = await fetch(`${API_BASE}/documents/${documentId}/signature-fields`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return handle<SignatureFieldOut>(res);
  },

  async listSignatureFields(documentId: string): Promise<SignatureFieldOut[]> {
    const res = await fetch(`${API_BASE}/documents/${documentId}/signature-fields`);
    return handle<SignatureFieldOut[]>(res);
  },

  async signDocument(documentId: string, signatureFieldId: string): Promise<SignResultOut> {
    const res = await fetch(`${API_BASE}/documents/${documentId}/sign`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ signature_field_id: signatureFieldId }),
    });
    return handle<SignResultOut>(res);
  },

  downloadUrl(documentId: string): string {
    return `${API_BASE}/documents/${documentId}/download`;
  },

  async verifyById(documentId: string): Promise<VerificationResultOut> {
    const res = await fetch(`${API_BASE}/documents/${documentId}/verify`);
    return handle<VerificationResultOut>(res);
  },

  async verifyUpload(file: File): Promise<VerificationResultOut> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${API_BASE}/documents/verify`, { method: "POST", body: form });
    return handle<VerificationResultOut>(res);
  },

  async createShareLink(documentId: string): Promise<ShareLinkOut> {
    const res = await fetch(`${API_BASE}/documents/${documentId}/share`, { method: "POST" });
    return handle<ShareLinkOut>(res);
  },

  async getSharedInfo(token: string): Promise<{ document_id: string; filename: string; signed_at: string; expires_at: string }> {
    const res = await fetch(`${API_BASE}/shared/${token}/info`);
    return handle(res);
  },

  sharedDownloadUrl(token: string): string {
    return `${API_BASE}/shared/${token}`;
  },
};

export { ApiRequestError };
