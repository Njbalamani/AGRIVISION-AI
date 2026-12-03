import { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { AdminRoute } from "./components/AdminRoute";
import { AppShell } from "./components/AppShell";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { CropAdvisorPage } from "./pages/CropAdvisorPage";
import { DashboardPage } from "./pages/DashboardPage";
import { DiseaseScanPage } from "./pages/DiseaseScanPage";
import { FarmDetailPage } from "./pages/FarmDetailPage";
import { FarmsPage } from "./pages/FarmsPage";
import { FinancePage } from "./pages/FinancePage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { IrrigationPage } from "./pages/IrrigationPage";
import { LoginPage } from "./pages/LoginPage";
import { ModelsPage } from "./pages/ModelsPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { SoilFertilizerPage } from "./pages/SoilFertilizerPage";
import { UsersPage } from "./pages/UsersPage";
import { YieldForecastPage } from "./pages/YieldForecastPage";

function ScrollToTop() {
  const location = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [location.pathname]);
  return null;
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ScrollToTop />
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<AppShell />}>
              <Route index element={<DashboardPage />} />
              <Route path="farms" element={<FarmsPage />} />
              <Route path="farms/:id" element={<FarmDetailPage />} />
              <Route path="crop-advisor" element={<CropAdvisorPage />} />
              <Route path="disease-scan" element={<DiseaseScanPage />} />
              <Route path="yield-forecast" element={<YieldForecastPage />} />
              <Route path="soil" element={<SoilFertilizerPage />} />
              <Route path="irrigation" element={<IrrigationPage />} />
              <Route path="finance" element={<FinancePage />} />
              <Route path="notifications" element={<NotificationsPage />} />
              <Route path="models" element={<ModelsPage />} />
              <Route path="profile" element={<ProfilePage />} />
              <Route element={<AdminRoute />}>
                <Route path="users" element={<UsersPage />} />
              </Route>
            </Route>
          </Route>

          <Route path="/dashboard" element={<Navigate to="/" replace />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
