import { titleCase } from "../lib/format";

export function StatusBadge({
  value,
  tone,
}: {
  value: string;
  tone?: "green" | "amber" | "rose" | "blue" | "neutral";
}) {
  const inferred =
    tone ||
    (["ACTIVE", "COMPLETED", "healthy", "high"].includes(value)
      ? "green"
      : ["FAILED", "HIGH", "diseased"].includes(value)
        ? "rose"
        : ["PENDING", "RUNNING", "MODERATE", "medium"].includes(value)
          ? "amber"
          : "neutral");
  return <span className={`badge badge-${inferred}`}>{titleCase(value)}</span>;
}
