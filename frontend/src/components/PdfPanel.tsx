import { useMemo, useState } from "react";

type FieldRow = {
  value?: unknown;
  needs_review?: boolean;
  confidence?: number;
  reason?: string | null;
};

export default function PdfPanel({
  downloadUrl,
  blobUrl,
  fields
}: {
  downloadUrl: string | null;
  blobUrl: string | null;
  fields: Record<string, FieldRow> | null;
}) {
  const [viewMode, setViewMode] = useState<"table" | "pdf">("table");
  const hasPdf = Boolean(blobUrl || downloadUrl);
  const entries = useMemo(() => Object.entries(fields || {}), [fields]);
  const hasFieldRows = entries.length > 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <div style={{ display: "flex", gap: 8, padding: "12px 16px", backgroundColor: "#f8f9fb", borderBottom: "1px solid #e2e8f0" }}>
        <button
          onClick={() => setViewMode("table")}
          style={{
            padding: "8px 16px",
            borderRadius: 6,
            border: viewMode === "table" ? "2px solid #3182ce" : "1px solid #cbd5e0",
            background: viewMode === "table" ? "#ebf8ff" : "white",
            cursor: "pointer"
          }}
        >
          Field Values
        </button>
        <button
          onClick={() => setViewMode("pdf")}
          style={{
            padding: "8px 16px",
            borderRadius: 6,
            border: viewMode === "pdf" ? "2px solid #3182ce" : "1px solid #cbd5e0",
            background: viewMode === "pdf" ? "#ebf8ff" : "white",
            cursor: "pointer"
          }}
        >
          PDF Preview {hasPdf ? "" : "(N/A)"}
        </button>
      </div>
      {viewMode === "table" ? (
        <div style={{ overflow: "auto", padding: 16 }}>
          {hasFieldRows ? (
            <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: 0, fontSize: 14 }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: "10px 12px", backgroundColor: "#f8f9fb" }}>Field Name</th>
                <th style={{ textAlign: "left", padding: "10px 12px", backgroundColor: "#f8f9fb" }}>Value</th>
              </tr>
            </thead>
            <tbody>
              {entries.map(([name, data]) => (
                <tr key={name}>
                  <td style={{ padding: "10px 12px", borderBottom: "1px solid #e2e8f0", width: "35%" }}>{name}</td>
                  <td style={{ padding: "10px 12px", borderBottom: "1px solid #e2e8f0" }}>
                    {String(data?.value ?? "") || "Not available"}
                    {data?.needs_review ? (
                      <div style={{ marginTop: 6, fontSize: 12, color: "#c05621" }}>
                        Needs review: {data.reason || "Low confidence"}
                      </div>
                    ) : null}
                    {!data?.needs_review && typeof data?.confidence === "number" && data.confidence < 0.8 ? (
                      <div style={{ marginTop: 6, fontSize: 12, color: "#718096" }}>
                        Confidence: {(data.confidence * 100).toFixed(0)}%
                      </div>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
            </table>
          ) : (
            <div style={{ color: "#718096", fontSize: 14 }}>No mapped fields yet. Process a form to populate field values.</div>
          )}
        </div>
      ) : (
        <div style={{ flex: 1, padding: 16 }}>
          {hasPdf ? (
            <iframe title="filled-pdf" src={blobUrl || downloadUrl || undefined} style={{ width: "100%", height: 500, border: "1px solid #e2e8f0" }} />
          ) : (
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                height: 400,
                border: "2px dashed #cbd5e0",
                color: "#718096"
              }}
            >
              PDF preview not available yet. Process a form again to generate a preview.
            </div>
          )}
        </div>
      )}
      {hasPdf ? (
        <div style={{ padding: 16, borderTop: "1px solid #e2e8f0", backgroundColor: "#f8f9fb" }}>
          <a href={blobUrl || downloadUrl || undefined} download style={{ color: "white", background: "#3182ce", padding: "10px 16px", borderRadius: 6, textDecoration: "none" }}>
            Download Form
          </a>
        </div>
      ) : null}
    </div>
  );
}
