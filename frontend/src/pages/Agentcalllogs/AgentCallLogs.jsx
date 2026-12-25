import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RefreshCw, Search } from "lucide-react";
import api from "../../api/axios";
import Navbar from "../../components/Navbar";
import "./AgentCallLogs.css";

export default function AgentCallLogs() {
  const [logs, setLogs] = useState([]);
  const [metrics, setMetrics] = useState({});
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exportScope, setExportScope] = useState("filtered");
  const [exportStatus, setExportStatus] = useState("");
  const [page, setPage] = useState(1);
  const [pageInfo, setPageInfo] = useState({ total: 0, pages: 1 });
  const [pdfStatus, setPdfStatus] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [logResponse, metricResponse] = await Promise.all([
        api.get("/call-logs/page", { params: { search, status, page, page_size: 20 } }),
        api.get("/call-logs/metrics"),
      ]);
      setLogs(logResponse.data.records || []);
      setPageInfo({
        total: logResponse.data.total || 0,
        pages: logResponse.data.pages || 1,
      });
      setMetrics(metricResponse.data || {});
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load authorized call records.");
      setLogs([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { setPage(1); }, [search, status]);
  useEffect(() => { load(); }, [search, status, page]);

  const exportCsv = async () => {
    setExportStatus("Preparing CSV...");
    try {
      const params = exportScope === "filtered" ? { search, status } : { search: "", status: "ALL" };
      const response = await api.get("/call-logs/export/csv", { params, responseType: "blob" });
      const url = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `voiceguard_agent_call_logs_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      setExportStatus("CSV downloaded.");
    } catch (err) {
      setExportStatus(err.response?.data?.detail || "Unable to export call logs.");
    }
  };

  const downloadPdf = async (url, filename) => {
    setPdfStatus("Preparing PDF...");
    try {
      const response = await api.get(url, { responseType: "blob" });
      if (!response.data || response.data.size === 0) throw new Error("The generated PDF was empty.");
      const objectUrl = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(objectUrl);
      setPdfStatus("PDF downloaded.");
    } catch (err) {
      setPdfStatus(err.response?.data?.detail || err.message || "Unable to download PDF.");
    }
  };

  return (
    <div className="agent-calllogs">
      <Navbar isOnline />
      <main>
        <div className="agent-calllogs-heading">
          <div><p>Agent Workspace</p><h1>Call Logs</h1></div>
          <div className="agent-export-actions">
            <select aria-label="CSV export scope" value={exportScope} onChange={(event) => setExportScope(event.target.value)}>
              <option value="filtered">Export filtered results</option>
              <option value="all">Export all authorized records</option>
            </select>
            <button onClick={exportCsv}>Export CSV</button>
            <button onClick={load}><RefreshCw size={17} />Refresh</button>
          </div>
        </div>
        {exportStatus && <p className="agent-export-status">{exportStatus}</p>}
        <div className="agent-overall-pdf">
          <button type="button" onClick={() => downloadPdf("/call-logs/agent/overall-report", "VoiceGuard_Agent_Overall_Report.pdf")}>Download Overall PDF Report</button>
          {pdfStatus && <span>{pdfStatus}</span>}
        </div>
        <div className="agent-calllogs-metrics">
          <div><span>Total Calls</span><strong>{metrics.total_calls ?? 0}</strong></div>
          <div><span>Completed</span><strong>{metrics.completed_calls ?? 0}</strong></div>
          <div><span>Deepfake Risk</span><strong>{metrics.deepfakes_blocked ?? 0}</strong></div>
          <div><span>Active</span><strong>{metrics.active_calls ?? 0}</strong></div>
        </div>
        <div className="agent-calllogs-toolbar">
          <label><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search customer or call ID" /></label>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="ALL">All status</option>
            <option value="completed">Completed</option>
            <option value="active">Active</option>
            <option value="ringing">Pending/Ringing</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
        {loading && <div className="agent-calllogs-state">Loading call records...</div>}
        {!loading && error && <div className="agent-calllogs-state error"><span>{error}</span><button onClick={load}>Retry</button></div>}
        {!loading && !error && logs.length === 0 && <div className="agent-calllogs-state">No authorized call records found.</div>}
        {!loading && !error && logs.length > 0 && (
          <>
          <div className="agent-calllogs-table">
            <table>
              <thead><tr><th>Call ID</th><th>Customer</th><th>Date & Time</th><th>Duration</th><th>Voice Analysis</th><th>Risk</th><th>Attack Type</th><th>Status</th><th>Anomalies</th><th>Individual PDF Report</th></tr></thead>
              <tbody>{logs.map((log) => (
                <tr key={log.call_id || log.id}>
                  <td>{log.call_id || log.id}</td>
                  <td>{log.customer_name || log.caller_id || "-"}</td>
                  <td>{formatTimestamp(log.timestamp || log.created_at || log.start_time || log.started_at)}</td>
                  <td>{formatDuration(log.duration)}</td>
                  <td>{log.detection_status || "NOT_ANALYZED"}</td>
                  <td>{log.risk_score == null ? "Unavailable" : `${Number(log.risk_score).toFixed(1)}%`}</td>
                  <td>{log.attack_type || "-"}</td>
                  <td>{log.status}</td>
                  <td>{(log.anomalies || []).join("; ") || "-"}</td>
                  <td><button type="button" className="individual-pdf-button" onClick={() => downloadPdf(`/call-logs/${encodeURIComponent(log.call_id || log.id)}/report`, `VoiceGuard_Individual_Report_${log.call_id || log.id}.pdf`)}>Download PDF</button></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
          <div className="agent-calllogs-cards">
            {logs.map((log) => (
              <article key={`agent-card-${log.call_id || log.id}`}>
                <div><span>Call ID</span><strong>{log.call_id || log.id}</strong></div>
                <div><span>Customer</span><strong>{log.customer_name || log.caller_id || "-"}</strong></div>
                <div><span>Date &amp; Time</span><strong>{formatTimestamp(log.timestamp || log.created_at || log.start_time || log.started_at)}</strong></div>
                <div><span>Duration</span><strong>{formatDuration(log.duration)}</strong></div>
                <div><span>Status</span><strong>{log.status}</strong></div>
                <div><span>AI Risk</span><strong>{Number(log.risk_score || 0).toFixed(1)}%</strong></div>
                <div><span>Detection</span><strong>{log.detection_status || "-"}</strong></div>
              </article>
            ))}
          </div>
          </>
        )}
        {!loading && !error && pageInfo.total > 0 && (
          <div className="agent-pagination">
            <button type="button" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</button>
            <span>Page {page} of {pageInfo.pages} · {pageInfo.total} records</span>
            <button type="button" disabled={page >= pageInfo.pages} onClick={() => setPage((value) => value + 1)}>Next</button>
          </div>
        )}
        <Link className="agent-calllogs-back" to="/agentdashboard">Back to Agent Dashboard</Link>
      </main>
    </div>
  );
}

function formatDuration(value) {
  const seconds = typeof value === "number" ? value : parseInt(value, 10) || 0;
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remaining).padStart(2, "0")}`;
}

function formatTimestamp(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date unavailable";
  return date.toLocaleString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
