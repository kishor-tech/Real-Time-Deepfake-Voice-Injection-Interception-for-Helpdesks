
import React, { useEffect } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";

export default function ProtectedRoute({ allowedRoles = [] }) {
  const location = useLocation();

  const token =
    localStorage.getItem("voiceguard_access_token") ||
    sessionStorage.getItem("voiceguard_access_token");

  const storedUser =
    localStorage.getItem("voiceguard_user") ||
    sessionStorage.getItem("voiceguard_user");

  console.log("---- ROUTE PROTECTION ----");
  console.log("Path:", location.pathname);
  console.log("Token exists:", Boolean(token));
  console.log("User exists:", Boolean(storedUser));

  let user = null;

  try {
    user = storedUser ? JSON.parse(storedUser) : null;
  } catch {
    localStorage.removeItem("voiceguard_access_token");
    localStorage.removeItem("voiceguard_user");
    sessionStorage.removeItem("voiceguard_access_token");
    sessionStorage.removeItem("voiceguard_user");
  }

  useEffect(() => {
    console.log("ProtectedRoute mounted:", location.pathname);
  }, [location.pathname]);

  if (!token || !user) {
    return <Navigate to="/login" replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
