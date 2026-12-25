
import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

import Home from "./pages/Home/Home.jsx";
import CallLogs from "./pages/calllogs/call.jsx";
import ManualTestingPage from "./pages/manualuploadandtest/ManualTestingPage.jsx";
import AgentDashboard from "./pages/Agentdashboard/Agentdashboard.jsx";
import SettingsPage from "./pages/settings/SettingsPage.jsx";

import Login from "./pages/Login/Login.jsx";
import Register from "./pages/Register/Register.jsx";
import Customer from "./pages/Customer/Customer.jsx";
import AgentCallLogs from "./pages/Agentcalllogs/AgentCallLogs.jsx";

import ProtectedRoute from "./components/ProtectedRoute.jsx";

export default function AppRoutes() {
  return (
    <Routes>
      {/* Public routes */}
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      {/* Customer-only routes */}
      <Route element={<ProtectedRoute allowedRoles={["customer"]} />}>
        <Route path="/customer" element={<Customer />} />
        <Route path="/customer-home" element={<Customer initialView="dashboard" />} />
        <Route path="/customer-call-logs" element={<Customer initialView="history" />} />
        <Route path="/customer-make-call" element={<Customer initialView="call" />} />
        <Route path="/customer/history" element={<Customer initialView="history" />} />
        <Route path="/customer/profile" element={<Navigate to="/customer-home" replace />} />
      </Route>

      {/* Agent-only routes */}
      <Route element={<ProtectedRoute allowedRoles={["agent"]} />}>
        <Route path="/agentdashboard" element={<AgentDashboard />} />
        <Route path="/agent-call-logs" element={<AgentCallLogs />} />
        <Route path="/calllogs" element={<Navigate to="/agent-call-logs" replace />} />
        <Route path="/manual-test" element={<ManualTestingPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
