import { CloudRain, Droplets, RefreshCw, Sun, Waves } from "lucide-react";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { api, getErrorMessage } from "../lib/api";
import { formatDate, formatNumber, titleCase } from "../lib/format";
import type {
  Crop,
  Farm,
  IrrigationRecommendation,
  Paginated,
  WeatherSnapshot,
} from "../types/api";

const initialForm = {
  crop: "",
  crop_stage: "Vegetative",
  soil_moisture_percent: "35",
  temperature_c: "28",
  rainfall_mm: "0",
  area_hectares: "1",
};

export function IrrigationPage() {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [farm, setFarm] = useState("");
  const [weather, setWeather] = useState<WeatherSnapshot | null>(null);
  const [history, setHistory] = useState<IrrigationRecommendation[]>([]);
  const [result, setResult] = useState<IrrigationRecommendation | null>(null);
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const loadWeather = async (farmId: string) => {
    if (!farmId) {
      setWeather(null);
      return;
    }
    try {
      const response = await api.get<WeatherSnapshot>(`/weather/latest/?farm=${farmId}`);
      setWeather(response.data);
      setForm((current) => ({
        ...current,
        temperature_c: String(response.data.temperature_c),
        rainfall_mm: String(response.data.rainfall_mm),
      }));
    } catch {
      setWeather(null);
    }
  };

  useEffect(() => {
    Promise.all([
      api.get<Paginated<Farm>>("/farms/"),
      api.get<Paginated<Crop>>("/crops/"),
      api.get<Paginated<IrrigationRecommendation>>("/irrigation-recommendations/"),
    ])
      .then(async ([farmResponse, cropResponse, historyResponse]) => {
        setFarms(farmResponse.data.results);
        setCrops(cropResponse.data.results);
        setHistory(historyResponse.data.results);
        if (farmResponse.data.results[0]) {
          const firstFarm = farmResponse.data.results[0];
          setFarm(String(firstFarm.id));
          setForm((current) => ({ ...current, area_hectares: String(firstFarm.area_hectares) }));
          await loadWeather(String(firstFarm.id));
        }
      })
      .catch((loadError) => setError(getErrorMessage(loadError)));
  }, []);

  const handleFarmChange = async (farmId: string) => {
    setFarm(farmId);
    const selectedFarm = farms.find((item) => String(item.id) === farmId);
    if (selectedFarm) {
      setForm((current) => ({ ...current, area_hectares: String(selectedFarm.area_hectares) }));
    }
    await loadWeather(farmId);
  };

  const update = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const handleRefreshWeather = async () => {
    if (!farm) return;
    setRefreshing(true);
    setError("");
    try {
      const response = await api.post<WeatherSnapshot>("/weather/refresh/", { farm: Number(farm) });
      setWeather(response.data);
      setForm((current) => ({
        ...current,
        temperature_c: String(response.data.temperature_c),
        rainfall_mm: String(response.data.rainfall_mm),
      }));
    } catch (refreshError) {
      setError(getErrorMessage(refreshError));
    } finally {
      setRefreshing(false);
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!farm) {
      setError("Select a farm first.");
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      const response = await api.post<IrrigationRecommendation>("/irrigation-recommendations/", {
        farm: Number(farm),
        crop: form.crop ? Number(form.crop) : null,
        crop_stage: form.crop_stage,
        soil_moisture_percent: Number(form.soil_moisture_percent),
        temperature_c: Number(form.temperature_c),
        rainfall_mm: Number(form.rainfall_mm),
        area_hectares: Number(form.area_hectares),
      });
      setResult(response.data);
      const refreshed = await api.get<Paginated<IrrigationRecommendation>>("/irrigation-recommendations/");
      setHistory(refreshed.data.results);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeader
        title="Irrigation planning"
        subtitle="Combine the latest weather snapshot with soil moisture, crop stage and field area to schedule water."
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <div className="toolbar">
        <label className="field toolbar-field">
          <span>Active farm</span>
          <select value={farm} onChange={(event) => handleFarmChange(event.target.value)}>
            {farms.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
          </select>
        </label>
        <button type="button" className="button button-secondary" onClick={handleRefreshWeather} disabled={refreshing || !farm}>
          {refreshing ? <Spinner label="Refreshing" /> : <><RefreshCw size={16} /> Refresh weather</>}
        </button>
      </div>

      <section className="weather-strip">
        <article className="weather-card">
          <Sun size={19} />
          <div><span>Temperature</span><strong>{weather ? `${formatNumber(weather.temperature_c, 1)}°C` : "—"}</strong></div>
        </article>
        <article className="weather-card">
          <Droplets size={19} />
          <div><span>Humidity</span><strong>{weather ? `${formatNumber(weather.humidity_percent, 0)}%` : "—"}</strong></div>
        </article>
        <article className="weather-card">
          <CloudRain size={19} />
          <div><span>Rainfall</span><strong>{weather ? `${formatNumber(weather.rainfall_mm, 1)} mm` : "—"}</strong></div>
        </article>
        <article className="weather-card">
          <Waves size={19} />
          <div><span>Condition</span><strong>{weather ? titleCase(weather.condition) : "No snapshot"}</strong></div>
        </article>
      </section>
      {weather ? (
        <p className="data-note">
          {weather.data_status} · fetched {formatDate(weather.fetched_at)}.
          {weather.is_sample_data ? " Configure a weather API key for live provider data." : ""}
        </p>
      ) : null}

      <section className="workspace-grid">
        <form className="panel form-panel" onSubmit={handleSubmit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Water balance</p>
              <h2>Irrigation inputs</h2>
            </div>
            <Droplets size={19} className="panel-icon" />
          </div>
          <label className="field">
            <span>Crop (optional)</span>
            <select value={form.crop} onChange={(event) => update("crop", event.target.value)}>
              <option value="">General crop plan</option>
              {crops.map((crop) => <option value={crop.id} key={crop.id}>{crop.name}</option>)}
            </select>
          </label>
          <label className="field">
            <span>Crop stage</span>
            <select value={form.crop_stage} onChange={(event) => update("crop_stage", event.target.value)}>
              {["Land preparation", "Sowing", "Vegetative", "Flowering", "Fruiting", "Maturity"].map((stage) => (
                <option value={stage} key={stage}>{stage}</option>
              ))}
            </select>
          </label>
          <div className="form-grid">
            <label className="field"><span>Soil moisture (%)</span><input type="number" min="0" max="100" step="0.1" value={form.soil_moisture_percent} onChange={(event) => update("soil_moisture_percent", event.target.value)} required /></label>
            <label className="field"><span>Area (ha)</span><input type="number" min="0.001" step="0.01" value={form.area_hectares} onChange={(event) => update("area_hectares", event.target.value)} required /></label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Temperature (°C)</span><input type="number" step="0.1" value={form.temperature_c} onChange={(event) => update("temperature_c", event.target.value)} required /></label>
            <label className="field"><span>Rainfall (mm)</span><input type="number" min="0" step="0.1" value={form.rainfall_mm} onChange={(event) => update("rainfall_mm", event.target.value)} required /></label>
          </div>
          <button type="submit" className="button button-primary button-block" disabled={submitting || !farm}>
            {submitting ? <Spinner label="Scheduling water" /> : <>Plan irrigation <Droplets size={16} /></>}
          </button>
          <p className="form-note">
            The engine estimates reference evapotranspiration, crop demand, effective rainfall and soil-moisture
            deficit, then spreads the net requirement over a simple schedule.
          </p>
        </form>

        <div className="result-column">
          {result ? (
            <article className="panel result-panel">
              <div className="result-hero">
                <span className="result-icon result-icon-blue"><Droplets size={22} /></span>
                <div>
                  <p className="eyebrow">Water requirement</p>
                  <h2>{formatNumber(result.recommended_total_liters, 0)} L</h2>
                  <p>{formatNumber(result.net_water_requirement_mm, 1)} mm net · every {formatNumber(result.frequency_days)} day(s)</p>
                </div>
              </div>
              <div className="metric-strip metric-strip-three">
                <div><span>Per hectare</span><strong>{formatNumber(result.recommended_liters_per_hectare, 0)} L</strong></div>
                <div><span>ET₀</span><strong>{formatNumber(result.reference_et0_mm_day, 2)} mm</strong></div>
                <div><span>Crop coefficient</span><strong>{formatNumber(result.crop_coefficient, 2)}</strong></div>
              </div>
              <div className="result-copy">
                <h3>Schedule</h3>
                <div className="schedule-list">
                  {result.schedule.map((item) => (
                    <div key={`${item.date}-${item.liters}`} className="schedule-row">
                      <div><strong>{formatDate(item.date)}</strong><span>{item.note}</span></div>
                      <span>{formatNumber(item.liters, 0)} L · {formatNumber(item.millimeters, 1)} mm</span>
                    </div>
                  ))}
                </div>
              </div>
              <p className="form-note">{result.notes}</p>
            </article>
          ) : (
            <article className="panel">
              <EmptyState
                icon={Droplets}
                title="No irrigation plan yet"
                description="Confirm the field signals and generate a water schedule for the active farm."
              />
            </article>
          )}

          <article className="panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">History</p>
                <h2>Recent plans</h2>
              </div>
            </div>
            {history.length ? (
              <div className="mini-list">
                {history.slice(0, 6).map((item) => (
                  <button type="button" className="mini-row mini-row-button" key={item.id} onClick={() => setResult(item)}>
                    <div>
                      <strong>{item.farm_name} · {formatNumber(item.recommended_total_liters, 0)} L</strong>
                      <span>{item.crop_name || "General"} · {formatDate(item.created_at)}</span>
                    </div>
                    <span className="mono-chip">{formatNumber(item.frequency_days)}d</span>
                  </button>
                ))}
              </div>
            ) : (
              <p className="muted-copy">No irrigation plans recorded yet.</p>
            )}
          </article>
        </div>
      </section>
    </div>
  );
}
