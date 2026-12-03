import { ArrowDownLeft, ArrowUpRight, IndianRupee, Plus, TrendingUp, Wallet } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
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
import { Modal } from "../components/Modal";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { api, getErrorMessage } from "../lib/api";
import { formatCurrency, formatDate, formatNumber, titleCase } from "../lib/format";
import type { Crop, Expense, Farm, FinanceSummary, Paginated, Revenue } from "../types/api";

const EXPENSE_CATEGORIES = [
  "SEED",
  "FERTILIZER",
  "PESTICIDE",
  "IRRIGATION",
  "LABOR",
  "EQUIPMENT",
  "TRANSPORT",
  "OTHER",
];

const today = new Date().toISOString().slice(0, 10);

const initialExpense = {
  farm: "",
  category: "SEED",
  season: "Kharif 2026",
  expense_date: today,
  amount: "",
  description: "",
  vendor: "",
};

const initialRevenue = {
  farm: "",
  crop: "",
  season: "Kharif 2026",
  revenue_date: today,
  quantity: "",
  unit: "kg",
  unit_price: "",
  buyer: "",
  notes: "",
};

export function FinancePage() {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [summary, setSummary] = useState<FinanceSummary | null>(null);
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [revenues, setRevenues] = useState<Revenue[]>([]);
  const [error, setError] = useState("");
  const [expenseOpen, setExpenseOpen] = useState(false);
  const [revenueOpen, setRevenueOpen] = useState(false);
  const [expenseForm, setExpenseForm] = useState(initialExpense);
  const [revenueForm, setRevenueForm] = useState(initialRevenue);
  const [expenseSubmitting, setExpenseSubmitting] = useState(false);
  const [revenueSubmitting, setRevenueSubmitting] = useState(false);
  const [modalError, setModalError] = useState("");

  const load = async () => {
    const [summaryResponse, expenseResponse, revenueResponse] = await Promise.all([
      api.get<FinanceSummary>("/expenses/summary/"),
      api.get<Paginated<Expense>>("/expenses/"),
      api.get<Paginated<Revenue>>("/revenues/"),
    ]);
    setSummary(summaryResponse.data);
    setExpenses(expenseResponse.data.results);
    setRevenues(revenueResponse.data.results);
  };

  useEffect(() => {
    Promise.all([
      load(),
      api.get<Paginated<Farm>>("/farms/"),
      api.get<Paginated<Crop>>("/crops/"),
    ])
      .then(([, farmResponse, cropResponse]) => {
        setFarms(farmResponse.data.results);
        setCrops(cropResponse.data.results);
        if (farmResponse.data.results[0]) {
          const farmId = String(farmResponse.data.results[0].id);
          setExpenseForm((current) => ({ ...current, farm: farmId }));
          setRevenueForm((current) => ({ ...current, farm: farmId }));
        }
      })
      .catch((loadError) => setError(getErrorMessage(loadError)));
  }, []);

  const chartData = useMemo(
    () =>
      (summary?.monthly || []).map((item) => ({
        month: item.month,
        expenses: Number(item.expenses),
        revenue: Number(item.revenue),
      })),
    [summary],
  );

  const updateExpense = (field: keyof typeof expenseForm, value: string) => {
    setExpenseForm((current) => ({ ...current, [field]: value }));
  };

  const updateRevenue = (field: keyof typeof revenueForm, value: string) => {
    setRevenueForm((current) => ({ ...current, [field]: value }));
  };

  const submitExpense = async (event: FormEvent) => {
    event.preventDefault();
    setExpenseSubmitting(true);
    setModalError("");
    try {
      await api.post("/expenses/", {
        farm: expenseForm.farm ? Number(expenseForm.farm) : null,
        category: expenseForm.category,
        season: expenseForm.season,
        expense_date: expenseForm.expense_date,
        amount: expenseForm.amount,
        description: expenseForm.description,
        vendor: expenseForm.vendor,
      });
      setExpenseOpen(false);
      setExpenseForm((current) => ({ ...current, amount: "", description: "", vendor: "" }));
      await load();
    } catch (submitError) {
      setModalError(getErrorMessage(submitError));
    } finally {
      setExpenseSubmitting(false);
    }
  };

  const submitRevenue = async (event: FormEvent) => {
    event.preventDefault();
    setRevenueSubmitting(true);
    setModalError("");
    try {
      const quantity = Number(revenueForm.quantity);
      const unitPrice = Number(revenueForm.unit_price);
      await api.post("/revenues/", {
        farm: revenueForm.farm ? Number(revenueForm.farm) : null,
        crop: revenueForm.crop ? Number(revenueForm.crop) : null,
        season: revenueForm.season,
        revenue_date: revenueForm.revenue_date,
        quantity,
        unit: revenueForm.unit,
        unit_price: unitPrice,
        amount: quantity * unitPrice,
        buyer: revenueForm.buyer,
        notes: revenueForm.notes,
      });
      setRevenueOpen(false);
      setRevenueForm((current) => ({ ...current, quantity: "", unit_price: "", buyer: "", notes: "" }));
      await load();
    } catch (submitError) {
      setModalError(getErrorMessage(submitError));
    } finally {
      setRevenueSubmitting(false);
    }
  };

  const latestActivity = [
    ...expenses.slice(0, 8).map((item) => ({ type: "expense" as const, date: item.expense_date, item })),
    ...revenues.slice(0, 8).map((item) => ({ type: "revenue" as const, date: item.revenue_date, item })),
  ]
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 10);

  return (
    <div className="page-stack">
      <PageHeader
        title="Farm finance"
        subtitle="Track input costs and crop revenue, then review margin and category pressure."
        actions={
          <>
            <button type="button" className="button button-secondary" onClick={() => { setModalError(""); setRevenueOpen(true); }}>
              <ArrowDownLeft size={16} /> Record revenue
            </button>
            <button type="button" className="button button-primary" onClick={() => { setModalError(""); setExpenseOpen(true); }}>
              <Plus size={16} /> Add expense
            </button>
          </>
        }
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="stat-grid">
        <StatCard icon={ArrowUpRight} label="Total expenses" value={formatCurrency(summary?.expense_total, true)} hint={`${expenses.length} expense records`} tone="rose" />
        <StatCard icon={ArrowDownLeft} label="Total revenue" value={formatCurrency(summary?.revenue_total, true)} hint={`${revenues.length} revenue records`} tone="green" />
        <StatCard icon={IndianRupee} label="Profit" value={formatCurrency(summary?.profit, true)} hint="Revenue minus expenses" tone="amber" />
        <StatCard icon={Wallet} label="Expense categories" value={formatNumber(summary?.by_category.length || 0)} hint="Active cost buckets" tone="blue" />
      </section>

      <section className="dashboard-grid dashboard-grid-main">
        <article className="panel panel-span-2">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Cash flow</p>
              <h2>Monthly expenses and revenue</h2>
            </div>
            <TrendingUp size={19} className="panel-icon" />
          </div>
          {chartData.length ? (
            <div className="chart-wrap">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e6e8e2" vertical={false} />
                  <XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fontSize: 11 }} />
                  <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11 }} tickFormatter={(value) => `₹${value >= 100000 ? `${(value / 100000).toFixed(1)}L` : value}`} />
                  <Tooltip formatter={(value) => formatCurrency(Number(value))} contentStyle={{ borderRadius: 12, border: "1px solid #e3e7de" }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="expenses" name="Expenses" fill="#c35a4a" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="revenue" name="Revenue" fill="#2f7d5b" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState icon={TrendingUp} title="No finance history" description="Add expense and revenue records to see monthly trend lines." />
          )}
        </article>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Cost mix</p>
              <h2>Expenses by category</h2>
            </div>
          </div>
          {summary?.by_category.length ? (
            <div className="factor-list">
              {summary.by_category.map((item) => (
                <div key={item.category}>
                  <span>{titleCase(item.category)}</span>
                  <strong>{formatCurrency(item.total, true)}</strong>
                </div>
              ))}
            </div>
          ) : (
            <p className="muted-copy">No expenses recorded yet.</p>
          )}
        </article>
      </section>

      <section className="dashboard-grid dashboard-grid-main">
        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Ledger</p>
              <h2>Recent activity</h2>
            </div>
          </div>
          {latestActivity.length ? (
            <div className="mini-list">
              {latestActivity.map(({ type, item }) => (
                <div key={`${type}-${item.id}`} className="mini-row">
                  <div>
                    <strong>{type === "expense" ? titleCase((item as Expense).category) : (item as Revenue).buyer || "Crop sale"}</strong>
                    <span>{item.farm_name || "No farm"} · {formatDate(type === "expense" ? (item as Expense).expense_date : (item as Revenue).revenue_date)}</span>
                  </div>
                  <span className={type === "expense" ? "amount-negative" : "amount-positive"}>
                    {type === "expense" ? "−" : "+"}{formatCurrency(item.amount, true)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="muted-copy">No ledger activity yet.</p>
          )}
        </article>

        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Revenue</p>
              <h2>Recent sales</h2>
            </div>
          </div>
          {revenues.length ? (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Date</th><th>Buyer</th><th>Quantity</th><th>Amount</th></tr></thead>
                <tbody>
                  {revenues.slice(0, 8).map((item) => (
                    <tr key={item.id}>
                      <td>{formatDate(item.revenue_date)}</td>
                      <td>{item.buyer || "—"}</td>
                      <td>{formatNumber(item.quantity, 0)} {item.unit}</td>
                      <td>{formatCurrency(item.amount, true)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="muted-copy">No revenue recorded yet.</p>
          )}
        </article>
      </section>

      <Modal
        open={expenseOpen}
        title="Add expense"
        description="Record an input, service or operating cost."
        onClose={() => setExpenseOpen(false)}
        footer={
          <>
            <button type="button" className="button button-ghost" onClick={() => setExpenseOpen(false)}>Cancel</button>
            <button type="submit" form="expense-form" className="button button-primary" disabled={expenseSubmitting}>
              {expenseSubmitting ? <Spinner label="Saving" /> : "Save expense"}
            </button>
          </>
        }
      >
        <ErrorBanner message={modalError} onDismiss={() => setModalError("")} />
        <form id="expense-form" className="stack-form" onSubmit={submitExpense}>
          <div className="form-grid">
            <label className="field">
              <span>Farm</span>
              <select value={expenseForm.farm} onChange={(event) => updateExpense("farm", event.target.value)}>
                <option value="">No farm</option>
                {farms.map((farm) => <option value={farm.id} key={farm.id}>{farm.name}</option>)}
              </select>
            </label>
            <label className="field">
              <span>Category</span>
              <select value={expenseForm.category} onChange={(event) => updateExpense("category", event.target.value)}>
                {EXPENSE_CATEGORIES.map((category) => <option value={category} key={category}>{titleCase(category)}</option>)}
              </select>
            </label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Date</span><input type="date" value={expenseForm.expense_date} onChange={(event) => updateExpense("expense_date", event.target.value)} required /></label>
            <label className="field"><span>Amount (₹)</span><input type="number" min="0.01" step="0.01" value={expenseForm.amount} onChange={(event) => updateExpense("amount", event.target.value)} required /></label>
          </div>
          <label className="field"><span>Season</span><input value={expenseForm.season} onChange={(event) => updateExpense("season", event.target.value)} required /></label>
          <label className="field"><span>Description</span><input value={expenseForm.description} onChange={(event) => updateExpense("description", event.target.value)} /></label>
          <label className="field"><span>Vendor</span><input value={expenseForm.vendor} onChange={(event) => updateExpense("vendor", event.target.value)} /></label>
        </form>
      </Modal>

      <Modal
        open={revenueOpen}
        title="Record revenue"
        description="Add a crop sale and let the ledger calculate the total."
        onClose={() => setRevenueOpen(false)}
        footer={
          <>
            <button type="button" className="button button-ghost" onClick={() => setRevenueOpen(false)}>Cancel</button>
            <button type="submit" form="revenue-form" className="button button-primary" disabled={revenueSubmitting}>
              {revenueSubmitting ? <Spinner label="Saving" /> : "Save revenue"}
            </button>
          </>
        }
      >
        <ErrorBanner message={modalError} onDismiss={() => setModalError("")} />
        <form id="revenue-form" className="stack-form" onSubmit={submitRevenue}>
          <div className="form-grid">
            <label className="field">
              <span>Farm</span>
              <select value={revenueForm.farm} onChange={(event) => updateRevenue("farm", event.target.value)}>
                <option value="">No farm</option>
                {farms.map((farm) => <option value={farm.id} key={farm.id}>{farm.name}</option>)}
              </select>
            </label>
            <label className="field">
              <span>Crop</span>
              <select value={revenueForm.crop} onChange={(event) => updateRevenue("crop", event.target.value)}>
                <option value="">No crop</option>
                {crops.map((crop) => <option value={crop.id} key={crop.id}>{crop.name}</option>)}
              </select>
            </label>
          </div>
          <div className="form-grid">
            <label className="field"><span>Date</span><input type="date" value={revenueForm.revenue_date} onChange={(event) => updateRevenue("revenue_date", event.target.value)} required /></label>
            <label className="field"><span>Season</span><input value={revenueForm.season} onChange={(event) => updateRevenue("season", event.target.value)} required /></label>
          </div>
          <div className="form-grid form-grid-three">
            <label className="field"><span>Quantity</span><input type="number" min="0.01" step="0.01" value={revenueForm.quantity} onChange={(event) => updateRevenue("quantity", event.target.value)} required /></label>
            <label className="field"><span>Unit</span><input value={revenueForm.unit} onChange={(event) => updateRevenue("unit", event.target.value)} required /></label>
            <label className="field"><span>Unit price (₹)</span><input type="number" min="0.01" step="0.01" value={revenueForm.unit_price} onChange={(event) => updateRevenue("unit_price", event.target.value)} required /></label>
          </div>
          {revenueForm.quantity && revenueForm.unit_price ? (
            <p className="form-note">Total: {formatCurrency(Number(revenueForm.quantity) * Number(revenueForm.unit_price))}</p>
          ) : null}
          <label className="field"><span>Buyer</span><input value={revenueForm.buyer} onChange={(event) => updateRevenue("buyer", event.target.value)} /></label>
          <label className="field"><span>Notes</span><textarea rows={2} value={revenueForm.notes} onChange={(event) => updateRevenue("notes", event.target.value)} /></label>
        </form>
      </Modal>
    </div>
  );
}
