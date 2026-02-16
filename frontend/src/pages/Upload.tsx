import { CSSProperties, useState } from "react";

import AnalyticsPanel from "../components/AnalyticsPanel";
import PdfPanel from "../components/PdfPanel";
import ResultsPanel from "../components/ResultsPanel";
import UploadPanel from "../components/UploadPanel";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [patientId, setPatientId] = useState("PAT-D3854B40");
  const [ocr, setOcr] = useState<any>(null);
  const [patient, setPatient] = useState<any>(null);
  const [resolved, setResolved] = useState<any>(null);
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const [pdfBlobUrl, setPdfBlobUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusPayload, setStatusPayload] = useState<any>(null);
  const [validation, setValidation] = useState<any>(null);
  const [filledPdfPreview, setFilledPdfPreview] = useState<string | null>(null);
  const mockMode = false;
  const [activeTab, setActiveTab] = useState<"patient" | "form" | "analytics">("patient");

  const panelStyle: CSSProperties = {
    backgroundColor: "white",
    border: "1px solid #d5dbe3",
    borderRadius: 8,
    overflow: "hidden",
    display: "flex",
    flexDirection: "column"
  };

  return (
    <div style={{ height: "100vh", backgroundColor: "#f5f7f9", display: "flex", flexDirection: "column" }}>
      <div style={{ display: "grid", gridTemplateColumns: "360px 1fr", gap: 16, padding: 16, height: "100%", boxSizing: "border-box" }}>
        <div style={panelStyle}>
          <div style={{ fontWeight: 600, fontSize: "0.95rem", color: "#2c5282", padding: "16px 20px", borderBottom: "2px solid #e8ecf1", backgroundColor: "#f8f9fb" }}>
            Prior Authorization Request
          </div>
          <div style={{ padding: 20, flex: 1, overflow: "auto" }}>
            <UploadPanel
              file={file}
              setFile={setFile}
              patientId={patientId}
              setPatientId={setPatientId}
              setOcr={setOcr}
              setPatient={setPatient}
              setResolved={setResolved}
              setDownloadUrl={setDownloadUrl}
              setPdfBlobUrl={setPdfBlobUrl}
              setStatusPayload={setStatusPayload}
              busy={busy}
              setBusy={setBusy}
              setError={setError}
              setFilledPdfPreview={setFilledPdfPreview}
              mockMode={mockMode}
              setValidation={setValidation}
            />
            {downloadUrl ? (
              <a href={downloadUrl} style={{ color: "#3182ce", fontWeight: 600 }}>
                Download PDF
              </a>
            ) : null}
            {error ? (
              <div style={{ color: "#c53030", backgroundColor: "#fff5f5", border: "1px solid #feb2b2", borderRadius: 6, padding: 12, marginTop: 16, fontSize: "0.9rem" }}>
                {error}
              </div>
            ) : null}
          </div>
        </div>

        <div style={panelStyle}>
          <div style={{ display: "flex", gap: 4, padding: "12px 16px 0 16px", backgroundColor: "#f8f9fb", borderBottom: "2px solid #e8ecf1" }}>
            {[
              ["patient", "Patient Data"],
              ["form", "Form Output"],
              ["analytics", "Analytics"]
            ].map(([key, label]) => (
              <button
                key={key}
                onClick={() => setActiveTab(key as "patient" | "form" | "analytics")}
                style={{
                  padding: "10px 20px",
                  fontSize: "0.85rem",
                  fontWeight: 600,
                  border: "none",
                  borderRadius: "8px 8px 0 0",
                  cursor: "pointer",
                  backgroundColor: activeTab === key ? "white" : "transparent",
                  color: activeTab === key ? "#2c5282" : "#718096",
                  borderBottom: activeTab === key ? "2px solid white" : "none",
                  marginBottom: -2
                }}
              >
                {label}
              </button>
            ))}
          </div>
          <div style={{ flex: 1, overflow: "auto" }}>
            {activeTab === "patient" ? <ResultsPanel ocr={ocr} patient={patient} resolved={resolved} statusPayload={statusPayload} validation={validation} /> : null}
            {activeTab === "form" ? <PdfPanel downloadUrl={downloadUrl} blobUrl={pdfBlobUrl} fields={resolved} /> : null}
            {activeTab === "analytics" ? <AnalyticsPanel mockMode={mockMode} patientData={patient} /> : null}
          </div>
        </div>
      </div>
    </div>
  );
}
