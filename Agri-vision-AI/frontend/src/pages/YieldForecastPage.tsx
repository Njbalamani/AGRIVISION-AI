import { ArrowRight, TrendingUp } from "lucide-react";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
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
import { formatDate, formatNumber, formatPercent, titleCase } from "../lib/format";
import type { Farm, Paginated, YieldPrediction } from "../types/api";

const currentYear = new Date().getFullYear();

const initialForm = {
  farm: "",
  crop_name: "Rice",
  season: "Kharif",
  state: "Maharashtra",
  year: String(currentYear),
  area_hectares: "1",
  rainfall: "220",
  temperature: "27",
  humidity: "75",
  nitrogen: "90",
  phosphorus: "45",
  potassium: "60",
  soil_ph: "6.8",
  fertilizer: "160",
  pesticide: "20",
  historical_yield: "",
};

export function YieldForecastPage() {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [history, setHistory] = useState<YieldPrediction[]>([]);
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState<YieldPrediction | null>(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    Promise.all([
      api.get<Paginated<Farm>>("/farms/"),
      api.get<Paginated<YieldPrediction>>("/yield-predictions/"),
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
      const response = await api.post<YieldPrediction>("/yield-predictions/", {
        farm: form.farm ? Number(form.farm) : null,
        crop_name: form.crop_name,
        season: form.season,
        state: form.state,
        year: Number(form.year),
        area_hectares: Number(form.area_hectares),
        rainfall: Number(form.rainfall),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        nitrogen: Number(form.nitrogen),
        phosphorus: Number(form.phosphorus),
        potassium: Number(form.potassium),
        soil_ph: Number(form.soil_ph),
        fertilizer: Number(form.fertilizer),
        pesticide: Number(form.pesticide),
        historical_yield: form.historical_yield ? Number(form.historical_yield) : null,
      });
      setResult(response.data);
      const refreshed = await api.get<Paginated<YieldPrediction>>("/yield-predictions/");
      setHistory(refreshed.data.results);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  const comparison = result
    ? [
        {
          name: "Forecast",
          value: Number(result.predicted_yield),
        },
        ...(result.historical_yield
          ? [{ name: "Historical", value: Number(result.historical_yield) }]
          : []),
      ]
    : [];

  const r2 = result?.model_metrics?.r2;

  return (
    <div className="page-stack">
      <PageHeader
        title="Yield forecast"
        subtitle="Estimate production from weather, soil nutrients, management inputs and historical yield signals."
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="workspace-grid workspace-grid-wide">
        <form className="panel form-panel" onSubmit={handleSubmit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Prediction inputs</p>
              <h2>Field and season profile</h2>
            </div>
            <TrendingUp size={19} className="panel-icon" />
          </div>

          <div className="form-grid">
            <label className="field">
              <span>Farm (optional)</span>
              <select value={form.farm} onChange={(event) => update("farm", event.target.value)}>
                <option value="">No farm selected</option>
                {farms.map((farm) => <option value={farm.id} key={farm.id}>{farm.name}</option>)}
              </select>
            </label>
            <label className="field">
              <span>Crop</span>
              <input value={form.crop_name} onChange={(event) => update("crop_name", event.target.value)} required />
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Season</span>
              <select value={form.season} onChange={(event) => update("season", event.target.value)}>
                {["Kharif", "Rabi", "Summer", "Whole Year", "Autumn", "Winter"].map((season) => (
                  <option value={season} key={season}>{season}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>State</span>
              <input value={form.state} onChange={(event) => update("state", event.target.value)} required />
            </label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Year</span><input type="number" min="1997" max="2100" value={form.year} onChange={(event) => update("year", event.target.value)} required /></label>
            <label className="field"><span>Area (ha)</span><input type="number" min="0.001" step="0.01" value={form.area_hectares} onChange={(event) => update("area_hectares", event.target.value)} required /></label>
          </div>

          <p className="form-section-label">Weather</p>
          <div className="form-grid form-grid-three">
            <label className="field"><span>Rainfall (mm)</span><input type="number" step="0.1" value={form.rainfall} onChange={(event) => update("rainfall", event.target.value)} required /></label>
            <label className="field"><span>Temp (°C)</span><input type="number" step="0.1" value={form.temperature} onChange={(event) => update("temperature", event.target.value)} required /></label>
            <label className="field"><span>Humidity (%)</span><input type="number" step="0.1" value={form.humidity} onChange={(event) => update("humidity", event.target.value)} required /></label>
          </div>

          <p className="form-section-label">Soil nutrients</p>
          <div className="form-grid form-grid-three">
            <label className="field"><span>Nitrogen</span><input type="number" step="0.1" value={form.nitrogen} onChange={(event) => update("nitrogen", event.target.value)} required /></label>
            <label className="field"><span>Phosphorus</span><input type="number" step="0.1" value={form.phosphorus} onChange={(event) => update("phosphorus", event.target.value)} required /></label>
            <label className="field"><span>Potassium</span><input type="number" step="0.1" value={form.potassium} onChange={(event) => update("potassium", event.target.value)} required /></label>
          </div>
          <div className="form-grid form-grid-three">
            <label className="field"><span>Soil pH</span><input type="number" min="0" max="14" step="0.1" value={form.soil_ph} onChange={(event) => update("soil_ph", event.target.value)} required /></label>
            <label className="field"><span>Fertilizer</span><input type="number" step="0.1" value={form.fertilizer} onChange={(event) => update("fertilizer", event.target.value)} required /></label>
            <label className="field"><span>Pesticide</span><input type="number" step="0.1" value={form.pesticide} onChange={(event) => update("pesticide", event.target.value)} required /></label>
          </div>
          <label className="field">
            <span>Historical yield (t/ha, optional)</span>
            <input type="number" min="0" step="0.01" value={form.historical_yield} onChange={(event) => update("historical_yield", event.target.value)} placeholder="Helps anchor the estimate" />
          </label>

          <button type="submit" className="button button-primary button-block" disabled={submitting}>
            {submitting ? <Spinner label="Estimating yield" /> : <>Generate forecast <ArrowRight size={16} /></>}
          </button>
        </form>

        <div className="result-column">
          {result ? (
            <article className="panel result-panel">
              <div className="result-hero">
                <span className="result-icon result-icon-amber"><TrendingUp size={22} /></span>
                <div>
                  <p className="eyebrow">Forecast</p>
                  <h2>{formatNumber(result.predicted_yield, 2)} {result.unit}</h2>
                  <p>{result.crop_name} · {result.season} {result.year} · {result.state}</p>
                </div>
              </div>
              {result.confidence_low !== null && result.confidence_high !== null ? (
                <div className="confidence-band">
                  <span>Estimated range</span>
                  <strong>{formatNumber(result.confidence_low, 2)} – {formatNumber(result.confidence_high, 2)} {result.unit}</strong>
                </div>
              ) : null}
              {comparison.length > 1 ? (
                <div className="chart-wrap chart-short">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={comparison} margin={{ top: 10, right: 12, left: -14, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e6e8e2" vertical={false} />
                      <XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fontSize: 12 }} />
                      <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 12 }} />
                      <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid #e3e7de" }} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Bar dataKey="value" name={`t/ha`} fill="#d9903d" radius={[7, 7, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : null}
              {r2 !== undefined ? (
                <div className="metric-strip">
                  <div><span>Model R²</span><strong>{formatNumber(Number(r2), 3)}</strong></div>
                  <div><span>Algorithm</span><strong>{titleCase(result.model_details?.algorithm || "Model")}</strong></div>
                  <div><span>Version</span><strong>{result.model_version}</strong></div>
                </div>
              ) : null}
              <div className="result-copy">
                <h3>Planning note</h3>
                <p>
                  Forecasts are sensitive to the units and values entered. Use the same basis as soil tests and
                  historical records, and treat the result as a planning range rather than a guaranteed harvest.
                </p>
              </div>
            </article>
          ) : (
            <article className="panel">
              <EmptyState
                icon={TrendingUp}
                title="No forecast yet"
                description="Complete the field and season profile to generate a yield estimate and model confidence range."
              />
            </article>
          )}

          <article className="panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">History</p>
                <h2>Recent forecasts</h2>
              </div>
            </div>
            {history.length ? (
              <div className="mini-list">
                {history.slice(0, 6).map((item) => (
                  <button type="button" className="mini-row mini-row-button" key={item.id} onClick={() => setResult(item)}>
                    <div>
                      <strong>{item.crop_name} · {formatNumber(item.predicted_yield, 2)} {item.unit}</strong>
                      <span>{item.season} {item.year} · {formatDate(item.created_at)}</span>
                    </div>
                    <span className="mono-chip">{formatPercent(Number(item.model_metrics?.r2 || 0))}</span>
                  </button>
                ))}
              </div>
            ) : (
              <p className="muted-copy">No yield forecasts recorded yet.</p>
            )}
          </article>
        </div>
      </section>
    </div>
  );
}
