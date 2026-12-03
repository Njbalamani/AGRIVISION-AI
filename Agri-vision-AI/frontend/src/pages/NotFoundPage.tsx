import { ArrowLeft, Sprout } from "lucide-react";
import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="not-found">
      <span className="not-found-icon"><Sprout size={32} /></span>
      <p className="eyebrow">404</p>
      <h1>This field is fallow.</h1>
      <p>The page you asked for does not exist or has moved.</p>
      <Link to="/" className="button button-primary"><ArrowLeft size={16} /> Back to dashboard</Link>
    </div>
  );
}
