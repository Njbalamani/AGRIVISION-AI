import { CheckCircle2, ScanLine, ShieldAlert, UploadCloud } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { StatusBadge } from "../components/StatusBadge";
import { api, getErrorMessage } from "../lib/api";
import { formatDate, formatPercent } from "../lib/format";
import type { Crop, DiseaseDetection, Farm, Paginated } from "../types/api";

export function DiseaseScanPage() {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [history, setHistory] = useState<DiseaseDetection[]>([]);
  const [farm, setFarm] = useState("");
  const [crop, setCrop] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<DiseaseDetection | null>(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const previewUrl = useRef("");

  useEffect(() => {
    Promise.all([
      api.get<Paginated<Farm>>("/farms/"),
      api.get<Paginated<Crop>>("/crops/?search="),
      api.get<Paginated<DiseaseDetection>>("/disease-detections/"),
    ])
      .then(([farmResponse, cropResponse, historyResponse]) => {
        setFarms(farmResponse.data.results);
        setCrops(cropResponse.data.results);
        setHistory(historyResponse.data.results);
        if (farmResponse.data.results[0]) setFarm(String(farmResponse.data.results[0].id));
      })
      .catch((loadError) => setError(getErrorMessage(loadError)));
    return () => {
      if (previewUrl.current) URL.revokeObjectURL(previewUrl.current);
    };
  }, []);

  const handleFile = (event: ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0] || null;
    setFile(selected);
    setResult(null);
    if (previewUrl.current) URL.revokeObjectURL(previewUrl.current);
    if (selected) {
      previewUrl.current = URL.createObjectURL(selected);
      setPreview(previewUrl.current);
    } else {
      setPreview("");
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) {
      setError("Choose a leaf image first.");
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      const data = new FormData();
      data.append("image", file);
      if (farm) data.append("farm", farm);
      if (crop) data.append("crop", crop);
      const response = await api.post<DiseaseDetection>("/disease-detections/", data);
      setResult(response.data);
      const refreshed = await api.get<Paginated<DiseaseDetection>>("/disease-detections/");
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
        title="Leaf disease scan"
        subtitle="Upload a clear leaf image for benchmark disease screening. Confirm all pesticide decisions locally."
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <div className="notice-banner">
        <ShieldAlert size={19} />
        <p>
          This classifier is trained on lab-style PlantVillage images. It is decision support, not a field-validated
          diagnosis. Confirm uncertain results with an agricultural extension officer or plant clinic.
        </p>
      </div>

      <section className="workspace-grid">
        <form className="panel form-panel" onSubmit={handleSubmit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Image input</p>
              <h2>Scan a leaf</h2>
            </div>
            <ScanLine size={19} className="panel-icon" />
          </div>

          <label className={`upload-zone ${preview ? "upload-zone-filled" : ""}`}>
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleFile} />
            {preview ? (
              <img src={preview} alt="Selected leaf preview" />
            ) : (
              <>
                <span className="upload-icon"><UploadCloud size={24} /></span>
                <strong>Choose a leaf image</strong>
                <span>JPG, PNG or WEBP · up to 8 MB</span>
              </>
            )}
          </label>

          <div className="form-grid">
            <label className="field">
              <span>Farm (optional)</span>
              <select value={farm} onChange={(event) => setFarm(event.target.value)}>
                <option value="">No farm selected</option>
                {farms.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
              </select>
            </label>
            <label className="field">
              <span>Crop (optional)</span>
              <select value={crop} onChange={(event) => setCrop(event.target.value)}>
                <option value="">Let the model classify</option>
                {crops.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
              </select>
            </label>
          </div>
          <button type="submit" className="button button-primary button-block" disabled={submitting || !file}>
            {submitting ? <Spinner label="Analyzing leaf" /> : <>Run disease screen <ScanLine size={16} /></>}
          </button>
          <p className="form-note">
            The model reports the top five classes and confidence. Low-confidence or unusual images should be
            treated as inconclusive.
          </p>
        </form>

        <div className="result-column">
          {result ? (
            <article className="panel result-panel">
              <div className="scan-result-head">
                {result.image_url ? <img src={result.image_url} alt="Scanned leaf" /> : null}
                <div>
                  <p className="eyebrow">Screening result</p>
                  <h2>{result.disease_name || result.predicted_label}</h2>
                  <p>{result.crop_name} · {formatPercent(result.confidence)} confidence</p>
                  <StatusBadge value={result.is_healthy ? "Healthy" : "Diseased"} tone={result.is_healthy ? "green" : "rose"} />
                </div>
              </div>
              <div className="result-copy">
                <h3>Top model classes</h3>
                <div className="factor-list">
                  {result.top_predictions.map((item) => (
                    <div key={item.label}>
                      <span>{item.label?.replace(/_/g, " ")}</span>
                      <strong>{formatPercent(item.confidence)}</strong>
                    </div>
                  ))}
                </div>
              </div>
              <div className="result-copy">
                <h3>Recommended next steps</h3>
                <ul className="guidance-list">
                  {result.recommendations.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
              {result.model_details?.metrics?.test_accuracy ? (
                <div className="metric-strip">
                  <div><span>Holdout accuracy</span><strong>{formatPercent(Number(result.model_details.metrics.test_accuracy))}</strong></div>
                  <div><span>Model</span><strong>{result.model_name}</strong></div>
                </div>
              ) : null}
            </article>
          ) : (
            <article className="panel">
              <EmptyState
                icon={ScanLine}
                title="No scan in this session"
                description="Choose a leaf image and run the model to see the predicted class, confidence and next steps."
              />
            </article>
          )}

          <article className="panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">History</p>
                <h2>Recent leaf scans</h2>
              </div>
              <CheckCircle2 size={19} className="panel-icon" />
            </div>
            {history.length ? (
              <div className="history-grid">
                {history.slice(0, 6).map((item) => (
                  <button type="button" key={item.id} className="history-card" onClick={() => setResult(item)}>
                    {item.image_url ? <img src={item.image_url} alt={item.predicted_label} /> : null}
                    <div>
                      <strong>{item.disease_name || item.predicted_label}</strong>
                      <span>{formatDate(item.created_at)} · {formatPercent(item.confidence)}</span>
                    </div>
                  </button>
                ))}
              </div>
            ) : (
              <p className="muted-copy">No leaf scans recorded yet.</p>
            )}
          </article>
        </div>
      </section>
    </div>
  );
}
