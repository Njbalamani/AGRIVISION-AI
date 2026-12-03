import { ArrowRight, Leaf, Sparkles, Sprout } from "lucide-react";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { api, getErrorMessage } from "../lib/api";
import { formatDate, formatPercent, titleCase } from "../lib/format";
import type { CropRecommendation, Farm, Paginated } from "../types/api";

const initialForm = {
  farm: "",
  nitrogen: "80",
  phosphorus: "42",
  potassium: "65",
  temperature: "26",
  humidity: "72",
  soil_ph: "6.7",
  rainfall: "180",
};

export function CropAdvisorPage() {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [history, setHistory] = useState<CropRecommendation[]>([]);
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState<CropRecommendation | null>(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    Promise.all([
      api.get<Paginated<Farm>>("/farms/"),
      api.get<Paginated<CropRecommendation>>("/crop-recommendations/"),
    ])
      .then(([farmResponse, historyResponse]) => {
        setFarms(farmResponse.data.results);
        setHistory(historyResponse.data.results);
        if (farmResponse.data.results[0]) {
          setForm((current) => ({ ...current, farm: String(farmResponse.data.results[0].id) }));
        }
      })
      .catch((loadError) => setError(getErrorMessage(loadError)));
  }, []);

  const update = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        farm: form.farm ? Number(form.farm) : null,
        nitrogen: Number(form.nitrogen),
        phosphorus: Number(form.phosphorus),
        potassium: Number(form.potassium),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        soil_ph: Number(form.soil_ph),
        rainfall: Number(form.rainfall),
      };
      const response = await api.post<CropRecommendation>("/crop-recommendations/", payload);
      setResult(response.data);
      const refreshed = await api.get<Paginated<CropRecommendation>>("/crop-recommendations/");
      setHistory(refreshed.data.results);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  const chartData =
    result?.top_predictions.map((item) => ({
      crop: item.crop || item.label || "Crop",
      confidence: Number(((item.confidence || 0) * 100).toFixed(1)),
    })) || [];

  return (
    <div className="page-stack">
      <PageHeader
        title="Crop advisor"
        subtitle="Compare soil nutrients, temperature, humidity, pH and rainfall against the trained crop-fit model."
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="workspace-grid">
        <form className="panel form-panel" onSubmit={handleSubmit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Field inputs</p>
              <h2>Describe the growing conditions</h2>
            </div>
            <Leaf size={19} className="panel-icon" />
          </div>
          <label className="field">
            <span>Farm (optional)</span>
            <select value={form.farm} onChange={(event) => update("farm", event.target.value)}>
              <option value="">No farm selected</option>
              {farms.map((farm) => (
                <option value={farm.id} key={farm.id}>{farm.name}</option>
              ))}
            </select>
          </label>
          <div className="form-grid">
            <label className="field"><span>Nitrogen (N)</span><input type="number" step="0.1" value={form.nitrogen} onChange={(event) => update("nitrogen", event.target.value)} required /></label>
            <label className="field"><span>Phosphorus (P)</span><input type="number" step="0.1" value={form.phosphorus} onChange={(event) => update("phosphorus", event.target.value)} required /></label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Potassium (K)</span><input type="number" step="0.1" value={form.potassium} onChange={(event) => update("potassium", event.target.value)} required /></label>
            <label className="field"><span>Soil pH</span><input type="number" step="0.1" min="0" max="14" value={form.soil_ph} onChange={(event) => update("soil_ph", event.target.value)} required /></label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Temperature (°C)</span><input type="number" step="0.1" value={form.temperature} onChange={(event) => update("temperature", event.target.value)} required /></label>
            <label className="field"><span>Humidity (%)</span><input type="number" step="0.1" value={form.humidity} onChange={(event) => update("humidity", event.target.value)} required /></label>
          </div>
          <label className="field"><span>Rainfall (mm)</span><input type="number" step="0.1" value={form.rainfall} onChange={(event) => update("rainfall", event.target.value)} required /></label>
          <button type="submit" className="button button-primary button-block" disabled={submitting}>
            {submitting ? <Spinner label="Scoring crops" /> : <>Recommend a crop <ArrowRight size={16} /></>}
          </button>
          <p className="form-note">
            Model confidence is a statistical probability from the training data, not a guarantee of market or
            agronomic success.
          </p>
        </form>

        <div className="result-column">
          {result ? (
            <article className="panel result-panel">
              <div className="result-hero">
                <span className="result-icon"><Sparkles size={22} /></span>
                <div>
                  <p className="eyebrow">Recommended crop</p>
                  <h2>{result.recommended_crop}</h2>
                  <p>{formatPercent(result.confidence)} confidence · {result.model_name} v{result.model_version}</p>
                </div>
              </div>
              <div className="chart-wrap chart-short">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 20, top: 5, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e6e8e2" horizontal={false} />
                    <XAxis type="number" domain={[0, 100]} tickLine={false} axisLine={false} tick={{ fontSize: 12 }} />
                    <YAxis type="category" dataKey="crop" width={76} tickLine={false} axisLine={false} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(value) => `${value}%`} contentStyle={{ borderRadius: 12, border: "1px solid #e3e7de" }} />
                    <Bar dataKey="confidence" fill="#2f7d5b" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="result-copy">
                <h3>How to read this</h3>
                <p>{result.explanation}</p>
              </div>
              <div className="factor-list">
                {result.top_predictions.map((item) => (
                  <div key={item.crop || item.label}>
                    <span>{item.crop || item.label}</span>
                    <strong>{formatPercent(item.confidence)}</strong>
                  </div>
                ))}
              </div>
              {result.model_details?.metrics?.accuracy ? (
                <div className="metric-strip">
                  <div><span>Holdout accuracy</span><strong>{formatPercent(Number(result.model_details.metrics.accuracy))}</strong></div>
                  <div><span>Algorithm</span><strong>{titleCase(result.model_details.algorithm)}</strong></div>
                </div>
              ) : null}
            </article>
          ) : (
            <article className="panel">
              <EmptyState
                icon={Leaf}
                title="Your recommendation will appear here"
                description="Enter the field signals and run the model to see the leading crop classes and confidence."
              />
            </article>
          )}

          <article className="panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">History</p>
                <h2>Recent recommendations</h2>
              </div>
            </div>
            {history.length ? (
              <div className="mini-list">
                {history.slice(0, 6).map((item) => (
                  <button
                    className="mini-row mini-row-button"
                    type="button"
                    key={item.id}
                    onClick={() => setResult(item)}
                  >
                    <div>
                      <strong>{item.recommended_crop}</strong>
                      <span>{formatDate(item.created_at)} · {formatPercent(item.confidence)} confidence</span>
                    </div>
                    <Sprout size={17} />
                  </button>
                ))}
              </div>
            ) : (
              <p className="muted-copy">No recommendations have been recorded yet.</p>
            )}
          </article>
        </div>
      </section>
    </div>
  );
}
