import { apiGet, apiGetBlob, apiPost, postFormData } from "./client";

export async function startProcess(params: { file: File; patientId: string }) {
  const fd = new FormData();
  fd.append("file", params.file);
  fd.append("patient_id", params.patientId);
  return await postFormData<{ task_id: string }>("/api/process-form/start", fd);
}

export async function getProcessStatus(taskId: string) {
  return await apiGet<{
    status: string;
    error?: string | null;
    result?: Record<string, unknown>;
  }>(`/api/process-form/status/${encodeURIComponent(taskId)}`);
}

export async function confirmUpload(filledPdfBase64: string) {
  return await apiPost<{ file_id: string; download_url: string }>("/api/process-form/confirm-upload", {
    filled_pdf_base64: filledPdfBase64
  });
}

export async function getPdfBlob(url: string) {
  return await apiGetBlob(url);
}

export async function getAnalytics(payload: Record<string, unknown>) {
  return await apiPost("/api/analytics", payload);
}

export async function getAnalyticsMetadata() {
  return await apiGet("/api/analytics/metadata");
}
