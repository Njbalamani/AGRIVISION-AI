import { Activity, BrainCircuit, Cpu, RefreshCw, Zap } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { LoadingScreen, Spinner } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { api, getErrorMessage } from "../lib/api";
import { formatDateTime, formatNumber, formatPercent, titleCase } from "../lib/format";
import type {
  MLModel,
  MLModelSummary,
  Paginated,
  PredictionLog,
} from "../types/api";

const percentMetrics = new Set([
  "accuracy",
  "test_accuracy",
  "val_accuracy",
  "precision",
  "recall",
  "f1_score",
  "f1",
]);

function metricValue(key: string, value: unknown): string {
  const number = Number(value);
  if (!Number.isFinite(number)) return String(value);
  if (percentMetrics.has(key)) {
    return formatPercent(number > 1 ? number / 100 : number);
  }
  if (key === "mape_percent") return `${formatNumber(number, 1)}%`;
  if (key === "r2") return formatNumber(number, 3);
  if (key.includes("rows") || key === "classes") return formatNumber(number);
  return formatNumber(number, 2);
}

export function ModelsPage() {
  const { isAdmin } = useAuth();
  const [models, setModels] = useState<MLModel[]>([]);
  const [summary, setSummary] = useState<MLModelSummary | null>(null);
  const [logs, setLogs] = useState<PredictionLog[]>([]);
  const [task, setTask] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activating, setActivating] = useState<number | null>(null);

  const load = async () => {
    const [modelResponse, summaryResponse, logResponse] = await Promise.all([
      api.get<Paginated<MLModel>>("/ml-models/"),
      api.get<MLModelSummary>("/ml-models/summary/"),
      api.get<Paginated<PredictionLog>>("/prediction-logs/"),
    ]);
    setModels(modelResponse.data.results);
    setSummary(summaryResponse.data);
    setLogs(logResponse.data.results);
  };

  useEffect(() => {
    load()
      .catch((loadError) => setError(getErrorMessage(loadError)))
      .finally(() => setLoading(false));
  }, []);

  const tasks = useMemo(() => Array.from(new Set(models.map((model) => model.task))), [models]);
  const visible = task === "ALL" ? models : models.filter((model) => model.task === task);

  const activate = async (model: MLModel) => {
    setActivating(model.id);
    setError("");
    try {
      await api.post(`/ml-models/${model.id}/activate/`);
      await load();
    } catch (activateError) {
      setError(getErrorMessage(activateError));
    } finally {
      setActivating(null);
    }
  };

  if (loading) return <LoadingScreen label="Loading model registry" />;

  return (
    <div className="page-stack">
      <PageHeader
        title="Model registry"
        subtitle="Production artifacts, holdout metrics and prediction activity across crop, disease and yield models."
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="stat-grid">
        <StatCard icon={BrainCircuit} label="Registered models" value={formatNumber(summary?.total_models || 0)} hint={`${summary?.active_models || 0} active`} />
        <StatCard icon={Zap} label="Total predictions" value={formatNumber(summary?.predictions || 0)} hint="Stored prediction logs" tone="amber" />
        <StatCard icon={Activity} label="Failed predictions" value={formatNumber(summary?.failed_predictions || 0)} hint="Logged model errors" tone="rose" />
        <StatCard icon={Cpu} label="Tasks covered" value={formatNumber(summary?.by_task.length || 0)} hint="Crop, disease, yield" tone="blue" />
      </section>

      <div className="filter-tabs">
        <button type="button" className={task === "ALL" ? "filter-tab active" : "filter-tab"} onClick={() => setTask("ALL")}>
          All models <span>{models.length}</span>
        </button>
        {tasks.map((item) => (
          <button type="button" key={item} className={task === item ? "filter-tab active" : "filter-tab"} onClick={() => setTask(item)}>
            {titleCase(item)} <span>{models.filter((model) => model.task === item).length}</span>
          </button>
        ))}
      </div>

      {visible.length ? (
        <section className="model-grid">
          {visible.map((model) => (
            <article className="panel model-card" key={model.id}>
              <div className="model-card-head">
                <span className="model-icon"><BrainCircuit size={20} /></span>
                <div>
                  <h3>{model.name}</h3>
                  <p>{titleCase(model.task)} · v{model.version}</p>
                </div>
                <StatusBadge value={model.is_active ? "ACTIVE" : model.status} />
              </div>
              <p className="model-description">{model.description || "No description recorded."}</p>
              <div className="model-meta">
                <div><span>Algorithm</span><strong>{titleCase(model.algorithm)}</strong></div>
                <div><span>Trained</span><strong>{formatDateTime(model.trained_at)}</strong></div>
              </div>
              <div className="model-metrics">
                {Object.entries(model.metrics || {}).slice(0, 6).map(([key, value]) => (
                  <div key={key}>
                    <span>{titleCase(key)}</span>
                    <strong>{metricValue(key, value)}</strong>
                  </div>
                ))}
              </div>
              {model.features.length ? (
                <p className="model-features">{model.features.slice(0, 6).join(" · ")}{model.features.length > 6 ? " · …" : ""}</p>
              ) : null}
              <div className="model-card-foot">
                <span className={`status-dot ${model.is_active ? "status-dot-live" : ""}`} />
                <span>{model.is_active ? "Serving predictions" : "Not active"}</span>
                {isAdmin && !model.is_active ? (
                  <button type="button" className="button button-secondary button-small" onClick={() => activate(model)} disabled={activating === model.id}>
                    {activating === model.id ? <Spinner label="Activating" /> : <><RefreshCw size={14} /> Activate</>}
                  </button>
                ) : null}
              </div>
            </article>
          ))}
        </section>
      ) : (
        <EmptyState icon={BrainCircuit} title="No models for this task" description="Sync trained artifacts with the model registry command." />
      )}

      <article className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Inference telemetry</p>
            <h2>Recent prediction logs</h2>
          </div>
          <Activity size={19} className="panel-icon" />
        </div>
        {logs.length ? (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Time</th><th>Model</th><th>Task</th><th>User</th><th>Latency</th><th>Outcome</th></tr></thead>
              <tbody>
                {logs.slice(0, 12).map((log) => (
                  <tr key={log.id}>
                    <td>{formatDateTime(log.created_at)}</td>
                    <td>{log.model_name || "—"}</td>
                    <td>{titleCase(log.task)}</td>
                    <td>{log.user_display || "System"}</td>
                    <td>{log.latency_ms !== null ? `${formatNumber(log.latency_ms, 0)} ms` : "—"}</td>
                    <td>
                      <StatusBadge value={log.success ? "SUCCESS" : "FAILED"} tone={log.success ? "green" : "rose"} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="muted-copy">No prediction logs recorded yet.</p>
        )}
      </article>
    </div>
  );
}
