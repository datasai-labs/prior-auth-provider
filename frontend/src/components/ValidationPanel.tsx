import { useMemo, useState } from "react";

type ValidationPayload = {
  is_valid?: boolean;
  needs_review?: boolean;
  warnings?: string[];
  errors?: string[];
};

export default function ValidationPanel({ validation }: { validation: ValidationPayload | null }) {
  const [showAllWarnings, setShowAllWarnings] = useState(false);

  const normalizedWarnings = [
    ...(validation?.warnings || []),
    ...((validation?.errors || []).map((error) => `Needs review: ${error}`) || [])
  ];
  const hasErrors = false;
  const hasWarnings = Boolean(normalizedWarnings.length);
  const needsReview = Boolean(validation?.needs_review);

  const status = useMemo(() => {
    if (hasWarnings || needsReview) return { icon: "!", text: "Review Recommended", color: "#7c2d12", bg: "#feebc8" };
    return { icon: "OK", text: "Validation Passed", color: "#22543d", bg: "#c6f6d5" };
  }, [hasWarnings, needsReview]);

  if (!validation) return null;

  return (
    <div style={{ marginBottom: 12, border: "1px solid #e2e8f0", borderRadius: 8, overflow: "hidden" }}>
      <div style={{ padding: "10px 14px", fontWeight: 600, color: status.color, backgroundColor: status.bg }}>
        {status.icon} {status.text}
      </div>
      <div style={{ padding: "12px 14px", backgroundColor: "white" }}>
        {hasWarnings ? (
          <div style={{ display: "flex", gap: 12, marginBottom: 12, padding: 10, backgroundColor: "#f7fafc", borderRadius: 6, fontSize: 13 }}>
            <div>
              <strong>{normalizedWarnings.length}</strong> warnings
            </div>
          </div>
        ) : null}
        {hasWarnings ? (
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6 }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: "#7c2d12" }}>Warnings</div>
              {normalizedWarnings.length > 3 ? (
                <button
                  onClick={() => setShowAllWarnings((v) => !v)}
                  style={{
                    border: "1px solid #f6ad55",
                    background: "transparent",
                    borderRadius: 4,
                    fontSize: 12,
                    padding: "2px 8px",
                    cursor: "pointer"
                  }}
                >
                  {showAllWarnings ? "Show Less" : "Show All"}
                </button>
              ) : null}
            </div>
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {(showAllWarnings ? normalizedWarnings : normalizedWarnings.slice(0, 3)).map((warning) => (
                <li key={warning} style={{ fontSize: 13, color: "#7c2d12" }}>
                  {warning}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
        {!hasWarnings && !needsReview ? (
          <div style={{ fontSize: 13, color: "#2f855a" }}>All fields validated successfully and are ready to submit.</div>
        ) : null}
      </div>
    </div>
  );
}
