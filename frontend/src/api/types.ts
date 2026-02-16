import { z } from "zod";

export const FieldValueSchema = z.object({
  value: z.any().optional(),
  confidence: z.coerce.number().optional(),
  needs_review: z.boolean().optional(),
  reason: z.string().nullable().optional(),
  type: z.string().optional(),
  display_name: z.string().optional()
});

export const ProcessResultSchema = z.object({
  ocr: z.record(z.any()).optional(),
  patient_table: z.record(z.any()).optional(),
  fields: z.record(FieldValueSchema).optional(),
  validation: z.record(z.any()).optional(),
  filled_pdf_preview: z.string().nullable().optional(),
  file_id: z.string().nullable().optional(),
  download_url: z.string().nullable().optional()
});

export const StartResponseSchema = z.object({ task_id: z.string() });
export const ProcessStatusSchema = z.object({
  status: z.string(),
  error: z.string().nullable().optional(),
  result: ProcessResultSchema.optional()
});
export const ConfirmUploadResponseSchema = z.object({
  file_id: z.string(),
  download_url: z.string()
});

export const AnalyticsRequestSchema = z.object({
  use_simulated: z.boolean().default(true),
  num_records: z.coerce.number().default(1000),
  days_back: z.coerce.number().default(90),
  start_date: z.string().nullable().optional(),
  end_date: z.string().nullable().optional(),
  payers: z.array(z.string()).nullable().optional(),
  request_types: z.array(z.string()).nullable().optional(),
  medication_filter: z.string().nullable().optional(),
  patient_table_data: z.record(z.any()).nullable().optional()
});

export const AnalyticsResponseSchema = z.object({
  kpis: z.record(z.any()),
  trends: z.array(z.record(z.any())),
  denial_insights: z.array(z.record(z.any())),
  escalation_paths: z.array(z.record(z.any())),
  outliers: z.array(z.record(z.any())),
  top_payers: z.array(z.record(z.any())),
  top_medications: z.array(z.record(z.any())),
  commonly_denied_types: z.array(z.record(z.any())),
  commonly_denied_medications: z.array(z.record(z.any())),
  events_count: z.coerce.number(),
  using_simulated: z.boolean()
});

export const AnalyticsMetadataSchema = z.object({
  payers: z.array(z.string()),
  request_types: z.array(z.string()),
  denial_reasons: z.array(z.string()),
  escalation_levels: z.array(z.string())
});

export const HealthSchema = z.object({
  status: z.string(),
  configured: z.boolean(),
  catalog: z.string()
});

export type StartResponse = z.infer<typeof StartResponseSchema>;
export type ProcessStatus = z.infer<typeof ProcessStatusSchema>;
export type ConfirmUploadResponse = z.infer<typeof ConfirmUploadResponseSchema>;
export type AnalyticsResponse = z.infer<typeof AnalyticsResponseSchema>;
export type AnalyticsMetadata = z.infer<typeof AnalyticsMetadataSchema>;
export type HealthResponse = z.infer<typeof HealthSchema>;
