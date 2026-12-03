import { Droplets, MapPin, Plus, Ruler, Search, Sprout, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { LoadingScreen, Spinner } from "../components/LoadingScreen";
import { Modal } from "../components/Modal";
import { PageHeader } from "../components/PageHeader";
import { useAuth } from "../context/AuthContext";
import { api, getErrorMessage } from "../lib/api";
import { formatNumber, titleCase } from "../lib/format";
import type { Farm, FarmerProfile, Paginated } from "../types/api";

const SOIL_TYPES = [
  "CLAY",
  "SANDY",
  "LOAMY",
  "SILTY",
  "PEATY",
  "CHALKY",
  "RED",
  "BLACK",
  "ALLUVIAL",
  "LATERITE",
  "MIXED",
  "OTHER",
];

const IRRIGATION_TYPES = ["RAINFED", "DRIP", "SPRINKLER", "FLOOD", "CANAL", "BOREHOLE", "OTHER"];

const emptyForm = {
  name: "",
  location_name: "",
  area_hectares: "1",
  latitude: "",
  longitude: "",
  soil_type: "LOAMY",
  irrigation_type: "RAINFED",
  water_source: "",
  ownership_type: "OWNED",
  notes: "",
  owner: "",
};

export function FarmsPage() {
  const { user, isAdmin, isPrivileged } = useAuth();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [profiles, setProfiles] = useState<FarmerProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState("");

  const canCreate = isAdmin || user?.role === "FARMER";

  const load = async () => {
    setError("");
    try {
      const response = await api.get<Paginated<Farm>>("/farms/");
      setFarms(response.data.results);
      if (isAdmin) {
        const profileResponse = await api.get<Paginated<FarmerProfile>>("/farmers/");
        setProfiles(profileResponse.data.results);
      }
    } catch (loadError) {
      setError(getErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const filtered = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return farms;
    return farms.filter((farm) =>
      [farm.name, farm.location_name, farm.soil_type_display, farm.irrigation_type_display]
        .join(" ")
        .toLowerCase()
        .includes(needle),
    );
  }, [farms, search]);

  const update = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const openCreate = () => {
    setForm({ ...emptyForm, owner: profiles[0] ? String(profiles[0].id) : "" });
    setModalError("");
    setModalOpen(true);
  };

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setModalError("");
    try {
      const payload: Record<string, unknown> = {
        name: form.name,
        location_name: form.location_name,
        area_hectares: Number(form.area_hectares),
        soil_type: form.soil_type,
        irrigation_type: form.irrigation_type,
        water_source: form.water_source,
        ownership_type: form.ownership_type,
        notes: form.notes,
      };
      if (form.latitude) payload.latitude = Number(form.latitude);
      if (form.longitude) payload.longitude = Number(form.longitude);
      if (isAdmin && form.owner) payload.owner = Number(form.owner);
      await api.post("/farms/", payload);
      setModalOpen(false);
      setForm(emptyForm);
      await load();
    } catch (createError) {
      setModalError(getErrorMessage(createError));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (farm: Farm) => {
    if (!window.confirm(`Delete ${farm.name}? This also removes linked records.`)) return;
    try {
      await api.delete(`/farms/${farm.id}/`);
      setFarms((current) => current.filter((item) => item.id !== farm.id));
    } catch (deleteError) {
      setError(getErrorMessage(deleteError));
    }
  };

  if (loading) return <LoadingScreen label="Loading farms" />;

  return (
    <div className="page-stack">
      <PageHeader
        title="Farm portfolio"
        subtitle="Manage the fields, soil profiles and water systems that feed every recommendation."
        actions={
          canCreate ? (
            <button type="button" className="button button-primary" onClick={openCreate}>
              <Plus size={16} /> Add farm
            </button>
          ) : null
        }
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <div className="toolbar">
        <label className="search-field">
          <Search size={16} />
          <input
            placeholder="Search farm, location, soil or irrigation"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <span className="toolbar-count">{filtered.length} of {farms.length} farms</span>
      </div>

      {filtered.length ? (
        <section className="farm-grid">
          {filtered.map((farm) => (
            <article className="farm-card" key={farm.id}>
              <div className="farm-card-head">
                <span className="farm-avatar"><Sprout size={20} /></span>
                <div>
                  <Link to={`/farms/${farm.id}`}>{farm.name}</Link>
                  <p><MapPin size={13} /> {farm.location_name}</p>
                </div>
                {isPrivileged || user?.role === "FARMER" ? (
                  <button
                    type="button"
                    className="icon-button subtle-danger"
                    onClick={() => handleDelete(farm)}
                    aria-label={`Delete ${farm.name}`}
                  >
                    <Trash2 size={16} />
                  </button>
                ) : null}
              </div>
              <div className="farm-metrics">
                <div>
                  <Ruler size={15} />
                  <span>{formatNumber(farm.area_hectares, 2)} ha</span>
                </div>
                <div>
                  <Droplets size={15} />
                  <span>{farm.irrigation_type_display}</span>
                </div>
              </div>
              <div className="farm-tags">
                <span>{farm.soil_type_display}</span>
                <span>{farm.crop_count} crop records</span>
              </div>
              <Link to={`/farms/${farm.id}`} className="farm-card-link">
                Open farm dashboard
              </Link>
            </article>
          ))}
        </section>
      ) : (
        <EmptyState
          icon={Sprout}
          title={farms.length ? "No farms match that search" : "No farms yet"}
          description={
            farms.length
              ? "Try a different name, location, soil type or irrigation system."
              : "Add the first farm to start using recommendations and field records."
          }
          action={
            canCreate && !farms.length ? (
              <button type="button" className="button button-primary" onClick={openCreate}>
                <Plus size={16} /> Add farm
              </button>
            ) : undefined
          }
        />
      )}

      <Modal
        open={modalOpen}
        title="Add a farm"
        description="This creates the field profile used by all decision-support tools."
        onClose={() => setModalOpen(false)}
        wide
        footer={
          <>
            <button type="button" className="button button-ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="create-farm-form" className="button button-primary" disabled={submitting}>
              {submitting ? <Spinner label="Creating" /> : "Create farm"}
            </button>
          </>
        }
      >
        <ErrorBanner message={modalError} onDismiss={() => setModalError("")} />
        <form id="create-farm-form" className="stack-form" onSubmit={handleCreate}>
          <div className="form-grid">
            <label className="field">
              <span>Farm name</span>
              <input value={form.name} onChange={(event) => update("name", event.target.value)} required />
            </label>
            <label className="field">
              <span>Location</span>
              <input
                value={form.location_name}
                onChange={(event) => update("location_name", event.target.value)}
                required
              />
            </label>
          </div>
          {isAdmin ? (
            <label className="field">
              <span>Farmer owner</span>
              <select value={form.owner} onChange={(event) => update("owner", event.target.value)} required>
                <option value="">Select a farmer</option>
                {profiles.map((profile) => (
                  <option key={profile.id} value={profile.id}>
                    {profile.full_name} · {profile.email}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          <div className="form-grid">
            <label className="field">
              <span>Area in hectares</span>
              <input
                type="number"
                min="0.01"
                step="0.01"
                value={form.area_hectares}
                onChange={(event) => update("area_hectares", event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span>Soil type</span>
              <select value={form.soil_type} onChange={(event) => update("soil_type", event.target.value)}>
                {SOIL_TYPES.map((soil) => (
                  <option value={soil} key={soil}>{titleCase(soil)}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Irrigation system</span>
              <select
                value={form.irrigation_type}
                onChange={(event) => update("irrigation_type", event.target.value)}
              >
                {IRRIGATION_TYPES.map((type) => (
                  <option value={type} key={type}>{titleCase(type)}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Water source</span>
              <input
                value={form.water_source}
                onChange={(event) => update("water_source", event.target.value)}
                placeholder="Borewell, canal, farm pond"
              />
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Latitude</span>
              <input
                type="number"
                step="0.000001"
                value={form.latitude}
                onChange={(event) => update("latitude", event.target.value)}
                placeholder="20.1046"
              />
            </label>
            <label className="field">
              <span>Longitude</span>
              <input
                type="number"
                step="0.000001"
                value={form.longitude}
                onChange={(event) => update("longitude", event.target.value)}
                placeholder="73.9267"
              />
            </label>
          </div>
          <label className="field">
            <span>Notes</span>
            <textarea
              rows={3}
              value={form.notes}
              onChange={(event) => update("notes", event.target.value)}
              placeholder="Field history, access notes, or agronomic context"
            />
          </label>
        </form>
      </Modal>
    </div>
  );
}
