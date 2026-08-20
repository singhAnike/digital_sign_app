export type DocumentStatus =
  | "UPLOADED"
  | "READY_TO_SIGN"
  | "SIGNING"
  | "SIGNED"
  | "VERIFIED"
  | "FAILED";

export interface DocumentOut {
  id: string;
  original_filename: string;
  file_size: number;
  sha256: string;
  signed_sha256: string | null;
  page_count: number;
  status: DocumentStatus;
  created_at: string;
  updated_at: string;
  signed_at: string | null;
}

export interface PageInfoOut {
  page_number: number;
  width_pt: number;
  height_pt: number;
  rotation: number;
}

export interface SignatureFieldOut {
  id: string;
  document_id: string;
  page_number: number;
  x: number;
  y: number;
  width: number;
  height: number;
  signer_name: string;
  reason: string | null;
  location: string | null;
  created_at: string;
}

export interface CertificateInfoOut {
  subject: string;
  issuer: string;
  serial_number: string;
  not_valid_before: string;
  not_valid_after: string;
  is_trusted: boolean;
  trust_note: string;
}

export interface SignResultOut {
  document: DocumentOut;
  provider: string;
  certificate: CertificateInfoOut;
  signing_time: string;
}

export interface SignatureVerificationOut {
  field_name: string;
  cryptographically_valid: boolean;
  document_intact: boolean;
  coverage: string;
  certificate_trusted: boolean;
  certificate_subject: string | null;
  certificate_issuer: string | null;
  signer_reported_time: string | null;
  trust_note: string;
}

export interface VerificationResultOut {
  is_valid_pdf: boolean;
  signature_count: number;
  overall_valid: boolean;
  signatures: SignatureVerificationOut[];
  error: string | null;
}

export interface ShareLinkOut {
  token: string;
  url: string;
  expires_at: string;
}

export interface ApiError {
  detail: string;
}
