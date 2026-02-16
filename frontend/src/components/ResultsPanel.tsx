import { ReactNode, useState } from "react";

import ValidationPanel from "./ValidationPanel";

function Collapsible({
  title,
  children,
  defaultOpen = false
}: {
  title: string;
  children: ReactNode;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div style={{ marginBottom: 12, border: "1px solid #e2e8f0", borderRadius: 6, overflow: "hidden" }}>
      <button
        onClick={() => setOpen((v) => !v)}
        style={{
          width: "100%",
          padding: "12px 16px",
          backgroundColor: open ? "#edf2f7" : "#f8f9fb",
          border: "none",
          textAlign: "left",
          cursor: "pointer",
          fontSize: "0.9rem",
          fontWeight: 600,
          color: "#2c5282"
        }}
      >
        {open ? "v" : ">"} {title}
      </button>
      {open ? <div style={{ padding: 12, borderTop: "1px solid #e2e8f0", maxHeight: 320, overflow: "auto" }}>{children}</div> : null}
    </div>
  );
}

export default function ResultsPanel({
  ocr,
  patient,
  resolved,
  statusPayload,
  validation
}: {
  ocr: unknown;
  patient: any;
  resolved?: Record<string, unknown> | null;
  statusPayload?: Record<string, unknown> | null;
  validation: any;
}) {
  const keyValueTable = (data: unknown) => {
    if (!data || typeof data !== "object") {
      return <div style={{ color: "#a0aec0", padding: 16, textAlign: "center" }}>No data available</div>;
    }
    return (
      <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: 0, fontSize: "0.85rem" }}>
        <tbody>
          {Object.entries(data as Record<string, unknown>).map(([key, value]) => (
            <tr key={key}>
              <td style={{ padding: "8px 12px", fontWeight: 600, color: "#4a5568", width: "35%", borderBottom: "1px solid #e2e8f0" }}>{key}</td>
              <td style={{ padding: "8px 12px", color: "#2d3748", borderBottom: "1px solid #e2e8f0" }}>
                {typeof value === "object" ? (
                  <pre style={{ margin: 0, fontSize: "0.8rem", color: "#718096", whiteSpace: "pre-wrap" }}>{JSON.stringify(value, null, 2)}</pre>
                ) : (
                  String(value ?? "")
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    );
  };

  const renderMedicalHistorySection = () => {
    if (!patient?.columns || !patient?.rows) return null;
    const medicalColumns = (patient.columns as string[]).filter((col) => col.startsWith("mh_"));
    if (!medicalColumns.length) return null;

    const columnIndexes = medicalColumns.map((col) => (patient.columns as string[]).indexOf(col));
    const medicalRows = (patient.rows as unknown[][])
      .map((row) =>
        columnIndexes.map((index) => {
          if (!Array.isArray(row) || index < 0 || index >= row.length) return null;
          return row[index];
        })
      )
      .filter((row) => row.some((value) => value !== null && value !== ""));

    if (!medicalRows.length) return null;

    return (
      <Collapsible title="Medical History">
        <div style={{ overflow: "auto", maxHeight: 260 }}>
          <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: 0, fontSize: "0.8rem" }}>
            <thead>
              <tr>
                {medicalColumns.map((col) => (
                  <th
                    key={col}
                    style={{
                      padding: "8px 10px",
                      textAlign: "left",
                      backgroundColor: "#f8f9fb",
                      borderBottom: "2px solid #e2e8f0",
                      fontWeight: 600,
                      color: "#2c5282"
                    }}
                  >
                    {col.replace(/^mh_/, "")}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {medicalRows.map((row, idx) => (
                <tr key={`mh-row-${idx}`}>
                  {row.map((cell, cidx) => (
                    <td key={`mh-cell-${idx}-${cidx}`} style={{ padding: "8px 10px", borderBottom: "1px solid #e2e8f0" }}>
                      {String(cell ?? "")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Collapsible>
    );
  };

  return (
    <div style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
      {validation ? <ValidationPanel validation={validation} /> : null}
      <Collapsible title="Patient Data Table" defaultOpen>
        {patient?.columns && patient?.rows ? (
          <div style={{ overflow: "auto", maxHeight: 280 }}>
            <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: 0, fontSize: "0.8rem" }}>
              <thead>
                <tr>
                  {patient.columns.map((col: string) => (
                    <th
                      key={col}
                      style={{
                        padding: "8px 10px",
                        textAlign: "left",
                        backgroundColor: "#f8f9fb",
                        borderBottom: "2px solid #e2e8f0",
                        fontWeight: 600,
                        color: "#2c5282"
                      }}
                    >
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {patient.rows.map((row: unknown[], idx: number) => (
                  <tr key={`row-${idx}`}>
                    {row.map((cell, cidx) => (
                      <td key={`cell-${idx}-${cidx}`} style={{ padding: "8px 10px", borderBottom: "1px solid #e2e8f0" }}>
                        {String(cell ?? "")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : keyValueTable(patient)}
      </Collapsible>
      {renderMedicalHistorySection()}
      <Collapsible title="OCR Output">
        <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{JSON.stringify(ocr, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Resolved Fields">
        <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{JSON.stringify(resolved || {}, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Pipeline Status">
        <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{JSON.stringify(statusPayload || {}, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="SQL Query">
        <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{String(patient?.sql || "")}</pre>
      </Collapsible>
    </div>
  );
}
