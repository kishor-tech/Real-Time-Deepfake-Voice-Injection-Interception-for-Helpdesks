import React from 'react';
import { Routes, Route } from 'react-router-dom';

import Home from "./pages/Home/Home.jsx";
import CallLogs from "./pages/calllogs/call.jsx";
import ManualTestingPage from "./pages/manualuploadandtest/ManualTestingPage.jsx";
import AgentDashboard from "./pages/Agentdashboard/Agentdashboard.jsx";
import SettingsPage from "./pages/settings/SettingsPage.jsx";
import Login from "./pages/Login/Login.jsx";
import Register from "./pages/Register/Register.jsx";

const AppRoutes = () => {
  return (
    <Routes>
      <Route path="/" element={<Home />} />

      <Route path="/manual-test" element={<ManualTestingPage />} />

      <Route path="/calllogs" element={<CallLogs />} />

      <Route path="/agentdashboard" element={<AgentDashboard />} />

      <Route path="/settings" element={<SettingsPage />} />
      <Route path="/login" element={<Login />} />
<Route path="/register" element={<Register />} />
    </Routes>
  );
};

export default AppRoutes;