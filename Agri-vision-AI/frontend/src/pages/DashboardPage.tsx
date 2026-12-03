import {
  ArrowUpRight,
  BrainCircuit,
  Droplets,
  FlaskConical,
  IndianRupee,
  Leaf,
  ScanLine,
  Sprout,
  TrendingUp,
  TriangleAlert,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { LoadingScreen } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import { api, getErrorMessage } from "../lib/api";
import {
  formatCurrency,
  formatDateTime,
  formatNumber,
  formatPercent,
  titleCase,
} from "../lib/format";
import type { DashboardData, MLModel } from "../types/api";

const CHART_COLORS = ["#2f7d5b", "#d8973c", "#5688a8", "#a35d4f", "#76936b", "#8b7bb0"];

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [models, setModels] = useState<MLModel[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setError("");
    try {
      const [dashboardResponse, modelResponse] = await Promise.all([
        api.get<DashboardData>("/analytics/dashboard/"),
        api.get<MLModel[]>("/ml-models/active/"),
      ]);
      setData(dashboardResponse.data);
      setModels(modelResponse.data);
    } catch (loadError) {
      setError(getErrorMessage(loadError));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingScreen label="Preparing your field overview" />;
  if (!data) {
    return (
      <>
        <PageHeader title="Field overview" />
        <ErrorBanner message={error || "Dashboard data is unavailable."} />
      </>
    );
  }

  const monthly = data.financials.monthly.map((item) => ({
    ...item,
    label: new Date(`${item.month}-01T00:00:00`).toLocaleDateString("en-IN", { month: "short" }),
  }));
  const cropData = data.crop_distribution.slice(0, 6).map((item) => ({
    name: titleCase(item.name || "Other"),
    count: item.count,
  }));
  const recentRows = [
    ...data.recent.disease_detections.map((item) => ({
      id: `disease-${item.id}`,
      kind: "Disease scan",
      title: `${item.crop_name || "Leaf"} · ${item.disease_name || "Awaiting diagnosis"}`,
      detail: `${formatPercent(item.confidence)} confidence`,
      date: item.created_at,
      tone: item.is_healthy ? "green" : "rose",
      icon: ScanLine,
    })),
    ...data.recent.yield_predictions.map((item) => ({
      id: `yield-${item.id}`,
      kind: "Yield forecast",
      title: `${item.crop_name} · ${formatNumber(item.predicted_yield, 2)} ${item.unit}`,
      detail: `Season ${item.year}`,
      date: item.created_at,
      tone: "blue",
      icon: TrendingUp,
    })),
    ...data.recent.crop_recommendations.map((item) => ({
      id: `crop-${item.id}`,
      kind: "Crop advisor",
      title: item.recommended_crop,
      detail: `${formatPercent(item.confidence)} model confidence`,
      date: item.created_at,
      tone: "amber",
      icon: Leaf,
    })),
  ]
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
    .slice(0, 6);

  return (
    <div className="page-stack">
      <PageHeader
        title="Field overview"
        subtitle={`${data.scope === "all farms" ? "Across all farms" : "Across your farms"} · ${formatNumber(data.farms.total_area_hectares, 2)} hectares under management`}
        actions={
          <button type="button" className="button button-secondary" onClick={load}>
            Refresh data
          </button>
        }
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="stat-grid">
        <StatCard
          icon={Sprout}
          label="Active farms"
          value={formatNumber(data.farms.count)}
          hint={`${formatNumber(data.farms.total_area_hectares, 2)} ha total`}
        />
        <StatCard
          icon={IndianRupee}
          label="Season revenue"
          value={formatCurrency(data.financials.revenue, true)}
          hint={`${formatCurrency(data.financials.profit, true)} net position`}
          tone="amber"
        />
        <StatCard
          icon={ScanLine}
          label="Leaf scans"
          value={formatNumber(data.activity.disease_detections)}
          hint={`${formatNumber(data.activity.diseased_leaf_detections)} flagged for review`}
          tone="blue"
        />
        <StatCard
          icon={TrendingUp}
          label="Average yield forecast"
          value={`${formatNumber(data.averages.yield_prediction, 2)} t/ha`}
          hint={`${formatNumber(data.activity.yield_predictions)} forecasts recorded`}
          tone="rose"
        />
      </section>

      <section className="dashboard-grid dashboard-grid-main">
        <article className="panel panel-span-2">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Cash flow</p>
              <h2>Expenses and revenue by month</h2>
            </div>
            <Link to="/finance" className="text-link">
              Open finance <ArrowUpRight size={15} />
            </Link>
          </div>
          {monthly.length ? (
            <div className="chart-wrap chart-tall">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={monthly} margin={{ top: 10, right: 10, bottom: 0, left: -18 }}>
                  <defs>
                    <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2f7d5b" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#2f7d5b" stopOpacity={0.02} />
                    </linearGradient>
                    <linearGradient id="expenseFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#d8973c" stopOpacity={0.22} />
                      <stop offset="95%" stopColor="#d8973c" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e6e8e2" vertical={false} />
                  <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fill: "#6d756c", fontSize: 12 }} />
                  <YAxis tickLine={false} axisLine={false} tick={{ fill: "#6d756c", fontSize: 12 }} />
                  <Tooltip
                    formatter={(value) => formatCurrency(Number(value))}
                    contentStyle={{ borderRadius: 12, border: "1px solid #e3e7de", boxShadow: "0 14px 40px rgba(31, 52, 40, .12)" }}
                  />
                  <Area type="monotone" dataKey="revenue" stroke="#2f7d5b" strokeWidth={2.5} fill="url(#revenueFill)" />
                  <Area type="monotone" dataKey="expenses" stroke="#d8973c" strokeWidth={2.5} fill="url(#expenseFill)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState
              icon={IndianRupee}
              title="No finance records yet"
              description="Add expenses and revenue to see your seasonal cash-flow picture."
              action={<Link className="button button-secondary" to="/finance">Add records</Link>}
            />
          )}
        </article>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Portfolio</p>
              <h2>Crop mix</h2>
            </div>
            <Sprout size={19} className="panel-icon" />
          </div>
          {cropData.length ? (
            <>
              <div className="chart-wrap chart-donut">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={cropData} dataKey="count" nameKey="name" innerRadius={55} outerRadius={82} paddingAngle={3}>
                      {cropData.map((entry, index) => (
                        <Cell key={entry.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(value) => [`${value} records`, "Crop history"]}
                      contentStyle={{ borderRadius: 12, border: "1px solid #e3e7de" }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="legend-list">
                {cropData.map((item, index) => (
                  <div key={item.name}>
                    <span style={{ background: CHART_COLORS[index % CHART_COLORS.length] }} />
                    <p>{item.name}</p>
                    <strong>{item.count}</strong>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <EmptyState
              icon={Sprout}
              title="Crop history is empty"
              description="Add crop-history records to a farm to build the crop mix."
              action={<Link className="button button-secondary" to="/farms">Open farms</Link>}
            />
          )}
        </article>
      </section>

      <section className="dashboard-grid dashboard-grid-secondary">
        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Signal</p>
              <h2>Model readiness</h2>
            </div>
            <BrainCircuit size={19} className="panel-icon" />
          </div>
          <div className="model-stack">
            {models.map((model) => (
              <div className="model-row" key={model.id}>
                <div>
                  <strong>{model.task.replace(/_/g, " ")}</strong>
                  <span>{model.name} · v{model.version}</span>
                </div>
                <StatusBadge value={model.status} />
              </div>
            ))}
            {!models.length ? (
              <p className="muted-copy">No active model records. Train and sync models to enable predictions.</p>
            ) : null}
          </div>
          <Link to="/models" className="text-link model-link">
            Inspect registry <ArrowUpRight size={15} />
          </Link>
        </article>

        <article className="panel panel-span-2">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Latest activity</p>
              <h2>What changed in the workspace</h2>
            </div>
          </div>
          {recentRows.length ? (
            <div className="activity-list">
              {recentRows.map((row) => {
                const Icon = row.icon;
                return (
                  <div className="activity-row" key={row.id}>
                    <span className={`activity-icon activity-${row.tone}`}>
                      <Icon size={17} />
                    </span>
                    <div>
                      <strong>{row.title}</strong>
                      <span>{row.kind} · {row.detail}</span>
                    </div>
                    <time>{formatDateTime(row.date)}</time>
                  </div>
                );
              })}
            </div>
          ) : (
            <EmptyState
              icon={Leaf}
              title="No activity yet"
              description="Run a recommendation, leaf scan, or yield forecast to populate this stream."
              action={<Link className="button button-secondary" to="/crop-advisor">Start with crop advisor</Link>}
            />
          )}
        </article>
      </section>

      <section className="quick-actions">
        <div>
          <p className="eyebrow">Next best action</p>
          <h2>Keep the season moving</h2>
        </div>
        <div className="quick-action-grid">
          <Link to="/disease-scan" className="quick-action">
            <span className="quick-icon"><ScanLine size={19} /></span>
            <span><strong>Scan a leaf</strong><small>Screen for common diseases</small></span>
            <ArrowUpRight size={16} />
          </Link>
          <Link to="/irrigation" className="quick-action">
            <span className="quick-icon"><Droplets size={19} /></span>
            <span><strong>Plan irrigation</strong><small>Estimate net water demand</small></span>
            <ArrowUpRight size={16} />
          </Link>
          <Link to="/soil" className="quick-action">
            <span className="quick-icon"><FlaskConical size={19} /></span>
            <span><strong>Review soil</strong><small>Check nutrients and pH</small></span>
            <ArrowUpRight size={16} />
          </Link>
          <Link to="/finance" className="quick-action quick-warning">
            <span className="quick-icon"><TriangleAlert size={19} /></span>
            <span><strong>Check margins</strong><small>{formatCurrency(data.financials.expenses, true)} season expenses</small></span>
            <ArrowUpRight size={16} />
          </Link>
        </div>
      </section>
    </div>
  );
}
