import { FormEvent, useRef, useState } from "react";

import { getPdfBlob, getProcessStatus, startProcess } from "../api/workflow";
import { MOCK_RESPONSE } from "../mock_data";

const PROGRESS_STEPS = [
  { id: "upload", label: "Uploading", icon: "UP" },
  { id: "ocr", label: "Extracting Form", icon: "OCR" },
  { id: "patient", label: "Fetching Patient", icon: "PT" },
  { id: "llm", label: "Mapping Fields", icon: "AI" },
  { id: "pdf", label: "Generating PDF", icon: "PDF" }
];

type UploadPanelProps = {
  file: File | null;
  setFile: (value: File | null) => void;
  patientId: string;
  setPatientId: (value: string) => void;
  setOcr: (value: any) => void;
  setPatient: (value: any) => void;
  setResolved: (value: any) => void;
  setDownloadUrl: (value: string | null) => void;
  busy: boolean;
  setBusy: (value: boolean) => void;
  setError: (value: string | null) => void;
  setPdfBlobUrl: (value: string | null) => void;
  setStatusPayload: (value: any) => void;
  setFilledPdfPreview: (value: string | null) => void;
  mockMode: boolean;
  setValidation: (value: any) => void;
};

export default function UploadPanel(props: UploadPanelProps) {
  const prevBlobUrl = useRef<string | null>(null);
  const [currentStep, setCurrentStep] = useState(0);
  const [progressMessage, setProgressMessage] = useState("");
  const {
    file,
    setFile,
    patientId,
    setPatientId,
    setOcr,
    setPatient,
    setResolved,
    setDownloadUrl,
    busy,
    setBusy,
    setError,
    setPdfBlobUrl,
    setStatusPayload,
    setFilledPdfPreview,
    mockMode,
    setValidation
  } = props;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!file) {
      setError("Please select a PDF file to upload");
      return;
    }
    if (!patientId.trim()) {
      setError("Please enter a Patient ID");
      return;
    }

    try {
      setBusy(true);
      setCurrentStep(0);
      setProgressMessage("Starting...");
      setOcr(null);
      setPatient(null);
      setResolved(null);
      setDownloadUrl(null);
      setValidation(null);
      if (prevBlobUrl.current) {
        URL.revokeObjectURL(prevBlobUrl.current);
        prevBlobUrl.current = null;
      }

      if (mockMode) {
        setCurrentStep(0);
        setProgressMessage("Uploading PDF...");
        await new Promise((resolve) => setTimeout(resolve, 1000));

        setCurrentStep(1);
        setProgressMessage("Extracting form fields...");
        await new Promise((resolve) => setTimeout(resolve, 1200));
        setOcr(MOCK_RESPONSE.ocr);

        setCurrentStep(2);
        setProgressMessage("Fetching patient information...");
        await new Promise((resolve) => setTimeout(resolve, 1400));
        setPatient(MOCK_RESPONSE.patient_table);

        setCurrentStep(3);
        setProgressMessage("AI mapping fields...");
        await new Promise((resolve) => setTimeout(resolve, 1400));
        setResolved(MOCK_RESPONSE.fields);
        setValidation(MOCK_RESPONSE.validation);

        setCurrentStep(4);
        setProgressMessage("Generating filled PDF...");
        await new Promise((resolve) => setTimeout(resolve, 1000));

        setStatusPayload({ status: "success", result: MOCK_RESPONSE });
        if (MOCK_RESPONSE.filled_pdf_preview) {
          setFilledPdfPreview(MOCK_RESPONSE.filled_pdf_preview);
        }
        setProgressMessage("Complete");
        return;
      }

      setProgressMessage("Uploading PDF...");
      const { task_id } = await startProcess({ file, patientId });
      setCurrentStep(1);
      setProgressMessage("Processing started...");
      let attempts = 0;
      let lastStep = 1;
      while (attempts < 120) {
        const st = await getProcessStatus(task_id);
        setStatusPayload(st);
        const result = st.result || {};
        if ((result as any).ocr && lastStep < 2) {
          setOcr((result as any).ocr);
          setCurrentStep(2);
          setProgressMessage("Fetching patient information...");
          lastStep = 2;
        }
        if ((result as any).patient_table && lastStep < 3) {
          setPatient((result as any).patient_table);
          setCurrentStep(3);
          setProgressMessage("AI mapping fields...");
          lastStep = 3;
        }
        if ((result as any).fields && lastStep < 4) {
          setCurrentStep(4);
          setProgressMessage("Generating filled PDF...");
          lastStep = 4;
        }
        if (st.status === "success") {
          setProgressMessage("Complete");
          setOcr((result as any).ocr || null);
          setPatient((result as any).patient_table || null);
          setResolved((result as any).fields || null);
          setValidation((result as any).validation || null);
          if ((result as any).filled_pdf_preview) {
            const preview = (result as any).filled_pdf_preview as string;
            setFilledPdfPreview(preview);
            const base64Response = await fetch(`data:application/pdf;base64,${preview}`);
            const blob = await base64Response.blob();
            const blobUrl = URL.createObjectURL(blob);
            if (prevBlobUrl.current) URL.revokeObjectURL(prevBlobUrl.current);
            prevBlobUrl.current = blobUrl;
            setPdfBlobUrl(blobUrl);
          } else if ((result as any).download_url) {
            setDownloadUrl((result as any).download_url || null);
            try {
              const blob = await getPdfBlob((result as any).download_url);
              const blobUrl = URL.createObjectURL(blob);
              prevBlobUrl.current = blobUrl;
              setPdfBlobUrl(blobUrl);
            } catch {
              setPdfBlobUrl(null);
            }
          } else {
            setFilledPdfPreview(null);
          }
          break;
        }
        if (st.status === "error") {
          throw new Error(st.error || "Processing failed");
        }
        await new Promise((resolve) => {
          setTimeout(resolve, 1000);
        });
        attempts += 1;
      }
      if (attempts >= 120) throw new Error("Processing timed out, please try again");
    } catch (err) {
      const message =
        typeof err === "object" && err !== null && "message" in err
          ? String((err as { message?: unknown }).message || "Upload failed.")
          : String(err);
      setError(message);
    } finally {
      setBusy(false);
    }
  }

  const progressPercent = ((currentStep + 1) / PROGRESS_STEPS.length) * 100;

  function getStepStyle(index: number) {
    if (index < currentStep) {
      return { backgroundColor: "#48bb78", color: "white", borderColor: "#48bb78" };
    }
    if (index === currentStep) {
      return { backgroundColor: "#3182ce", color: "white", borderColor: "#3182ce" };
    }
    return { backgroundColor: "#e2e8f0", color: "#a0aec0", borderColor: "#e2e8f0" };
  }

  return (
    <form onSubmit={onSubmit} style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        <label htmlFor="file" style={{ fontSize: "0.875rem", fontWeight: 600, color: "#2d3748" }}>
          Upload PDF Form
        </label>
        <input
          id="file"
          type="file"
          accept="application/pdf"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          style={{
            padding: 8,
            border: "2px dashed #cbd5e0",
            borderRadius: 6,
            backgroundColor: "#f7fafc",
            cursor: "pointer",
            fontSize: "0.9rem"
          }}
        />
        {file ? <div style={{ fontSize: "0.85rem", color: "#48bb78" }}>Selected: {file.name}</div> : null}
        <div style={{ fontSize: "0.8rem", color: "#718096", marginTop: 2 }}>
          Need a sample form?{" "}
          <a href={`${import.meta.env.BASE_URL}sample-form.pdf`} download="General_UHC_Prior_Auth.pdf" style={{ color: "#3182ce", textDecoration: "none", fontWeight: 600 }}>
            Download sample PDF
          </a>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        <label htmlFor="pid" style={{ fontSize: "0.875rem", fontWeight: 600, color: "#2d3748" }}>
          Patient ID
        </label>
        <input
          id="pid"
          type="text"
          value={patientId}
          placeholder="Enter patient ID (e.g., PAT-D3854B40)"
          onChange={(e) => setPatientId(e.target.value)}
          style={{ padding: "10px 12px", border: "1px solid #cbd5e0", borderRadius: 6, fontSize: "0.95rem" }}
        />
      </div>

      <button
        type="submit"
        disabled={busy}
        style={{
          padding: "12px 24px",
          backgroundColor: busy ? "#90cdf4" : "#3182ce",
          color: "white",
          border: "none",
          borderRadius: 6,
          fontWeight: 600,
          cursor: busy ? "not-allowed" : "pointer"
        }}
      >
        {busy ? "Processing..." : "Process Authorization"}
      </button>

      {busy ? (
        <div style={{ marginTop: 8, padding: 16, backgroundColor: "#f7fafc", borderRadius: 8, border: "1px solid #e2e8f0" }}>
          <div style={{ height: 8, backgroundColor: "#e2e8f0", borderRadius: 4, marginBottom: 16 }}>
            <div
              style={{
                height: "100%",
                width: `${progressPercent}%`,
                background: "linear-gradient(90deg, #3182ce, #63b3ed)",
                borderRadius: 4
              }}
            />
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 4 }}>
            {PROGRESS_STEPS.map((step, index) => (
              <div key={step.id} style={{ flex: 1, minWidth: 0, textAlign: "center" }}>
                <div
                  style={{
                    ...getStepStyle(index),
                    width: 28,
                    height: 28,
                    margin: "0 auto 4px auto",
                    borderRadius: "50%",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 10,
                    border: "1px solid"
                  }}
                >
                  {index < currentStep ? "OK" : step.icon}
                </div>
                <div style={{ fontSize: 11, color: index <= currentStep ? "#2d3748" : "#a0aec0", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {step.label}
                </div>
              </div>
            ))}
          </div>
          <div style={{ textAlign: "center", fontSize: 13, color: "#4a5568", marginTop: 12 }}>{progressMessage}</div>
        </div>
      ) : null}
    </form>
  );
}
