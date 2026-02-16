import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { z } from "zod";

import { apiGet, apiGetBlob, apiPost, postFormData } from "./client";
import {
  AnalyticsMetadataSchema,
  AnalyticsRequestSchema,
  AnalyticsResponseSchema,
  ConfirmUploadResponseSchema,
  HealthSchema,
  ProcessStatusSchema,
  StartResponseSchema
} from "./types";

function parse<S extends z.ZodTypeAny>(schema: S, data: unknown): z.infer<S> {
  return schema.parse(data);
}

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: async ({ signal }) => parse(HealthSchema, await apiGet("/api/v1/health", signal))
  });
}

export function useAnalyticsMetadata() {
  return useQuery({
    queryKey: ["analytics-metadata"],
    queryFn: async ({ signal }) =>
      parse(AnalyticsMetadataSchema, await apiGet("/api/analytics/metadata", signal))
  });
}

export function useAnalytics(params: z.infer<typeof AnalyticsRequestSchema>) {
  return useQuery({
    queryKey: ["analytics", params],
    queryFn: async ({ signal }) =>
      parse(AnalyticsResponseSchema, await apiPost("/api/analytics", params, signal)),
    placeholderData: keepPreviousData
  });
}

export function useStartProcess() {
  return useMutation({
    mutationFn: async ({ file, patientId }: { file: File; patientId: string }) => {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("patient_id", patientId);
      return parse(StartResponseSchema, await postFormData("/api/process-form/start", fd));
    }
  });
}

export function useProcessStatus(taskId: string | null, enabled: boolean) {
  return useQuery({
    queryKey: ["process-status", taskId],
    queryFn: async ({ signal }) =>
      parse(ProcessStatusSchema, await apiGet(`/api/process-form/status/${encodeURIComponent(taskId || "")}`, signal)),
    enabled: enabled && Boolean(taskId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status) return 1000;
      return status === "running" || status === "pending" ? 1000 : false;
    }
  });
}

export function useConfirmUpload() {
  return useMutation({
    mutationFn: async (filledPdfBase64: string) =>
      parse(
        ConfirmUploadResponseSchema,
        await apiPost("/api/process-form/confirm-upload", { filled_pdf_base64: filledPdfBase64 })
      )
  });
}

export function usePdfBlob(downloadUrl: string | null, enabled: boolean) {
  return useQuery({
    queryKey: ["pdf-blob", downloadUrl],
    queryFn: ({ signal }) => apiGetBlob(downloadUrl || "", signal),
    enabled: enabled && Boolean(downloadUrl)
  });
}
