import { ReactNode, useEffect, useMemo, useState } from "react";

import { getAnalytics, getAnalyticsMetadata } from "../api/workflow";
import { MOCK_ANALYTICS, MOCK_ANALYTICS_METADATA } from "../mock_data";

type AnalyticsPanelProps = {
  mockMode: boolean;
  patientData: Record<string, unknown> | null;
};

export default function AnalyticsPanel({ mockMode, patientData }: AnalyticsPanelProps) {
  const [analytics, setAnalytics] = useState<any>(null);
  const [metadata, setMetadata] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "denials" | "escalations" | "insights">("overview");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [selectedPayers, setSelectedPayers] = useState<string[]>([]);
  const [selectedRequestTypes, setSelectedRequestTypes] = useState<string[]>([]);
  const [medicationFilter, setMedicationFilter] = useState("");
  const [useSimulated, setUseSimulated] = useState(true);

  useEffect(() => {
    (async () => {
      if (mockMode) {
        setMetadata(MOCK_ANALYTICS_METADATA);
        return;
      }
      try {
        setMetadata(await getAnalyticsMetadata());
      } catch {
        setMetadata(MOCK_ANALYTICS_METADATA);
      }
    })();
  }, [mockMode]);

  async function loadAnalytics(simulated = useSimulated, start = startDate, end = endDate) {
    setLoading(true);
    setError(null);
    if (mockMode) {
      setAnalytics(MOCK_ANALYTICS);
      setLoading(false);
      return;
    }
    try {
      const payload = {
        use_simulated: simulated || mockMode,
        num_records: 1000,
        days_back: 90,
        start_date: start || undefined,
        end_date: end || undefined,
        payers: selectedPayers.length ? selectedPayers : undefined,
        request_types: selectedRequestTypes.length ? selectedRequestTypes : undefined,
        medication_filter: medicationFilter || undefined,
        patient_table_data: !simulated && patientData ? patientData : undefined
      };
      setAnalytics(await getAnalytics(payload));
    } catch (err) {
      setError(String(err));
      setAnalytics(MOCK_ANALYTICS);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const end = new Date();
    const start = new Date();
    start.setDate(start.getDate() - 90);
    const s = start.toISOString().split("T")[0];
    const e = end.toISOString().split("T")[0];
    setStartDate(s);
    setEndDate(e);
    void loadAnalytics(true, s, e);
  }, [mockMode]);

  const topDenials = useMemo(() => analytics?.denial_insights || [], [analytics]);
  if (!analytics && loading) return <div style={{ padding: 24 }}>Loading analytics...</div>;
  if (error) return <div style={{ padding: 24, color: "#c53030" }}>Error: {error}</div>;
  if (!analytics) return null;

  return (
    <div style={{ padding: 20, height: "100%", overflow: "auto", backgroundColor: "#f8f9fb" }}>
      <div style={{ background: "white", borderRadius: 8, padding: 16, marginBottom: 16 }}>
        <div style={{ fontSize: 15, fontWeight: 600, color: "#2c5282", marginBottom: 12 }}>Filters & Controls</div>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
          <label>
            <div style={{ fontSize: 12 }}>Start Date</div>
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </label>
          <label>
            <div style={{ fontSize: 12 }}>End Date</div>
            <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </label>
          <label>
            <div style={{ fontSize: 12 }}>Medication/Service</div>
            <input value={medicationFilter} onChange={(e) => setMedicationFilter(e.target.value)} />
          </label>
          <label style={{ fontSize: 12 }}>
            <input type="checkbox" checked={useSimulated} onChange={(e) => setUseSimulated(e.target.checked)} /> Use Simulated Data
          </label>
          <button onClick={() => void loadAnalytics()} style={{ background: "#3182ce", color: "white", border: "none", borderRadius: 6, padding: "8px 14px", cursor: "pointer" }}>
            {loading ? "Loading..." : "Apply Filters"}
          </button>
        </div>
        {metadata ? (
          <div style={{ marginTop: 10, fontSize: 12, color: "#4a5568" }}>
            Payers: {(metadata.payers || []).slice(0, 5).join(", ")} | Request Types: {(metadata.request_types || []).slice(0, 5).join(", ")}
          </div>
        ) : null}
      </div>

      <div style={{ display: "flex", gap: 8, borderBottom: "2px solid #e2e8f0", marginBottom: 16 }}>
        {[
          ["overview", "Overview"],
          ["denials", "Denials"],
          ["escalations", "Escalations"],
          ["insights", "Insights"]
        ].map(([key, label]) => (
          <button
            key={key}
            onClick={() => setActiveTab(key as any)}
            style={{
              border: "none",
              borderBottom: activeTab === key ? "3px solid #3182ce" : "3px solid transparent",
              background: "white",
              color: activeTab === key ? "#2c5282" : "#718096",
              fontWeight: 600,
              padding: "10px 16px",
              cursor: "pointer"
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "overview" ? (
        <>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))", gap: 12, marginBottom: 16 }}>
            <KpiCard label="Total Requests" value={analytics.kpis.total_requests} />
            <KpiCard label="Approval Rate" value={`${analytics.kpis.approval_rate}%`} color="#38a169" />
            <KpiCard label="Denial Rate" value={`${analytics.kpis.denial_rate}%`} color="#e53e3e" />
            <KpiCard label="Escalation Rate" value={`${analytics.kpis.escalation_rate}%`} />
            <KpiCard label="Win-Back Rate" value={`${analytics.kpis.win_back_rate}%`} color="#d69e2e" />
            <KpiCard label="Manual Review" value={`${analytics.kpis.manual_review_rate}%`} />
          </div>
          <Section title="Approval/Denial Trends Over Time">
            <div style={{ display: "grid", gap: 8 }}>
              {(analytics.trends || []).slice(0, 8).map((t: any) => (
                <div key={t.date} style={{ fontSize: 13, color: "#4a5568" }}>
                  {t.date}: approved {t.approved}, denied {t.denied}, pended {t.pended}
                </div>
              ))}
            </div>
          </Section>
        </>
      ) : null}

      {activeTab === "denials" ? (
        <Section title="Top Denial Reasons">
          {topDenials.map((d: any) => (
            <div key={d.denial_reason} style={{ marginBottom: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                <span>{d.denial_reason}</span>
                <span>
                  {d.count} ({d.percent}%)
                </span>
              </div>
              <div style={{ height: 8, background: "#e2e8f0", borderRadius: 4 }}>
                <div style={{ height: "100%", width: `${d.percent}%`, background: "#e53e3e", borderRadius: 4 }} />
              </div>
            </div>
          ))}
        </Section>
      ) : null}

      {activeTab === "escalations" ? (
        <Section title="Escalation Paths">
          {(analytics.escalation_paths || []).map((e: any) => (
            <div key={e.escalation_level} style={{ fontSize: 13, marginBottom: 8 }}>
              {e.escalation_level}: {e.count} ({e.percent}%), approval-after-escalation {e.approval_after_escalation_rate}%
            </div>
          ))}
        </Section>
      ) : null}

      {activeTab === "insights" ? (
        <Section title="High-Cost Denials">
          {(analytics.outliers || []).map((o: any) => (
            <div key={o.request_id} style={{ fontSize: 13, marginBottom: 8 }}>
              {o.request_id} - {o.medication_or_service} - ${Number(o.estimated_cost).toLocaleString()} - {o.denial_reason}
            </div>
          ))}
        </Section>
      ) : null}
    </div>
  );
}

function KpiCard({ label, value, color }: { label: string; value: string | number; color?: string }) {
  return (
    <div style={{ background: "white", padding: 16, borderRadius: 8, border: "1px solid #e2e8f0" }}>
      <div style={{ fontSize: 28, fontWeight: 700, color: color || "#2c5282", marginBottom: 4 }}>{value}</div>
      <div style={{ fontSize: 12, color: "#718096", textTransform: "uppercase" }}>{label}</div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div style={{ background: "white", borderRadius: 8, padding: 16, marginBottom: 16 }}>
      <div style={{ fontSize: 15, fontWeight: 600, color: "#2c5282", marginBottom: 10 }}>{title}</div>
      {children}
    </div>
  );
}
