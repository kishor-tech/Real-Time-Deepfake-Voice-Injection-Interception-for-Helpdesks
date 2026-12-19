
import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import './call.css';

import {
  Search,
  ShieldAlert,
  CheckCircle,
  AlertTriangle,
  Phone,
  Download,
  ChevronRight,
  X,
  FileText
} from 'lucide-react';

import Navbar from '../../components/Navbar';
import { logoutUser } from '../../utils/logout';

export default function CallLogs() {
  const navigate = useNavigate();

  const [logs, setLogs] = useState([]);
  const [metrics, setMetrics] = useState({
    total_calls: 0,
    deepfakes_blocked: 0,
    verified_human: 0
  });

  const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [selectedCall, setSelectedCall] = useState(null);

  const handleLogout = () => {
    logoutUser(navigate);
  };

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/call-logs/metrics")
      .then(res => res.json())
      .then(data => setMetrics(data))
      .catch(err => console.error("Metrics fetch error:", err));

    const query = new URLSearchParams({
      search: searchTerm,
      status: filterStatus
    }).toString();

    fetch(`http://127.0.0.1:8000/api/call-logs?${query}`)
      .then(res => res.json())
      .then(data => setLogs(data))
      .catch(err => console.error("Call logs fetch error:", err));

  }, [searchTerm, filterStatus]);

  const handleExportCSV = (logsToExport) => {
    const headers = [
      "Call ID",
      "Caller ID",
      "Agent",
      "Duration",
      "Risk Score (%)",
      "Status"
    ];

    const csvRows = [
      headers.join(','),
      ...logsToExport.map(log => [
        `"${log.id}"`,
        `"${log.caller_id || log.callerId}"`,
        `"${log.agent}"`,
        `"${log.duration}"`,
        log.risk_score ?? log.riskScore,
        `"${log.status}"`
      ].join(','))
    ];

    const csvContent =
      "data:text/csv;charset=utf-8," + csvRows.join("\n");

    const link = document.createElement("a");

    link.setAttribute("href", encodeURI(csvContent));
    link.setAttribute("download", "VoiceGuard_Call_Logs.csv");

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="call-logs-container">

      <Navbar isOnline={true} />

      {/* Logout button */}
      <div style={{
        display: 'flex',
        justifyContent: 'flex-end',
        padding: '12px 24px'
      }}>
        <button
          type="button"
          onClick={handleLogout}
          style={{
            background: '#dc2626',
            color: '#ffffff',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '8px',
            cursor: 'pointer',
            fontWeight: '600'
          }}
        >
          Logout
        </button>
      </div>

      <div className="page-header">
        <h1 className="page-title">
          Call Analytics & Threat Logs
        </h1>

        <p className="page-subtitle">
          Review historical inbound audio streams and deepfake detections.
        </p>
      </div>

      <div className="metrics-grid">

        <div className="metric-card">
          <p className="metric-label">Total Calls Scanned</p>

          <div className="metric-body">
            <span className="metric-value">
              {metrics.total_calls}
            </span>
            <Phone className="metric-icon indigo" />
          </div>
        </div>

        <div className="metric-card">
          <p className="metric-label">Deepfakes Blocked</p>

          <div className="metric-body">
            <span className="metric-value red">
              {metrics.deepfakes_blocked}
            </span>
            <ShieldAlert className="metric-icon red" />
          </div>
        </div>

        <div className="metric-card">
          <p className="metric-label">Verified Human Calls</p>

          <div className="metric-body">
            <span className="metric-value green">
              {metrics.verified_human}
            </span>
            <CheckCircle className="metric-icon green" />
          </div>
        </div>

      </div>

      <div className="toolbar-container">

        <div className="search-wrapper">
          <Search className="search-icon" />

          <input
            type="text"
            placeholder="Search by Caller ID or Call ID..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
        </div>

        <div className="filter-group">
          {[
            { label: 'All Logs', value: 'ALL' },
            { label: 'Deepfakes', value: 'DEEPFAKE' },
            { label: 'Suspicious', value: 'SUSPICIOUS' },
            { label: 'Verified', value: 'VERIFIED' },
          ].map((btn) => (
            <button
              key={btn.value}
              onClick={() => setFilterStatus(btn.value)}
              className={`filter-btn ${
                filterStatus === btn.value ? 'active' : ''
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>

      </div>

      <div className="table-container">
        <table className="logs-table">

          <thead>
            <tr>
              <th>Call ID</th>
              <th>Caller ID</th>
              <th>Date & Time</th>
              <th>Duration</th>
              <th>Risk Score</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>

          <tbody>
            {logs.map((log) => {
              const score = log.risk_score ?? log.riskScore ?? 0;
              const caller = log.caller_id ?? log.callerId;

              const isThreat =
                (log.status || '').toLowerCase().includes('deepfake') ||
                (log.status || '').toLowerCase().includes('blocked');

              const isVerified =
                (log.status || '').toLowerCase().includes('verified') ||
                (log.status || '').toLowerCase().includes('human');

              return (
                <tr
                  key={log.id}
                  onClick={() => setSelectedCall(log)}
                  className="table-row"
                >
                  <td className="call-id">{log.id}</td>

                  <td>{caller}</td>

                  <td style={{
                    color: '#94a3b8',
                    fontSize: '0.75rem'
                  }}>
                    {log.timestamp}
                  </td>

                  <td style={{
                    fontFamily: 'monospace',
                    color: '#94a3b8'
                  }}>
                    {log.duration}
                  </td>

                  <td className={
                    score > 80
                      ? 'risk-high'
                      : score > 40
                        ? 'risk-mid'
                        : 'risk-low'
                  }>
                    {score}%
                  </td>

                  <td>
                    <span className={`status-badge ${
                      isThreat
                        ? 'blocked'
                        : isVerified
                          ? 'verified'
                          : 'suspicious'
                    }`}>
                      {isThreat && (
                        <ShieldAlert style={{
                          width: 14,
                          height: 14
                        }} />
                      )}

                      {isVerified && (
                        <CheckCircle style={{
                          width: 14,
                          height: 14
                        }} />
                      )}

                      <span>{log.status}</span>
                    </span>
                  </td>

                  <td style={{ textAlign: 'right' }}>
                    <ChevronRight style={{
                      width: 18,
                      height: 18,
                      color: '#94a3b8'
                    }} />
                  </td>
                </tr>
              );
            })}
          </tbody>

        </table>
      </div>

      {selectedCall && (
        <div className="drawer-overlay">
          <div className="drawer-panel">

            <div>
              <div className="drawer-header">
                <h2 style={{
                  margin: 0,
                  fontSize: '1.1rem'
                }}>
                  Call Details
                </h2>

                <button
                  onClick={() => setSelectedCall(null)}
                  className="close-btn"
                >
                  <X style={{
                    width: 20,
                    height: 20
                  }} />
                </button>
              </div>

              <div className="info-card">

                <div className="info-row">
                  <span className="info-label">Caller ID</span>
                  <span>
                    {selectedCall.caller_id || selectedCall.callerId}
                  </span>
                </div>

                <div className="info-row">
                  <span className="info-label">Session ID</span>
                  <span className="call-id">
                    {selectedCall.id}
                  </span>
                </div>

                <div className="info-row">
                  <span className="info-label">Desk Agent</span>
                  <span>{selectedCall.agent}</span>
                </div>

              </div>

              {selectedCall.anomalies?.length > 0 && (
                <div>
                  <p style={{
                    fontSize: '0.75rem',
                    color: '#f43f5e',
                    fontWeight: 'bold'
                  }}>
                    Detected Anomalies:
                  </p>

                  {selectedCall.anomalies.map((item, idx) => (
                    <div key={idx} className="anomaly-box">
                      <AlertTriangle style={{
                        width: 16,
                        height: 16,
                        flexShrink: 0
                      }} />

                      <span>{item}</span>
                    </div>
                  ))}
                </div>
              )}

            </div>

            <button
              className="export-btn"
              style={{
                width: '100%',
                justifyContent: 'center'
              }}
            >
              <FileText style={{
                width: 16,
                height: 16
              }} />

              <span>Export Forensic Report</span>
            </button>

          </div>
        </div>
      )}

      <div className="bottom-footer-bar">

        <span style={{
          fontSize: '0.875rem',
          color: '#94a3b8'
        }}>
          Showing <strong>{logs.length}</strong> logged calls
        </span>

        <button
          onClick={() => handleExportCSV(logs)}
          className="export-btn"
        >
          <Download style={{
            width: 16,
            height: 16
          }} />

          <span>Export Filtered CSV Data</span>
        </button>

      </div>

    </div>
  );
}
