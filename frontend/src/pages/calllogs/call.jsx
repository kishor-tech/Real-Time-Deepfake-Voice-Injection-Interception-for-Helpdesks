import React,{useState} from "react";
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
import './call.css';

const MOCK_CALL_LOGS = [
  {
    id: "CALL-2026-8901",
    callerId: "+1 (555) 019-2834",
    timestamp: "2026-09-04 14:32:10",
    duration: "00:02:14",
    agent: "Desk #04 (Alex M.)",
    riskScore: 94.2,
    status: "Deepfake Blocked",
    attackType: "AI Voice Clone (TTS)",
    anomalies: ["Unnatural vocal pitch stability", "Digital software routing signature"]
  },
  {
    id: "CALL-2026-8902",
    callerId: "+1 (555) 234-5678",
    timestamp: "2026-09-04 14:15:22",
    duration: "00:05:40",
    agent: "Desk #02 (Sarah K.)",
    riskScore: 3.1,
    status: "Verified Human",
    attackType: "None",
    anomalies: []
  },
  {
    id: "CALL-2026-8903",
    callerId: "+1 (555) 987-6543",
    timestamp: "2026-09-04 13:50:04",
    duration: "00:01:05",
    agent: "Desk #01 (John D.)",
    riskScore: 68.5,
    status: "Suspicious",
    attackType: "Voice Conversion (RVC)",
    anomalies: ["Moderate pitch frequency jitter"]
  }
];

export default function CallLogs() {
  const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [selectedCall, setSelectedCall] = useState(null);

  // Search & Status Filter Utility
  const filteredLogs = MOCK_CALL_LOGS.filter(log => {
    const matchesSearch = log.callerId.includes(searchTerm) || 
                          log.id.toLowerCase().includes(searchTerm.toLowerCase());
    
    if (filterStatus === 'ALL') return matchesSearch;
    if (filterStatus === 'DEEPFAKE') return matchesSearch && log.status === 'Deepfake Blocked';
    if (filterStatus === 'VERIFIED') return matchesSearch && log.status === 'Verified Human';
    if (filterStatus === 'SUSPICIOUS') return matchesSearch && log.status === 'Suspicious';
    return matchesSearch;
  });

  // Independent CSV Export Handler
  const handleExportCSV = (logsToExport) => {
    const headers = ["Call ID", "Caller ID", "Timestamp", "Duration", "Risk Score (%)", "Status"];
    const csvRows = [
      headers.join(','),
      ...logsToExport.map(log => [
        `"${log.id}"`, `"${log.callerId}"`, `"${log.timestamp}"`, `"${log.duration}"`, log.riskScore, `"${log.status}"`
      ].join(','))
    ];

    const csvContent = "data:text/csv;charset=utf-8," + csvRows.join("\n");
    const link = document.createElement("a");
    link.setAttribute("href", encodeURI(csvContent));
    link.setAttribute("download", `VoiceGuard_Call_Logs.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="call-logs-container">
      
      {/* Page Header */}
      <div className="page-header">
        <h1 className="page-title">Call Analytics & Threat Logs</h1>
        <p className="page-subtitle">Review historical inbound audio streams and deepfake detections.</p>
      </div>

      {/* Analytics Summary */}
      <div className="metrics-grid">
        <div className="metric-card">
          <p className="metric-label">Total Calls Scanned</p>
          <div className="metric-body">
            <span className="metric-value">1,248</span>
            <Phone className="metric-icon indigo" />
          </div>
        </div>

        <div className="metric-card">
          <p className="metric-label">Deepfakes Blocked</p>
          <div className="metric-body">
            <span className="metric-value red">42</span>
            <ShieldAlert className="metric-icon red" />
          </div>
        </div>

        <div className="metric-card">
          <p className="metric-label">Verified Human Calls</p>
          <div className="metric-body">
            <span className="metric-value green">1,180</span>
            <CheckCircle className="metric-icon green" />
          </div>
        </div>
      </div>

      {/* Toolbar */}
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
              className={`filter-btn ${filterStatus === btn.value ? 'active' : ''}`}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Table */}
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
            {filteredLogs.map((log) => (
              <tr key={log.id} onClick={() => setSelectedCall(log)} className="table-row">
                <td className="call-id">{log.id}</td>
                <td>{log.callerId}</td>
                <td style={{ color: '#94a3b8', fontSize: '0.75rem' }}>{log.timestamp}</td>
                <td style={{ fontFamily: 'monospace', color: '#94a3b8' }}>{log.duration}</td>
                <td className={log.riskScore > 80 ? 'risk-high' : log.riskScore > 40 ? 'risk-mid' : 'risk-low'}>
                  {log.riskScore}%
                </td>
                <td>
                  <span className={`status-badge ${
                    log.status === 'Deepfake Blocked' ? 'blocked' :
                    log.status === 'Suspicious' ? 'suspicious' : 'verified'
                  }`}>
                    {log.status === 'Deepfake Blocked' && <ShieldAlert style={{ width: 14, height: 14 }} />}
                    {log.status === 'Verified Human' && <CheckCircle style={{ width: 14, height: 14 }} />}
                    <span>{log.status}</span>
                  </span>
                </td>
                <td style={{ textAlign: 'right' }}>
                  <ChevronRight style={{ width: 18, height: 18, color: '#94a3b8' }} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Call Detail Drawer */}
      {selectedCall && (
        <div className="drawer-overlay">
          <div className="drawer-panel">
            <div>
              <div className="drawer-header">
                <h2 style={{ margin: 0, fontSize: '1.1rem' }}>Call Details</h2>
                <button onClick={() => setSelectedCall(null)} className="close-btn">
                  <X style={{ width: 20, height: 20 }} />
                </button>
              </div>

              <div className="info-card">
                <div className="info-row">
                  <span className="info-label">Caller ID</span>
                  <span>{selectedCall.callerId}</span>
                </div>
                <div className="info-row">
                  <span className="info-label">Session ID</span>
                  <span className="call-id">{selectedCall.id}</span>
                </div>
              </div>

              {selectedCall.anomalies.length > 0 && (
                <div>
                  <p style={{ fontSize: '0.75rem', color: '#f43f5e', fontWeight: 'bold' }}>Detected Anomalies:</p>
                  {selectedCall.anomalies.map((item, idx) => (
                    <div key={idx} className="anomaly-box">
                      <AlertTriangle style={{ width: 16, height: 16, flexShrink: 0 }} />
                      <span>{item}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <button className="export-btn" style={{ width: '100%', justifyContent: 'center' }}>
              <FileText style={{ width: 16, height: 16 }} />
              <span>Export Forensic Report</span>
            </button>
          </div>
        </div>
      )}

      {/* Standalone Bottom Export Footer Bar */}
      <div className="bottom-footer-bar">
        <span style={{ fontSize: '0.875rem', color: '#94a3b8' }}>
          Showing <strong>{filteredLogs.length}</strong> logged calls
        </span>
        <button onClick={() => handleExportCSV(filteredLogs)} className="export-btn">
          <Download style={{ width: 16, height: 16 }} />
          <span>Export Filtered CSV Data</span>
        </button>
      </div>

    </div>
  );
}