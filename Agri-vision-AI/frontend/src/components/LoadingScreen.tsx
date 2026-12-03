export function LoadingScreen({ label = "Loading your workspace" }: { label?: string }) {
  return (
    <div className="loading-screen">
      <div className="loading-mark">
        <span />
        <span />
        <span />
      </div>
      <p>{label}</p>
    </div>
  );
}

export function Spinner({ label }: { label?: string }) {
  return (
    <span className="spinner-wrap">
      <span className="spinner" />
      {label ? <span>{label}</span> : null}
    </span>
  );
}
