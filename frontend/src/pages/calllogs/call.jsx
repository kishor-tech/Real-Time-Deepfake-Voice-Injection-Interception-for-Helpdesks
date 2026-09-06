import React,{useState} from "react";
import './call.css';
import { 
  Search, 
  Filter, 
  ShieldAlert, 
  CheckCircle, 
  AlertTriangle, 
  PhoneOff, 
  Phone, 
  Clock, 
  Calendar, 
  Download, 
  ChevronRight, 
  X,
  Play,
  FileText
} from 'lucide-react';

const MOCK_CALL_LOGS = [
  {
    id: "CALL-2026-8901",
    callerId: "+1 (555) 019-2834",
    timestamp: "2026-09-04 14:32:10",
    duration: "00:02:14",
    agent: "Desk #04 (Alex M.)",
    riskScore: 94.2,
    status: "Deepfake Blocked",
    attackType: "AI Voice Clone (TTS) + Direct Software Injection",
    actionTaken: "Terminated by Agent",
    audioUrl: "call_sample_8901.wav",
    anomalies: [
      "Unnatural vocal pitch stability (<2.1% drift)",
      "Digital software routing signature detected",
      "Synthetic phase coherence mismatch at 00:01:45"
    ]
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
    actionTaken: "Call Completed",
    audioUrl: "call_sample_8902.wav",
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
    attackType: "Voice Conversion (RVC Artifacts)",
    actionTaken: "Escalated to Security",
    audioUrl: "call_sample_8903.wav",
    anomalies: [
      "Moderate pitch frequency jitter",
      "High frequency spectral distortion"
    ]
  },
  {
    id: "CALL-2026-8904",
    callerId: "+1 (555) 456-7890",
    timestamp: "2026-09-04 12:10:45",
    duration: "00:03:22",
    agent: "Desk #04 (Alex M.)",
    riskScore: 98.9,
    status: "Deepfake Blocked",
    attackType: "Real-Time AI Voice Clone",
    actionTaken: "Auto-Terminated",
    audioUrl: "call_sample_8904.wav",
    anomalies: [
      "Sub-audible digital injection header",
      "Absence of acoustic room reverberation"
    ]
  },
  {
    id: "CALL-2026-8905",
    callerId: "+1 (555) 678-1234",
    timestamp: "2026-09-04 11:05:19",
    duration: "00:04:12",
    agent: "Desk #03 (Emily T.)",
    riskScore: 1.8,
    status: "Verified Human",
    attackType: "None",
    actionTaken: "Call Completed",
    audioUrl: "call_sample_8905.wav",
    anomalies: []
  }
];

