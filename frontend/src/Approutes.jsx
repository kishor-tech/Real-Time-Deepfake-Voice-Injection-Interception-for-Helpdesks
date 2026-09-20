import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

import CallLogs from "./pages/calllogs/call.jsx";
import ManualTestingPage from "./pages/manualuploadandtest/ManualTestingPage.jsx";
import AgentDashboard from "./pages/Agentdashboard/Agentdashboard.jsx";
import SettingsPage from "./pages/settings/SettingsPage.jsx";

const AppRoutes = () => {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/manual-test" replace />} />

      <Route
        path="/manual-test"
        element={<ManualTestingPage />}
      />

      <Route
        path="/calllogs"
        element={<CallLogs />}
      />
       <Route
        path="/agentdashboard"
        element={<AgentDashboard />}
      />

      <Route
        path="/settings"
        element={<SettingsPage />}
      />
    </Routes>
  );
};

export default AppRoutes;