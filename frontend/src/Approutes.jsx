import react from 'react';
import {Routes,Route,Navigate } from 'react-router-dom';
import CallLogs from './pages/calllogs/call.jsx';


const AppRoutes = () => {
  return (
    <Routes>
        <Route path="/calllogs" element={<CallLogs />} />
        </Routes>
  );
};

export default AppRoutes;