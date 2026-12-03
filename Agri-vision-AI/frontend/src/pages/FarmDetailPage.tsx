import {
  ArrowLeft,
  CalendarDays,
  Droplets,
  FlaskConical,
  IndianRupee,
  MapPin,
  Ruler,
  Sprout,
  Wallet,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { LoadingScreen } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { api, getErrorMessage } from "../lib/api";
import { formatCurrency, formatDate, formatNumber, titleCase } from "../lib/format";
import type { FarmDashboard } from "../types/api";

export function FarmDetailPage() {
  const { id } = useParams();
  const [data, setData] = useState<FarmDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<FarmDashboard>(`/farms/${id}/dashboard/`)
      .then((response) => setData(response.data))
      .catch((loadError) => setError(getErrorMessage(loadError)))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <LoadingScreen label="Loading farm dashboard" />;
  if (!data) {
    return (
      <>
        <PageHeader title="Farm dashboard" />
        <ErrorBanner message={error || "Farm not found."} />
        <Link to="/farms" className="button button-secondary">Back to farms</Link>
      </>
    );
  }

  const { farm } = data;
  const expenseTotal = data.expenses.reduce((sum, item) => sum + Number(item.amount), 0);
  const revenueTotal = data.revenue.reduce((sum, item) => sum + Number(item.amount), 0);

  return (
    <div className="page-stack">
      <PageHeader
        title={farm.name}
        subtitle={`${farm.location_name} · ${farm.owner_name}`}
        actions={<Link to="/farms" className="button button-secondary"><ArrowLeft size={16} /> All farms</Link>}
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="stat-grid">
        <StatCard icon={Ruler} label="Field area" value={`${formatNumber(farm.area_hectares, 2)} ha`} hint={farm.soil_type_display} />
        <StatCard icon={Droplets} label="Irrigation" value={farm.irrigation_type_display} hint={farm.water_source || "Water source not recorded"} tone="blue" />
        <StatCard icon={IndianRupee} label="Recent revenue" value={formatCurrency(revenueTotal, true)} hint={`${formatCurrency(expenseTotal, true)} recent expenses`} tone="amber" />
        <StatCard icon={FlaskConical} label="Soil tests" value={formatNumber(data.soil_tests.length)} hint={`${data.crop_history.length} crop-history records`} tone="rose" />
      </section>

      <section className="dashboard-grid dashboard-grid-main">
        <article className="panel panel-span-2">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Field profile</p>
              <h2>Farm details</h2>
            </div>
            <Sprout size={19} className="panel-icon" />
          </div>
          <div className="detail-grid">
            <div><span>Location</span><strong><MapPin size={14} /> {farm.location_name}</strong></div>
            <div><span>Ownership</span><strong>{titleCase(farm.ownership_type)}</strong></div>
            <div><span>Established</span><strong><CalendarDays size={14} /> {formatDate(farm.established_date)}</strong></div>
            <div><span>Coordinates</span><strong>{farm.latitude && farm.longitude ? `${farm.latitude}, ${farm.longitude}` : "Not recorded"}</strong></div>
            <div><span>Water source</span><strong>{farm.water_source || "Not recorded"}</strong></div>
            <div><span>Status</span><strong>{farm.is_active ? "Active" : "Inactive"}</strong></div>
          </div>
          {farm.notes ? <p className="detail-note">{farm.notes}</p> : null}
        </article>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Recent soil</p>
              <h2>Latest samples</h2>
            </div>
            <FlaskConical size={19} className="panel-icon" />
          </div>
          {data.soil_tests.length ? (
            <div className="mini-list">
              {data.soil_tests.map((test) => (
                <div key={test.id} className="mini-row">
                  <div>
                    <strong>{formatDate(test.sampled_on)}</strong>
                    <span>{test.source_label}</span>
                  </div>
                  <span className="mono-chip">pH {test.soil_ph}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="muted-copy">No soil tests recorded for this farm.</p>
          )}
        </article>
      </section>

      <section className="dashboard-grid dashboard-grid-secondary">
        <article className="panel panel-span-2">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Production history</p>
              <h2>Crop records</h2>
            </div>
            <Link to="/crop-advisor" className="text-link">Recommend a crop</Link>
          </div>
          {data.crop_history.length ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Crop</th>
                    <th>Season</th>
                    <th>Year</th>
                    <th>Area</th>
                    <th>Yield</th>
                    <th>Production</th>
                  </tr>
                </thead>
                <tbody>
                  {data.crop_history.map((record) => (
                    <tr key={record.id}>
                      <td><strong>{record.crop_name}</strong><span className="table-sub">{titleCase(record.crop_category)}</span></td>
                      <td>{titleCase(record.season)}</td>
                      <td>{record.year}</td>
                      <td>{formatNumber(record.area_hectares, 2)} ha</td>
                      <td>{record.yield_amount ? `${formatNumber(record.yield_amount, 2)} t/ha` : "—"}</td>
                      <td>{record.production_amount ? `${formatNumber(record.production_amount, 2)} t` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState icon={Sprout} title="No crop history" description="Crop records will appear here when added through the farms API." />
          )}
        </article>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Recent money</p>
              <h2>Farm ledger</h2>
            </div>
            <Wallet size={19} className="panel-icon" />
          </div>
          <div className="ledger-totals">
            <div>
              <span>Expenses</span>
              <strong>{formatCurrency(expenseTotal, true)}</strong>
            </div>
            <div>
              <span>Revenue</span>
              <strong>{formatCurrency(revenueTotal, true)}</strong>
            </div>
          </div>
          <div className="mini-list">
            {data.expenses.map((expense) => (
              <div key={`expense-${expense.id}`} className="mini-row">
                <div><strong>{titleCase(expense.category)}</strong><span>{formatDate(expense.expense_date)}</span></div>
                <span className="amount-negative">−{formatCurrency(expense.amount, true)}</span>
              </div>
            ))}
            {data.revenue.map((revenue) => (
              <div key={`revenue-${revenue.id}`} className="mini-row">
                <div><strong>Sale</strong><span>{formatDate(revenue.revenue_date)}</span></div>
                <span className="amount-positive">+{formatCurrency(revenue.amount, true)}</span>
              </div>
            ))}
            {!data.expenses.length && !data.revenue.length ? (
              <p className="muted-copy">No ledger entries yet.</p>
            ) : null}
          </div>
          <Link to="/finance" className="text-link model-link">Open finance</Link>
        </article>
      </section>
    </div>
  );
}
