import { Leaf, ScanLine, Sprout, TrendingUp } from "lucide-react";
import type { ReactNode } from "react";

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="auth-layout">
      <section className="auth-visual">
        <div className="auth-brand">
          <span className="brand-mark brand-mark-light">
            <Leaf size={22} />
          </span>
          <span>AgriVision AI</span>
        </div>
        <div className="auth-copy">
          <p className="eyebrow eyebrow-light">Decision support for every acre</p>
          <h1>See the field clearly before the season turns.</h1>
          <p>
            Crop recommendation, leaf-level disease screening, yield forecasting and farm finance in one
            practical workspace.
          </p>
        </div>
        <div className="auth-feature-grid">
          <div>
            <Sprout size={19} />
            <strong>Crop fit</strong>
            <span>Match soil and climate signals to suitable crops.</span>
          </div>
          <div>
            <ScanLine size={19} />
            <strong>Leaf screening</strong>
            <span>Benchmark disease detection with clear limitations.</span>
          </div>
          <div>
            <TrendingUp size={19} />
            <strong>Yield planning</strong>
            <span>Estimate yield with chronological validation context.</span>
          </div>
        </div>
        <p className="auth-footnote">
          Decision support only. Confirm pesticide, fertilizer and irrigation decisions with a qualified local
          professional.
        </p>
      </section>
      <section className="auth-panel">{children}</section>
    </div>
  );
}
