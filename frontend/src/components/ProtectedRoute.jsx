
import React from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";

export default function ProtectedRoute({ allowedRoles = [] }) {
  const location = useLocation();

  const { user, loading } = useAuth();
  if (loading) {
    return <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", color: "#cbd5e1" }}>Verifying session...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