const CallLogs = () => {
    const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [selectedCall, setSelectedCall] = useState(null);

  // -------------------------------------------------------------
  // Differentiating Function 1: Log Filtering Logic
  // -------------------------------------------------------------
  const filteredLogs = MOCK_CALL_LOGS.filter(log => {
    const matchesSearch = log.callerId.includes(searchTerm) || 
                          log.id.toLowerCase().includes(searchTerm.toLowerCase()) ||
                          log.agent.toLowerCase().includes(searchTerm.toLowerCase());
    
    if (filterStatus === 'ALL') return matchesSearch;
    if (filterStatus === 'DEEPFAKE') return matchesSearch && log.status === 'Deepfake Blocked';
    if (filterStatus === 'VERIFIED') return matchesSearch && log.status === 'Verified Human';
    if (filterStatus === 'SUSPICIOUS') return matchesSearch && log.status === 'Suspicious';
    return matchesSearch;
  });


  const handleExportCSV = (logsToExport) => {
    const headers = ["Call ID", "Caller ID", "Timestamp", "Duration", "Agent", "Risk Score (%)", "Status", "Attack Type"];
    const csvRows = [
      headers.join(','),
      ...logsToExport.map(log => [
        `"${log.id}"`,
        `"${log.callerId}"`,
        `"${log.timestamp}"`,
        `"${log.duration}"`,
        `"${log.agent}"`,
        log.riskScore,
        `"${log.status}"`,
        `"${log.attackType}"`
      ].join(','))
    ];

    const csvContent = "data:text/csv;charset=utf-8," + csvRows.join("\n");
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `VoiceGuard_Call_Logs_${new Date().toISOString().slice(0,10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="min-h-screen bg-[#0F172A] text-[#F8FAFC] font-sans p-6 pb-28">
      
      {/* Header */}
      <div className="pb-6 mb-6 border-b border-[#334155]">
        <h1 className="text-2xl font-bold tracking-tight text-[#F8FAFC]">Call Analytics & Threat Logs</h1>
        <p className="text-sm text-[#94A3B8] mt-1">Review historical inbound audio streams, deepfake detections, and agent actions.</p>
      </div>

      {/* Analytics Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="bg-[#1E293B] border border-[#334155] rounded-xl p-4">
          <p className="text-xs font-semibold text-[#94A3B8] uppercase tracking-wider">Total Calls Scanned</p>
          <div className="flex items-center justify-between mt-2">
            <span className="text-2xl font-bold font-mono">1,248</span>
            <Phone className="w-6 h-6 text-[#6366F1]" />
          </div>
        </div>

        <div className="bg-[#1E293B] border border-[#334155] rounded-xl p-4">
          <p className="text-xs font-semibold text-[#94A3B8] uppercase tracking-wider">Deepfakes Blocked</p>
          <div className="flex items-center justify-between mt-2">
            <span className="text-2xl font-bold font-mono text-[#F43F5E]">42</span>
            <ShieldAlert className="w-6 h-6 text-[#F43F5E]" />
          </div>
        </div>

        <div className="bg-[#1E293B] border border-[#334155] rounded-xl p-4">
          <p className="text-xs font-semibold text-[#94A3B8] uppercase tracking-wider">Verified Human Calls</p>
          <div className="flex items-center justify-between mt-2">
            <span className="text-2xl font-bold font-mono text-[#10B981]">1,180</span>
            <CheckCircle className="w-6 h-6 text-[#10B981]" />
          </div>
        </div>

        <div className="bg-[#1E293B] border border-[#334155] rounded-xl p-4">
          <p className="text-xs font-semibold text-[#94A3B8] uppercase tracking-wider">Attack Prevention Rate</p>
          <div className="flex items-center justify-between mt-2">
            <span className="text-2xl font-bold font-mono text-[#6366F1]">100%</span>
            <AlertTriangle className="w-6 h-6 text-[#F59E0B]" />
          </div>
        </div>
      </div>

      {/* Filter and Search Toolbar */}
      <div className="bg-[#1E293B] border border-[#334155] rounded-xl p-4 mb-6 flex flex-col md:flex-row items-center justify-between gap-4">
        
        {/* Search Bar */}
        <div className="relative w-full md:w-96">
          <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-[#94A3B8]" />
          <input 
            type="text"
            placeholder="Search by Caller ID, Call ID, or Agent..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-[#0F172A] border border-[#334155] text-[#F8FAFC] text-sm pl-9 pr-4 py-2 rounded-lg focus:outline-none focus:border-[#6366F1]"
          />
        </div>

        {/* Status Filter Buttons */}
        <div className="flex items-center space-x-2 w-full md:w-auto overflow-x-auto pb-2 md:pb-0">
          <Filter className="w-4 h-4 text-[#94A3B8] mr-1 hidden sm:block" />
          {[
            { label: 'All Logs', value: 'ALL' },
            { label: 'Deepfakes', value: 'DEEPFAKE' },
            { label: 'Suspicious', value: 'SUSPICIOUS' },
            { label: 'Verified', value: 'VERIFIED' },
          ].map((btn) => (
            <button
              key={btn.value}
              onClick={() => setFilterStatus(btn.value)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors whitespace-nowrap ${
                filterStatus === btn.value 
                  ? 'bg-[#6366F1] text-white' 
                  : 'bg-[#0F172A] text-[#94A3B8] hover:text-[#F8FAFC] border border-[#334155]'
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      {/* Call Logs Table */}
      <div className="bg-[#1E293B] border border-[#334155] rounded-xl overflow-hidden shadow-lg">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-[#0F172A] border-b border-[#334155] text-[#94A3B8] text-xs uppercase tracking-wider">
                <th className="py-3 px-4">Call ID</th>
                <th className="py-3 px-4">Caller ID</th>
                <th className="py-3 px-4">Date & Time</th>
                <th className="py-3 px-4">Duration</th>
                <th className="py-3 px-4">Risk Score</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#334155]">
              {filteredLogs.map((log) => (
                <tr 
                  key={log.id} 
                  onClick={() => setSelectedCall(log)}
                  className="hover:bg-[#334155]/40 transition-colors cursor-pointer group"
                >
                  <td className="py-3.5 px-4 font-mono text-xs font-semibold text-[#6366F1]">{log.id}</td>
                  <td className="py-3.5 px-4 font-medium text-[#F8FAFC]">{log.callerId}</td>
                  <td className="py-3.5 px-4 text-[#94A3B8] text-xs">{log.timestamp}</td>
                  <td className="py-3.5 px-4 font-mono text-xs text-[#94A3B8]">{log.duration}</td>
                  
                  {/* Risk Score Meter */}
                  <td className="py-3.5 px-4 font-mono font-bold">
                    <span className={
                      log.riskScore > 80 ? 'text-[#F43F5E]' : 
                      log.riskScore > 40 ? 'text-[#F59E0B]' : 'text-[#10B981]'
                    }>
                      {log.riskScore}%
                    </span>
                  </td>

                  {/* Status Badge */}
                  <td className="py-3.5 px-4">
                    <span className={`inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-md text-xs font-medium border ${
                      log.status === 'Deepfake Blocked' 
                        ? 'bg-[#F43F5E]/10 text-[#F43F5E] border-[#F43F5E]/30' :
                      log.status === 'Suspicious'
                        ? 'bg-[#F59E0B]/10 text-[#F59E0B] border-[#F59E0B]/30' :
                        'bg-[#10B981]/10 text-[#10B981] border-[#10B981]/30'
                    }`}>
                      {log.status === 'Deepfake Blocked' && <ShieldAlert className="w-3.5 h-3.5" />}
                      {log.status === 'Suspicious' && <AlertTriangle className="w-3.5 h-3.5" />}
                      {log.status === 'Verified Human' && <CheckCircle className="w-3.5 h-3.5" />}
                      <span>{log.status}</span>
                    </span>
                  </td>

                  <td className="py-3.5 px-4 text-right">
                    <ChevronRight className="w-5 h-5 text-[#94A3B8] group-hover:text-[#F8FAFC] inline-block transition-transform group-hover:translate-x-1" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Inspect Call Drawer (Slide-out panel for selected log) */}
      {selectedCall && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex justify-end z-50">
          <div className="w-full max-w-md bg-[#1E293B] border-l border-[#334155] h-full p-6 overflow-y-auto flex flex-col justify-between shadow-2xl">
            
            <div>
              {/* Drawer Top */}
              <div className="flex items-center justify-between pb-4 mb-4 border-b border-[#334155]">
                <h2 className="text-lg font-bold text-[#F8FAFC]">Call Inspection Details</h2>
                <button 
                  onClick={() => setSelectedCall(null)}
                  className="p-1 rounded-lg hover:bg-[#334155] text-[#94A3B8] hover:text-[#F8FAFC]"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Call Overview Card */}
              <div className="bg-[#0F172A] p-4 rounded-xl border border-[#334155] space-y-3 mb-6">
                <div className="flex justify-between items-center">
                  <span className="text-xs text-[#94A3B8]">Caller ID</span>
                  <span className="font-semibold text-[#F8FAFC]">{selectedCall.callerId}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-xs text-[#94A3B8]">Session ID</span>
                  <span className="font-mono text-xs text-[#6366F1]">{selectedCall.id}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-xs text-[#94A3B8]">Date & Time</span>
                  <span className="text-xs text-[#F8FAFC]">{selectedCall.timestamp}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-xs text-[#94A3B8]">Assigned Agent</span>
                  <span className="text-xs text-[#F8FAFC]">{selectedCall.agent}</span>
                </div>
              </div>

              {/* Deepfake Analysis Results */}
              <div className="space-y-4 mb-6">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#94A3B8]">Threat Assessment</h3>
                
                <div className="bg-[#0F172A] p-4 rounded-xl border border-[#334155] text-center">
                  <p className="text-xs text-[#94A3B8]">Deepfake Confidence Score</p>
                  <p className={`text-3xl font-extrabold font-mono mt-1 ${
                    selectedCall.riskScore > 80 ? 'text-[#F43F5E]' : 'text-[#10B981]'
                  }`}>
                    {selectedCall.riskScore}%
                  </p>
                  <p className="text-xs font-semibold uppercase mt-1 text-[#94A3B8]">{selectedCall.attackType}</p>
                </div>

                {/* Flagged Anomalies List */}
                {selectedCall.anomalies.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold text-[#F43F5E]">Detected Audio Artifacts:</p>
                    {selectedCall.anomalies.map((item, idx) => (
                      <div key={idx} className="bg-[#F43F5E]/10 border border-[#F43F5E]/30 p-2.5 rounded-lg text-xs text-[#F43F5E] flex items-start space-x-2">
                        <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Recorded Audio Replay Player */}
              <div className="space-y-2 mb-6">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#94A3B8]">Intercepted Recording</h3>
                <div className="bg-[#0F172A] p-3 rounded-xl border border-[#334155] flex items-center space-x-3">
                  <button className="p-2 bg-[#6366F1] hover:bg-[#6366F1]/80 rounded-full text-white">
                    <Play className="w-4 h-4 fill-white" />
                  </button>
                  <div className="flex-1">
                    <div className="h-1.5 bg-[#334155] rounded-full overflow-hidden">
                      <div className="h-full bg-[#6366F1] w-1/3"></div>
                    </div>
                    <div className="flex justify-between text-[10px] text-[#94A3B8] mt-1 font-mono">
                      <span>00:00:45</span>
                      <span>{selectedCall.duration}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Bottom Drawer Action Footer */}
            <div className="pt-4 border-t border-[#334155]">
              <button className="w-full py-2.5 bg-[#334155] hover:bg-[#334155]/80 text-[#F8FAFC] text-sm font-semibold rounded-lg flex items-center justify-center space-x-2">
                <FileText className="w-4 h-4" />
                <span>Export Forensic Report</span>
              </button>
            </div>

          </div>
        </div>
      )}

      {/* ------------------------------------------------------------- */}
      {/* ISOLATED BOTTOM EXPORT FOOTER BAR                           */}
      {/* ------------------------------------------------------------- */}
      <div className="fixed bottom-0 left-0 right-0 bg-[#0F172A]/95 border-t border-[#334155] backdrop-blur-md px-6 py-3.5 flex items-center justify-between z-40 shadow-2xl">
        <div className="flex items-center space-x-3">
          <span className="w-2 h-2 rounded-full bg-[#10B981] animate-pulse"></span>
          <span className="text-xs text-[#94A3B8]">
            Showing <strong className="text-[#F8FAFC] font-mono">{filteredLogs.length}</strong> of <strong className="text-[#F8FAFC] font-mono">{MOCK_CALL_LOGS.length}</strong> logged calls
          </span>
        </div>

        {/* Separate Bottom Export CSV Trigger */}
        <button 
          onClick={() => handleExportCSV(filteredLogs)}
          className="flex items-center space-x-2 px-5 py-2.5 bg-[#6366F1] hover:bg-[#6366F1]/80 text-white font-semibold rounded-lg text-sm transition-all shadow-lg shadow-[#6366F1]/20 cursor-pointer"
        >
          <Download className="w-4 h-4" />
          <span>Export Filtered CSV Data</span>
        </button>
      </div>

    </div>
  );

}
export default CallLogs;
