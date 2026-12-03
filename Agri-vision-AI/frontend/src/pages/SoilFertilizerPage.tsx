import { Beaker, FlaskConical, Leaf, Sprout } from "lucide-react";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { api, getErrorMessage } from "../lib/api";
import { formatDate, formatNumber, titleCase } from "../lib/format";
import type {
  Farm,
  FertilizerRecommendation,
  Paginated,
  SoilTest,
} from "../types/api";

const initialSoil = {
  sampled_on: new Date().toISOString().slice(0, 10),
  source: "MANUAL",
  lab_name: "",
  soil_ph: "6.8",
  nitrogen: "80",
  phosphorus: "42",
  potassium: "65",
  organic_carbon: "",
  moisture_percent: "",
  electrical_conductivity: "",
  notes: "",
};

export function SoilFertilizerPage() {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [farm, setFarm] = useState("");
  const [soilTests, setSoilTests] = useState<SoilTest[]>([]);
  const [soilForm, setSoilForm] = useState(initialSoil);
  const [soilResult, setSoilResult] = useState<SoilTest | null>(null);
  const [fertSoilTest, setFertSoilTest] = useState("");
  const [fertResult, setFertResult] = useState<FertilizerRecommendation | null>(null);
  const [error, setError] = useState("");
  const [soilSubmitting, setSoilSubmitting] = useState(false);
  const [fertSubmitting, setFertSubmitting] = useState(false);

  const loadSoilTests = async (farmId: string) => {
    if (!farmId) {
      setSoilTests([]);
      return;
    }
    const response = await api.get<Paginated<SoilTest>>(`/soil-tests/?farm=${farmId}`);
    setSoilTests(response.data.results);
    if (response.data.results[0]) {
      setFertSoilTest(String(response.data.results[0].id));
      setSoilResult(response.data.results[0]);
    }
  };

  useEffect(() => {
    api
      .get<Paginated<Farm>>("/farms/")
      .then(async (response) => {
        setFarms(response.data.results);
        if (response.data.results[0]) {
          const firstFarm = String(response.data.results[0].id);
          setFarm(firstFarm);
          await loadSoilTests(firstFarm);
        }
      })
      .catch((loadError) => setError(getErrorMessage(loadError)));
  }, []);

  const handleFarmChange = async (farmId: string) => {
    setFarm(farmId);
    setSoilResult(null);
    setFertResult(null);
    setFertSoilTest("");
    try {
      await loadSoilTests(farmId);
    } catch (loadError) {
      setError(getErrorMessage(loadError));
    }
  };

  const updateSoil = (field: keyof typeof soilForm, value: string) => {
    setSoilForm((current) => ({ ...current, [field]: value }));
  };

  const handleSoilSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!farm) {
      setError("Select a farm first.");
      return;
    }
    setError("");
    setSoilSubmitting(true);
    try {
      const response = await api.post<SoilTest>("/soil-tests/", {
        farm: Number(farm),
        sampled_on: soilForm.sampled_on,
        source: soilForm.source,
        lab_name: soilForm.lab_name,
        soil_ph: Number(soilForm.soil_ph),
        nitrogen: Number(soilForm.nitrogen),
        phosphorus: Number(soilForm.phosphorus),
        potassium: Number(soilForm.potassium),
        organic_carbon: soilForm.organic_carbon ? Number(soilForm.organic_carbon) : null,
        moisture_percent: soilForm.moisture_percent ? Number(soilForm.moisture_percent) : null,
        electrical_conductivity: soilForm.electrical_conductivity
          ? Number(soilForm.electrical_conductivity)
          : null,
        notes: soilForm.notes,
      });
      setSoilResult(response.data);
      setFertSoilTest(String(response.data.id));
      await loadSoilTests(farm);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSoilSubmitting(false);
    }
  };

  const handleFertilizerSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!farm) {
      setError("Select a farm first.");
      return;
    }
    setError("");
    setFertSubmitting(true);
    try {
      const response = await api.post<FertilizerRecommendation>("/fertilizer-recommendations/", {
        farm: Number(farm),
        soil_test: fertSoilTest ? Number(fertSoilTest) : null,
      });
      setFertResult(response.data);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setFertSubmitting(false);
    }
  };

  const assessment = soilResult?.assessment;

  return (
    <div className="page-stack">
      <PageHeader
        title="Soil & nutrition"
        subtitle="Record soil chemistry, review nutrient status and translate it into a fertilizer plan."
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <div className="toolbar">
        <label className="field toolbar-field">
          <span>Active farm</span>
          <select value={farm} onChange={(event) => handleFarmChange(event.target.value)}>
            {farms.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
          </select>
        </label>
        {soilTests.length ? (
          <span className="toolbar-count">Latest sample: {formatDate(soilTests[0].sampled_on)}</span>
        ) : (
          <span className="toolbar-count">No soil samples for this farm</span>
        )}
      </div>

      <section className="workspace-grid">
        <form className="panel form-panel" onSubmit={handleSoilSubmit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Soil chemistry</p>
              <h2>New soil test</h2>
            </div>
            <FlaskConical size={19} className="panel-icon" />
          </div>
          <div className="form-grid">
            <label className="field"><span>Sample date</span><input type="date" value={soilForm.sampled_on} onChange={(event) => updateSoil("sampled_on", event.target.value)} required /></label>
            <label className="field">
              <span>Source</span>
              <select value={soilForm.source} onChange={(event) => updateSoil("source", event.target.value)}>
                <option value="MANUAL">Manual entry</option>
                <option value="LAB">Laboratory</option>
                <option value="SENSOR">Sensor</option>
                <option value="EXTENSION">Extension service</option>
              </select>
            </label>
          </div>
          <label className="field"><span>Laboratory name</span><input value={soilForm.lab_name} onChange={(event) => updateSoil("lab_name", event.target.value)} /></label>
          <div className="form-grid">
            <label className="field"><span>pH</span><input type="number" min="0" max="14" step="0.1" value={soilForm.soil_ph} onChange={(event) => updateSoil("soil_ph", event.target.value)} required /></label>
            <label className="field"><span>Organic carbon (%)</span><input type="number" min="0" step="0.01" value={soilForm.organic_carbon} onChange={(event) => updateSoil("organic_carbon", event.target.value)} /></label>
          </div>
          <div className="form-grid form-grid-three">
            <label className="field"><span>Nitrogen</span><input type="number" min="0" step="0.1" value={soilForm.nitrogen} onChange={(event) => updateSoil("nitrogen", event.target.value)} required /></label>
            <label className="field"><span>Phosphorus</span><input type="number" min="0" step="0.1" value={soilForm.phosphorus} onChange={(event) => updateSoil("phosphorus", event.target.value)} required /></label>
            <label className="field"><span>Potassium</span><input type="number" min="0" step="0.1" value={soilForm.potassium} onChange={(event) => updateSoil("potassium", event.target.value)} required /></label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Moisture (%)</span><input type="number" min="0" max="100" step="0.1" value={soilForm.moisture_percent} onChange={(event) => updateSoil("moisture_percent", event.target.value)} /></label>
            <label className="field"><span>EC (dS/m)</span><input type="number" min="0" step="0.01" value={soilForm.electrical_conductivity} onChange={(event) => updateSoil("electrical_conductivity", event.target.value)} /></label>
          </div>
          <label className="field"><span>Notes</span><textarea rows={2} value={soilForm.notes} onChange={(event) => updateSoil("notes", event.target.value)} /></label>
          <button type="submit" className="button button-primary button-block" disabled={soilSubmitting}>
            {soilSubmitting ? <Spinner label="Assessing soil" /> : <>Save and assess <ArrowRightIcon /></>}
          </button>
        </form>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Soil assessment</p>
              <h2>{soilResult ? `Sample ${formatDate(soilResult.sampled_on)}` : "Latest sample"}</h2>
            </div>
            <Beaker size={19} className="panel-icon" />
          </div>
          {soilResult && assessment ? (
            <>
              <div className="score-ring">
                <strong>{formatNumber(assessment.overall_score, 0)}</strong>
                <span>overall score</span>
              </div>
              <div className="factor-list">
                <div><span>pH · {titleCase(assessment.ph?.status || "")}</span><strong>{soilResult.soil_ph}</strong></div>
                {Object.entries(assessment.nutrients || {}).map(([nutrient, value]) => (
                  <div key={nutrient}>
                    <span>{titleCase(nutrient)} · {titleCase(value.status)}</span>
                    <strong>{formatNumber(value.value, 1)}</strong>
                  </div>
                ))}
                <div><span>Organic carbon · {titleCase(assessment.organic_carbon?.status || "Unknown")}</span><strong>{soilResult.organic_carbon ?? "—"}</strong></div>
              </div>
              <div className="result-copy">
                <h3>Findings</h3>
                <ul className="guidance-list">
                  {(assessment.findings || []).map((finding) => <li key={finding}>{finding}</li>)}
                </ul>
              </div>
              <p className="form-note">{assessment.disclaimer}</p>
            </>
          ) : (
            <EmptyState
              icon={FlaskConical}
              title="No assessment yet"
              description="Save a soil test for the active farm to see pH, nutrient status and guidance."
            />
          )}
        </article>
      </section>

      <section className="workspace-grid">
        <form className="panel form-panel" onSubmit={handleFertilizerSubmit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Nutrient plan</p>
              <h2>Fertilizer recommendation</h2>
            </div>
            <Leaf size={19} className="panel-icon" />
          </div>
          <label className="field">
            <span>Soil test basis</span>
            <select value={fertSoilTest} onChange={(event) => setFertSoilTest(event.target.value)}>
              <option value="">Use latest sample automatically</option>
              {soilTests.map((test) => (
                <option value={test.id} key={test.id}>
                  {formatDate(test.sampled_on)} · pH {test.soil_ph} · N {test.nitrogen}
                </option>
              ))}
            </select>
          </label>
          {fertSoilTest ? (
            <p className="form-note">The recommendation will reuse the selected sample's nutrients, pH and organic carbon for the active farm.</p>
          ) : (
            <p className="form-note">No sample selected. Add a soil test first, or the backend will use the latest sample for this farm.</p>
          )}
          <button type="submit" className="button button-primary button-block" disabled={fertSubmitting || !farm}>
            {fertSubmitting ? <Spinner label="Building plan" /> : <>Recommend fertilizer <Sprout size={16} /></>}
          </button>
          <p className="form-note">
            Fertilizer guidance is agronomic decision support. Confirm product choice, dose and timing with a local
            extension officer, especially where regulations apply.
          </p>
        </form>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Nutrition result</p>
              <h2>{fertResult ? fertResult.farm_name : "No plan yet"}</h2>
            </div>
            <Leaf size={19} className="panel-icon" />
          </div>
          {fertResult ? (
            <>
              <div className="factor-list">
                {fertResult.deficiencies.map((item) => (
                  <div key={item.nutrient}>
                    <span>{titleCase(item.nutrient)} · {titleCase(item.status)}</span>
                    <strong>{formatNumber(item.current, 1)} / {formatNumber(item.target, 1)}</strong>
                  </div>
                ))}
              </div>
              <div className="result-copy">
                <h3>Recommended actions</h3>
                <ul className="guidance-list">
                  {fertResult.recommendations.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              {Object.keys(fertResult.estimated_quantities || {}).length ? (
                <div className="result-copy">
                  <h3>Estimated quantities</h3>
                  <div className="factor-list">
                    {Object.entries(fertResult.estimated_quantities).map(([key, value]) => (
                      <div key={key}><span>{titleCase(key)}</span><strong>{String(value)}</strong></div>
                    ))}
                  </div>
                </div>
              ) : null}
              <p className="form-note">{fertResult.disclaimer}</p>
            </>
          ) : (
            <EmptyState
              icon={Leaf}
              title="No nutrient plan"
              description="Use the latest soil sample to generate fertilizer guidance for the active farm."
            />
          )}
        </article>
      </section>
    </div>
  );
}

function ArrowRightIcon() {
  return <span aria-hidden>→</span>;
}
