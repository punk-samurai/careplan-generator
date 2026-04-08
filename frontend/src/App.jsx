import { useState } from "react";

const API_BASE = "http://localhost:8000";

export default function App() {
  // 表单数据
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    mrn: "",
    referring_provider: "",
    referring_provider_npi: "",
    primary_diagnosis: "",
    medication_name: "",
    additional_diagnoses: "",
    medication_history: "",
    patient_records: "",
  });

  // UI 状态
  const [loading, setLoading] = useState(false); // 是否在等待 LLM
  const [result, setResult] = useState(null); // 返回的结果
  const [error, setError] = useState(null); // 错误信息

  // 处理表单输入变化
  const handleChange = e => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  // 提交表单 → POST /api/orders/
  const handleSubmit = async () => {
    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const response = await fetch(`${API_BASE}/api/orders/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // 把多行文字字段转成数组
        body: JSON.stringify({
          ...form,
          provider_npi: form.referring_provider_npi,
          additional_diagnoses: form.additional_diagnoses.split("\n").filter(s => s.trim()),
          medication_history: form.medication_history.split("\n").filter(s => s.trim()),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setError(data.error || "Request failed");
      } else {
        setResult(data);
      }
    } catch (err) {
      setError("Network error: " + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.container}>
      <h1 style={styles.title}>Care Plan Generator</h1>
      <p style={styles.subtitle}>CVS Specialty Pharmacy — Internal Tool</p>

      {/* ===== 表单区域 ===== */}
      <div style={styles.card}>
        <h2 style={styles.sectionTitle}>Patient & Order Information</h2>

        <div style={styles.row}>
          <Field
            label="First Name"
            name="first_name"
            value={form.first_name}
            onChange={handleChange}
          />
          <Field
            label="Last Name"
            name="last_name"
            value={form.last_name}
            onChange={handleChange}
          />
        </div>

        <div style={styles.row}>
          <Field label="MRN (6 digits)" name="mrn" value={form.mrn} onChange={handleChange} />
          <Field
            label="Medication Name"
            name="medication_name"
            value={form.medication_name}
            onChange={handleChange}
          />
        </div>

        <div style={styles.row}>
          <Field
            label="Referring Provider"
            name="referring_provider"
            value={form.referring_provider}
            onChange={handleChange}
          />
          <Field
            label="Provider NPI (10 digits)"
            name="referring_provider_npi"
            value={form.referring_provider_npi}
            onChange={handleChange}
          />
        </div>

        <Field
          label="Primary Diagnosis (ICD-10)"
          name="primary_diagnosis"
          value={form.primary_diagnosis}
          onChange={handleChange}
          fullWidth
        />

        <Field
          label="Additional Diagnoses (one per line)"
          name="additional_diagnoses"
          value={form.additional_diagnoses}
          onChange={handleChange}
          fullWidth
          multiline
        />

        <Field
          label="Medication History (one per line)"
          name="medication_history"
          value={form.medication_history}
          onChange={handleChange}
          fullWidth
          multiline
        />

        <Field
          label="Patient Records / Clinical Notes"
          name="patient_records"
          value={form.patient_records}
          onChange={handleChange}
          fullWidth
          multiline
          rows={6}
        />

        <button
          onClick={handleSubmit}
          disabled={loading}
          style={loading ? styles.buttonDisabled : styles.button}
        >
          {loading ? "Submitting..." : "Generate Care Plan"}
        </button>
      </div>

      {/* ===== 错误显示 ===== */}
      {error && (
        <div style={styles.errorCard}>
          <strong>❌ Error:</strong> {error}
        </div>
      )}

      {/* ===== 结果显示：提交成功显示确认 ===== */}
      {result && (
        <div style={styles.resultCard}>
          <h2 style={{ margin: 0 }}>Order Received</h2>
          <p style={styles.orderId}>Order ID: {result.id}</p>
          <p style={styles.orderId}>Care Plan ID: {result.careplan_id}</p>
          <p>Status: {result.status}</p>
          <p style={{ color: "#666" }}>{result.message}</p>
        </div>
      )}
    </div>
  );
}

// 复用的输入组件
function Field({ label, name, value, onChange, fullWidth, multiline, rows = 3 }) {
  const inputStyle = fullWidth ? { ...styles.input, width: "100%" } : styles.input;

  return (
    <div style={{ marginBottom: 16, flex: fullWidth ? "1 1 100%" : "1 1 calc(50% - 8px)" }}>
      <label style={styles.label}>{label}</label>
      {multiline ? (
        <textarea
          name={name}
          value={value}
          onChange={onChange}
          rows={rows}
          style={{ ...inputStyle, resize: "vertical" }}
        />
      ) : (
        <input name={name} value={value} onChange={onChange} style={inputStyle} />
      )}
    </div>
  );
}

// ===== 简单样式 =====
const styles = {
  container: {
    maxWidth: 900,
    margin: "0 auto",
    padding: "32px 16px",
    fontFamily: "system-ui, sans-serif",
  },
  title: { fontSize: 28, fontWeight: 700, margin: 0 },
  subtitle: { color: "#666", marginTop: 4, marginBottom: 32 },
  card: {
    background: "#fff",
    border: "1px solid #e0e0e0",
    borderRadius: 8,
    padding: 24,
    marginBottom: 24,
  },
  sectionTitle: { marginTop: 0, marginBottom: 20, fontSize: 18 },
  row: { display: "flex", gap: 16, flexWrap: "wrap" },
  label: { display: "block", marginBottom: 4, fontWeight: 600, fontSize: 14, color: "#333" },
  input: {
    width: "100%",
    padding: "8px 12px",
    border: "1px solid #ccc",
    borderRadius: 4,
    fontSize: 14,
    boxSizing: "border-box",
  },
  button: {
    marginTop: 8,
    padding: "12px 32px",
    background: "#2563eb",
    color: "#fff",
    border: "none",
    borderRadius: 6,
    fontSize: 16,
    cursor: "pointer",
    fontWeight: 600,
  },
  buttonDisabled: {
    marginTop: 8,
    padding: "12px 32px",
    background: "#93c5fd",
    color: "#fff",
    border: "none",
    borderRadius: 6,
    fontSize: 16,
    cursor: "not-allowed",
    fontWeight: 600,
  },
  errorCard: {
    background: "#fef2f2",
    border: "1px solid #fca5a5",
    borderRadius: 8,
    padding: 16,
    marginBottom: 24,
    color: "#991b1b",
  },
  resultCard: { background: "#f0fdf4", border: "1px solid #86efac", borderRadius: 8, padding: 24 },
  resultHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  orderId: { color: "#666", fontSize: 13, marginTop: 4, marginBottom: 16 },
  careplanText: {
    whiteSpace: "pre-wrap",
    fontFamily: "monospace",
    fontSize: 14,
    lineHeight: 1.6,
    background: "#fff",
    padding: 16,
    borderRadius: 4,
    border: "1px solid #d1fae5",
  },
  downloadButton: {
    padding: "8px 16px",
    background: "#16a34a",
    color: "#fff",
    border: "none",
    borderRadius: 4,
    cursor: "pointer",
    fontSize: 14,
  },
};
