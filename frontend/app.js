/* React 18 Application for Household Energy Multi-Agent System */
const { useState, useEffect, useRef } = React;

function App() {
  const [presets, setPresets] = useState([]);
  const [selectedPresetId, setSelectedPresetId] = useState("HH-PUNE-3BHK-TECH");
  const [currentInput, setCurrentInput] = useState(null);
  const [activeTab, setActiveTab] = useState("workflow"); // workflow | forecast | anomalies | deliberation | roadmap
  
  // Workflow Execution State
  const [isRunning, setIsRunning] = useState(false);
  const [currentAgent, setCurrentAgent] = useState(null); // ProfilingAgent, ForecastingAgent, StrategyAgent, CriticAgent, Completed
  const [activeStep, setActiveStep] = useState(0);
  const [logs, setLogs] = useState([]);
  const [deliberationHistory, setDeliberationHistory] = useState([]);
  const [workflowResult, setWorkflowResult] = useState(null);
  
  // Interactive Roadmap Simulation State (selected action IDs)
  const [appliedActionIds, setAppliedActionIds] = useState(new Set());
  
  // Backend Status
  const [serverStatus, setServerStatus] = useState("checking");
  const [llmMode, setLlmMode] = useState("algorithmic_expert");

  const terminalRef = useRef(null);
  const loadChartRef = useRef(null);
  const chartInstanceRef = useRef(null);

  // 1. Initial Load: Fetch presets and health
  useEffect(() => {
    fetchHealth();
    fetchPresets();
  }, []);

  // Auto-scroll terminal when new thoughts arrive
  useEffect(() => {
    if (terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
    }
  }, [logs]);

  // Re-render chart when forecast changes or tab switches to forecast
  useEffect(() => {
    if (activeTab === "forecast" && workflowResult?.forecast) {
      renderHourlyChart(workflowResult.forecast.hourly_load_curve);
    }
  }, [activeTab, workflowResult]);

  const fetchHealth = async () => {
    try {
      const res = await fetch("/api/health");
      const data = await res.json();
      setServerStatus("online");
      setLlmMode(data.llm_engine_mode || "algorithmic_expert");
    } catch (e) {
      setServerStatus("offline");
    }
  };

  const fetchPresets = async () => {
    try {
      const res = await fetch("/api/presets");
      const data = await res.json();
      setPresets(data);
      if (data.length > 0) {
        setCurrentInput(JSON.parse(JSON.stringify(data[0])));
      }
    } catch (e) {
      console.error("Failed to load presets:", e);
    }
  };

  const handleSelectPreset = (presetId) => {
    setSelectedPresetId(presetId);
    const p = presets.find((x) => x.household_id === presetId);
    if (p) {
      setCurrentInput(JSON.parse(JSON.stringify(p)));
      setWorkflowResult(null);
      setLogs([]);
      setDeliberationHistory([]);
      setCurrentAgent(null);
      setActiveStep(0);
      setAppliedActionIds(new Set());
    }
  };

  // Run the Multi-Agent System via SSE Stream
  const runAgentWorkflow = async () => {
    if (!currentInput || isRunning) return;
    setIsRunning(true);
    setLogs([]);
    setDeliberationHistory([]);
    setWorkflowResult(null);
    setCurrentAgent("ProfilingAgent");
    setActiveStep(1);
    setActiveTab("workflow");

    try {
      const response = await fetch("/api/workflow/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentInput)
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop(); // keep remainder

        for (const block of lines) {
          if (!block.trim()) continue;
          const matchEvent = block.match(/^event:\s*(.+)$/m);
          const matchData = block.match(/^data:\s*(.+)$/m);

          if (matchEvent && matchData) {
            const eventName = matchEvent[1].trim();
            const dataObj = JSON.parse(matchData[1]);
            handleSseEvent(eventName, dataObj);
          }
        }
      }
    } catch (err) {
      console.error("Stream failed, falling back to sync API:", err);
      // Fallback to sync API
      try {
        const syncRes = await fetch("/api/workflow/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(currentInput)
        });
        const finalData = await syncRes.json();
        setWorkflowResult(finalData);
        setLogs(finalData.agent_logs || []);
        setDeliberationHistory(finalData.deliberation_history || []);
        setCurrentAgent("Completed");
        setActiveStep(4);
        initializeAppliedActions(finalData.final_action_plan);
      } catch (syncErr) {
        alert("Workflow execution error: " + syncErr.message);
      }
    } finally {
      setIsRunning(false);
    }
  };

  const handleSseEvent = (eventName, data) => {
    switch (eventName) {
      case "state_change":
        setCurrentAgent(data.current_agent);
        setActiveStep(data.step);
        break;
      case "agent_thought":
        setLogs((prev) => [...prev, data]);
        break;
      case "deliberation_round":
        setDeliberationHistory((prev) => [...prev, data]);
        break;
      case "workflow_complete":
        setWorkflowResult(data);
        setCurrentAgent("Completed");
        setActiveStep(4);
        initializeAppliedActions(data.final_action_plan);
        break;
      default:
        break;
    }
  };

  const initializeAppliedActions = (actions) => {
    if (!actions) return;
    const initial = new Set();
    // Default apply Tier 1 zero-cost and Tier 2 low-cost actions
    actions.forEach((a) => {
      if (a.tier.includes("Tier 1") || a.tier.includes("Tier 2")) {
        initial.add(a.id);
      }
    });
    setAppliedActionIds(initial);
  };

  const toggleActionApplied = (actionId) => {
    setAppliedActionIds((prev) => {
      const next = new Set(prev);
      if (next.has(actionId)) {
        next.delete(actionId);
      } else {
        next.add(actionId);
      }
      return next;
    });
  };

  // Calculate live simulated savings from applied actions
  const calculateSimulatedSavings = () => {
    if (!workflowResult) return { kwhSaved: 0, inrSaved: 0, newBill: 0, capex: 0, co2Saved: 0 };
    const baseBill = workflowResult.forecast.bill_breakdown.gross_monthly_bill_inr;
    let kwhSaved = 0;
    let inrSaved = 0;
    let capex = 0;
    let co2Saved = 0;

    workflowResult.final_action_plan.forEach((act) => {
      if (appliedActionIds.has(act.id)) {
        kwhSaved += act.monthly_kwh_saved;
        inrSaved += act.monthly_inr_saved;
        capex += act.upfront_cost_inr;
        co2Saved += act.co2_saved_kg_month;
      }
    });

    const newBill = Math.max(0, baseBill - inrSaved);
    return {
      kwhSaved: Math.round(kwhSaved * 10) / 10,
      inrSaved: Math.round(inrSaved),
      newBill: Math.round(newBill),
      capex: Math.round(capex),
      co2Saved: Math.round(co2Saved * 10) / 10
    };
  };

  const renderHourlyChart = (hourlyData) => {
    if (!loadChartRef.current || !hourlyData) return;
    if (chartInstanceRef.current) {
      chartInstanceRef.current.destroy();
    }

    const ctx = loadChartRef.current.getContext("2d");
    const labels = hourlyData.map((d) => d.hour_label);
    const baseLoads = hourlyData.map((d) => d.base_load_kw);
    const coolingLoads = hourlyData.map((d) => d.cooling_kw);
    const applianceLoads = hourlyData.map((d) => d.appliance_kw);
    const totalLoads = hourlyData.map((d) => d.total_kw);

    chartInstanceRef.current = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Total Power Demand (kW)",
            data: totalLoads,
            borderColor: "#10B981",
            backgroundColor: "rgba(16, 185, 129, 0.15)",
            fill: true,
            tension: 0.35,
            borderWidth: 3,
            pointRadius: 3,
            pointHoverRadius: 6
          },
          {
            label: "HVAC / Cooling (kW)",
            data: coolingLoads,
            borderColor: "#06B6D4",
            backgroundColor: "transparent",
            borderDash: [5, 5],
            borderWidth: 2,
            tension: 0.35,
            pointRadius: 0
          },
          {
            label: "Base & Vampire Idle (kW)",
            data: baseLoads,
            borderColor: "#64748B",
            backgroundColor: "transparent",
            borderDash: [2, 2],
            borderWidth: 1.5,
            tension: 0.2,
            pointRadius: 0
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "top",
            labels: { color: "#94A3B8", font: { family: "Plus Jakarta Sans", size: 12 } }
          },
          tooltip: {
            backgroundColor: "#0F172A",
            titleColor: "#F8FAFC",
            bodyColor: "#94A3B8",
            borderColor: "#334155",
            borderWidth: 1
          }
        },
        scales: {
          x: {
            grid: { color: "rgba(255, 255, 255, 0.05)" },
            ticks: { color: "#64748B", font: { size: 11 } }
          },
          y: {
            title: { display: true, text: "Demand (kW)", color: "#94A3B8" },
            grid: { color: "rgba(255, 255, 255, 0.05)" },
            ticks: { color: "#64748B", font: { size: 11 } },
            beginAtZero: true
          }
        }
      }
    });
  };

  const simulated = calculateSimulatedSavings();

  return (
    <div className="min-h-screen pb-16">
      {/* Top University & System Header */}
      <header className="border-b border-gray-800 bg-slate-950/80 backdrop-blur sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center font-black text-slate-950 shadow-lg shadow-emerald-900/40">
              ⚡
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-lg text-white tracking-tight">
                  Topic 20: Household Energy Agentic AI
                </span>
                <span className="px-2 py-0.5 text-xs font-semibold rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  AY 2026-27
                </span>
              </div>
              <p className="text-xs text-gray-400">
                Bharati Vidyapeeth (Deemed to be University) College of Engineering, Pune — B.Tech (CSBS)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800">
              <span className={`w-2 h-2 rounded-full ${serverStatus === "online" ? "bg-emerald-400 animate-pulse" : "bg-rose-500"}`}></span>
              <span className="text-gray-300 font-mono">Backend: {serverStatus}</span>
            </div>
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-teal-400 font-mono">
              <span>Engine: {llmMode === "gemini_api" ? "Gemini 2.5 Flash" : "Algorithmic Expert"}</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="max-w-7xl mx-auto px-4 pt-6 space-y-6">
        
        {/* Scenario Presets & Configuration Bar */}
        <section className="glass-panel rounded-2xl p-4 sm:p-5">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div>
              <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-2">
                Select Tested Household Scenario
              </h2>
              <div className="flex flex-wrap gap-2">
                {presets.map((p) => (
                  <button
                    key={p.household_id}
                    onClick={() => handleSelectPreset(p.household_id)}
                    disabled={isRunning}
                    className={`px-3.5 py-2 rounded-xl text-xs sm:text-sm font-medium transition-all ${
                      selectedPresetId === p.household_id
                        ? "bg-emerald-500 text-slate-950 font-bold shadow-md shadow-emerald-500/20"
                        : "bg-slate-800/80 hover:bg-slate-700 text-gray-300 border border-slate-700/50"
                    } ${isRunning ? "opacity-50 cursor-not-allowed" : ""}`}
                  >
                    {p.name.split("(")[0]}
                    {p.constraints.is_tenant && (
                      <span className="ml-1.5 px-1.5 py-0.2 text-[10px] bg-amber-500/20 text-amber-300 rounded border border-amber-500/30">
                        Renter
                      </span>
                    )}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={runAgentWorkflow}
                disabled={isRunning}
                className={`w-full sm:w-auto px-6 py-3 rounded-xl font-bold text-sm flex items-center justify-center gap-2 transition-all ${
                  isRunning
                    ? "bg-slate-800 text-gray-400 cursor-not-allowed border border-slate-700"
                    : "bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 text-slate-950 shadow-lg shadow-emerald-500/25 active:scale-95"
                }`}
              >
                {isRunning ? (
                  <>
                    <svg className="animate-spin h-4 w-4 text-emerald-400" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
                    </svg>
                    <span>Collaborating Agents ({activeStep}/4)...</span>
                  </>
                ) : (
                  <>
                    <span>⚡ Launch Collaborative Multi-Agent System</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Current Household Attributes Summary */}
          {currentInput && (
            <div className="mt-4 pt-4 border-t border-slate-800/80 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3 text-xs">
              <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <span className="text-gray-500 block">Occupants & Area</span>
                <span className="text-gray-200 font-medium">{currentInput.occupants_count} pers • {currentInput.square_feet} sq ft</span>
              </div>
              <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <span className="text-gray-500 block">Season / Climate</span>
                <span className="text-emerald-400 font-medium capitalize">{currentInput.season} (Pune 38°C)</span>
              </div>
              <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <span className="text-gray-500 block">Property Rights</span>
                <span className={`font-medium ${currentInput.constraints.is_tenant ? "text-amber-400" : "text-blue-400"}`}>
                  {currentInput.constraints.is_tenant ? "Tenant (Renter)" : "Homeowner (Owner)"}
                </span>
              </div>
              <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <span className="text-gray-500 block">CapEx Budget Cap</span>
                <span className="text-gray-200 font-medium">₹{currentInput.constraints.capital_budget_inr.toLocaleString()}</span>
              </div>
              <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <span className="text-gray-500 block">Cooling Tolerance</span>
                <span className="text-gray-200 font-medium">Min {currentInput.constraints.min_cooling_temp_c}°C</span>
              </div>
              <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <span className="text-gray-500 block">Appliances Tracked</span>
                <span className="text-teal-400 font-medium">{currentInput.appliances.length} Units Manifested</span>
              </div>
            </div>
          )}
        </section>

        {/* AGENTIC WORKFLOW IN ACTION: Visual Pipeline Nodes */}
        <section className="glass-panel rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <span>🤖 Agentic Architecture & Real-Time Pipeline</span>
              </h2>
              <p className="text-xs text-gray-400">
                Four collaborative agents with closed-loop simulation & critique deliberation
              </p>
            </div>
            {currentAgent && (
              <span className="text-xs px-2.5 py-1 rounded-full font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Phase: {currentAgent}
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            {/* Agent 1 */}
            <div className={`p-4 rounded-xl border transition-all ${
              currentAgent === "ProfilingAgent"
                ? "agent-node-active bg-cyan-950/40 border-cyan-500"
                : activeStep >= 1
                ? "bg-slate-900/90 border-cyan-500/40"
                : "bg-slate-900/40 border-slate-800 opacity-60"
            }`}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono text-cyan-400 font-semibold">AGENT 01</span>
                {activeStep >= 1 && <span className="text-xs text-emerald-400">✓ Done</span>}
              </div>
              <h3 className="font-bold text-sm text-gray-100">Data Intake & Profiling</h3>
              <p className="text-xs text-gray-400 mt-1">
                Normalizes appliances, computes duty cycles & phantom standby baseline.
              </p>
            </div>

            {/* Agent 2 */}
            <div className={`p-4 rounded-xl border transition-all ${
              currentAgent === "ForecastingAgent"
                ? "agent-node-active bg-indigo-950/40 border-indigo-500"
                : activeStep >= 2
                ? "bg-slate-900/90 border-indigo-500/40"
                : "bg-slate-900/40 border-slate-800 opacity-60"
            }`}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono text-indigo-400 font-semibold">AGENT 02</span>
                {activeStep >= 2 && <span className="text-xs text-emerald-400">✓ Done</span>}
              </div>
              <h3 className="font-bold text-sm text-gray-100">Forecasting & Anomaly</h3>
              <p className="text-xs text-gray-400 mt-1">
                MSEDCL slab modeling, 24h curve synthesis & algorithmic leak detection.
              </p>
            </div>

            {/* Agent 3 */}
            <div className={`p-4 rounded-xl border transition-all ${
              currentAgent === "StrategyAgent"
                ? "agent-node-active bg-emerald-950/40 border-emerald-500"
                : activeStep >= 3
                ? "bg-slate-900/90 border-emerald-500/40"
                : "bg-slate-900/40 border-slate-800 opacity-60"
            }`}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono text-emerald-400 font-semibold">AGENT 03</span>
                {activeStep >= 3 && <span className="text-xs text-emerald-400">✓ Done</span>}
              </div>
              <h3 className="font-bold text-sm text-gray-100">Strategy & Optimization</h3>
              <p className="text-xs text-gray-400 mt-1">
                Energy consultant: 3-tiered action plan and PM Surya Ghar solar sizing.
              </p>
            </div>

            {/* Agent 4 */}
            <div className={`p-4 rounded-xl border transition-all ${
              currentAgent === "CriticAgent"
                ? "agent-node-active bg-rose-950/40 border-rose-500"
                : activeStep >= 4
                ? "bg-slate-900/90 border-teal-500/40"
                : "bg-slate-900/40 border-slate-800 opacity-60"
            }`}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono text-rose-400 font-semibold">AGENT 04 (CRITIC)</span>
                {activeStep >= 4 && <span className="text-xs text-emerald-400">✓ Certified</span>}
              </div>
              <h3 className="font-bold text-sm text-gray-100">User Simulation & Critic</h3>
              <p className="text-xs text-gray-400 mt-1">
                Enforces budget limits, tenant rules, and triggers reflection loops.
              </p>
            </div>
          </div>

          {/* INNER MONOLOGUE / THOUGHT STREAM TERMINAL */}
          <div className="mt-4 terminal-window rounded-xl p-3">
            <div className="flex items-center justify-between pb-2 border-b border-gray-800 text-xs font-mono text-gray-400">
              <span className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block"></span>
                <span>Agents' Inner Monologue & Reasoning Stream</span>
              </span>
              <span>{logs.length} Thought Steps Logged</span>
            </div>
            <div ref={terminalRef} className="h-44 overflow-y-auto space-y-2 font-mono text-xs pt-2">
              {logs.length === 0 ? (
                <div className="text-gray-500 italic py-4 text-center">
                  Click "Launch Collaborative Multi-Agent System" to start real-time reasoning stream...
                </div>
              ) : (
                logs.map((l, idx) => (
                  <div key={idx} className="flex items-start gap-2 text-gray-300">
                    <span className="text-gray-500 shrink-0">[{new Date(l.timestamp * 1000).toLocaleTimeString()}]</span>
                    <span className={`font-semibold shrink-0 ${
                      l.agent_name.includes("Profiling") ? "text-cyan-400" :
                      l.agent_name.includes("Forecasting") ? "text-indigo-400" :
                      l.agent_name.includes("Strategy") ? "text-emerald-400" : "text-rose-400"
                    }`}>
                      {l.agent_name.split(" ")[0]}:
                    </span>
                    <span className="text-gray-300">{l.thought}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </section>

        {/* Navigation Tabs for Analytical Results */}
        {workflowResult && (
          <div className="space-y-6">
            <div className="flex border-b border-gray-800 gap-2 overflow-x-auto text-sm">
              <button
                onClick={() => setActiveTab("workflow")}
                className={`px-4 py-2.5 font-medium border-b-2 transition-all ${
                  activeTab === "workflow" ? "border-emerald-500 text-emerald-400" : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                📊 Executive Summary
              </button>
              <button
                onClick={() => setActiveTab("forecast")}
                className={`px-4 py-2.5 font-medium border-b-2 transition-all ${
                  activeTab === "forecast" ? "border-emerald-500 text-emerald-400" : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                📈 24h Load Curve & Tariffs
              </button>
              <button
                onClick={() => setActiveTab("anomalies")}
                className={`px-4 py-2.5 font-medium border-b-2 transition-all flex items-center gap-1.5 ${
                  activeTab === "anomalies" ? "border-emerald-500 text-emerald-400" : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                ⚠️ Anomaly Radar
                <span className="px-1.5 py-0.2 text-[10px] bg-amber-500/20 text-amber-300 rounded font-bold">
                  {workflowResult.forecast.anomaly_report.total_anomalies_detected}
                </span>
              </button>
              <button
                onClick={() => setActiveTab("deliberation")}
                className={`px-4 py-2.5 font-medium border-b-2 transition-all flex items-center gap-1.5 ${
                  activeTab === "deliberation" ? "border-emerald-500 text-emerald-400" : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                🔄 Critic Deliberation Dialogue
                <span className="px-1.5 py-0.2 text-[10px] bg-teal-500/20 text-teal-300 rounded font-bold">
                  {deliberationHistory.length} Rnds
                </span>
              </button>
              <button
                onClick={() => setActiveTab("roadmap")}
                className={`px-4 py-2.5 font-medium border-b-2 transition-all ${
                  activeTab === "roadmap" ? "border-emerald-500 text-emerald-400" : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                🌱 Interactive Energy Roadmap
              </button>
            </div>

            {/* TAB 1: EXECUTIVE SUMMARY */}
            {activeTab === "workflow" && (
              <div className="space-y-6">
                {/* Metric Cards Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="glass-card rounded-2xl p-4 border border-slate-700/50">
                    <span className="text-xs text-gray-400 block mb-1">Predicted Monthly Consumption</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-2xl font-black text-white">{workflowResult.forecast.predicted_monthly_kwh}</span>
                      <span className="text-xs text-emerald-400 font-medium">kWh/mo</span>
                    </div>
                    <span className="text-[11px] text-gray-500 mt-2 block">
                      ~{workflowResult.forecast.daily_average_kwh} kWh daily average
                    </span>
                  </div>

                  <div className="glass-card rounded-2xl p-4 border border-slate-700/50">
                    <span className="text-xs text-gray-400 block mb-1">MSEDCL Electricity Bill</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-2xl font-black text-white">₹{workflowResult.forecast.bill_breakdown.gross_monthly_bill_inr.toLocaleString()}</span>
                      <span className="text-xs text-gray-400">/mo</span>
                    </div>
                    <span className="text-[11px] text-gray-500 mt-2 block">
                      Effective Rate: ₹{workflowResult.forecast.bill_breakdown.effective_rate_per_kwh}/unit
                    </span>
                  </div>

                  <div className="glass-card rounded-2xl p-4 border border-amber-500/30 bg-amber-950/10">
                    <span className="text-xs text-amber-300 block mb-1">Identified Financial Leakage</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-2xl font-black text-amber-400">
                        ₹{workflowResult.forecast.anomaly_report.total_monthly_financial_loss_inr.toLocaleString()}
                      </span>
                      <span className="text-xs text-amber-400">/mo</span>
                    </div>
                    <span className="text-[11px] text-amber-300/70 mt-2 block">
                      {workflowResult.forecast.anomaly_report.total_excess_kwh_month} wasted kWh across {workflowResult.forecast.anomaly_report.total_anomalies_detected} anomalies
                    </span>
                  </div>

                  <div className="glass-card rounded-2xl p-4 border border-emerald-500/30 bg-emerald-950/10">
                    <span className="text-xs text-emerald-300 block mb-1">Verified Feasible Savings</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-2xl font-black text-emerald-400">
                        ₹{workflowResult.verification.total_monthly_savings_inr.toLocaleString()}
                      </span>
                      <span className="text-xs text-emerald-400">/mo</span>
                    </div>
                    <span className="text-[11px] text-emerald-300/70 mt-2 block">
                      Cuts bill by {Math.round((workflowResult.verification.total_monthly_savings_inr / workflowResult.forecast.bill_breakdown.gross_monthly_bill_inr) * 100)}%
                    </span>
                  </div>
                </div>

                {/* Verification Certificate Banner */}
                <div className="glass-panel rounded-2xl p-5 border border-emerald-500/40 bg-gradient-to-r from-emerald-950/30 via-slate-900 to-teal-950/30">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-2xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-2xl font-black border border-emerald-500/30">
                        🛡️
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="font-bold text-white text-base">User Simulation & Verification Certified</h3>
                          <span className="px-2 py-0.5 rounded text-xs bg-emerald-500 text-slate-950 font-bold">
                            Score: {workflowResult.verification.compliance_score}/100
                          </span>
                        </div>
                        <p className="text-xs text-gray-400 mt-0.5">
                          Verified by {workflowResult.verification.verified_by} • Guardrails: Budget (₹{workflowResult.verification.total_upfront_capex_inr.toLocaleString()} ≤ Cap), Tenancy ({currentInput.constraints.is_tenant ? "Tenant Compliant" : "Owner Rights"}), Comfort (&gt;={currentInput.constraints.min_cooling_temp_c}°C)
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <span className="text-xs text-gray-400 block">1st Year Net ROI</span>
                      <span className="text-lg font-black text-emerald-400 font-mono">
                        {workflowResult.verification.net_first_year_roi_pct > 300 ? ">300% (Near Zero CapEx)" : `${workflowResult.verification.net_first_year_roi_pct}%`}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Category Breakdown & Vampire Load Profile */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="glass-panel rounded-2xl p-5">
                    <h3 className="text-sm font-bold text-white mb-3">Load Distribution by Category</h3>
                    <div className="space-y-3">
                      {Object.entries(workflowResult.profile.category_breakdown_kwh).map(([cat, kwh]) => {
                        const pct = Math.round((kwh / workflowResult.profile.total_monthly_kwh) * 100);
                        return (
                          <div key={cat} className="space-y-1">
                            <div className="flex justify-between text-xs">
                              <span className="text-gray-300 font-medium">{cat}</span>
                              <span className="text-gray-400">{kwh} kWh ({pct}%)</span>
                            </div>
                            <div className="w-full bg-slate-800 rounded-full h-2">
                              <div
                                className="bg-gradient-to-r from-teal-500 to-emerald-400 h-2 rounded-full"
                                style={{ width: `${Math.min(100, pct)}%` }}
                              ></div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  <div className="glass-panel rounded-2xl p-5 flex flex-col justify-between">
                    <div>
                      <h3 className="text-sm font-bold text-white mb-2">Vampire Power & Environmental Footprint</h3>
                      <p className="text-xs text-gray-400 mb-4">
                        Continuous standby draw and greenhouse emissions quantification.
                      </p>
                      <div className="grid grid-cols-2 gap-3 text-xs mb-4">
                        <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800">
                          <span className="text-gray-400 block">Vampire Draw</span>
                          <span className="text-lg font-bold text-amber-400">{workflowResult.profile.vampire_load_kwh_month} kWh/mo</span>
                          <span className="text-[10px] text-gray-500 block">({workflowResult.profile.vampire_load_percentage}% of aggregate load)</span>
                        </div>
                        <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800">
                          <span className="text-gray-400 block">CO2 Emissions</span>
                          <span className="text-lg font-bold text-rose-400">{workflowResult.forecast.co2_emissions_kg_month} kg/mo</span>
                          <span className="text-[10px] text-gray-500 block">(Factor: 0.82 kg/kWh CEA)</span>
                        </div>
                      </div>
                    </div>

                    {workflowResult.solar_feasibility && (
                      <div className="p-3 rounded-xl bg-teal-950/20 border border-teal-500/30 text-xs">
                        <div className="flex justify-between items-center mb-1">
                          <span className="font-bold text-teal-300">☀️ Solar PV Feasibility Model</span>
                          <span className="text-teal-400 font-mono font-bold">{workflowResult.solar_feasibility.recommended_kwp} kWp</span>
                        </div>
                        <p className="text-[11px] text-gray-400">
                          Net CapEx: ₹{workflowResult.solar_feasibility.net_investment_inr.toLocaleString()} (after ₹{workflowResult.solar_feasibility.pm_surya_ghar_subsidy_inr.toLocaleString()} PM Surya Ghar subsidy) • Payback: {workflowResult.solar_feasibility.simple_payback_years} years.
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 2: 24-HOUR LOAD CURVE & TARIFFS */}
            {activeTab === "forecast" && (
              <div className="space-y-6">
                <div className="glass-panel rounded-2xl p-5">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
                    <div>
                      <h3 className="text-base font-bold text-white">Simulated 24-Hour Load Profile</h3>
                      <p className="text-xs text-gray-400">
                        Visualizing base load, afternoon HVAC cooling pulse, and 18:00 - 22:00 peak grid window
                      </p>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                      <span className="w-3 h-3 bg-amber-500/20 border border-amber-500 inline-block rounded"></span>
                      <span className="text-gray-300">Peak Window (18:00 - 22:00 ToD Surcharge)</span>
                    </div>
                  </div>
                  <div className="h-72 w-full">
                    <canvas ref={loadChartRef}></canvas>
                  </div>
                </div>

                {/* MSEDCL Telescopic Slab Decomposition */}
                <div className="glass-panel rounded-2xl p-5">
                  <h3 className="text-base font-bold text-white mb-2">MSEDCL LT-I Telescopic Slab Tariff Decomposition</h3>
                  <p className="text-xs text-gray-400 mb-4">
                    Exact billing tiers calculated for Maharashtra residential consumers in Pune.
                  </p>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-900/80 text-gray-400 uppercase font-mono">
                        <tr>
                          <th className="py-2.5 px-3">Tariff Slab Tier</th>
                          <th className="py-2.5 px-3">Units in Slab</th>
                          <th className="py-2.5 px-3">Rate (₹/kWh)</th>
                          <th className="py-2.5 px-3 text-right">Amount (₹)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {workflowResult.forecast.bill_breakdown.slabs.map((slab, i) => (
                          <tr key={i} className="hover:bg-slate-800/40">
                            <td className="py-2.5 px-3 font-medium text-gray-200">{slab.slab_name}</td>
                            <td className="py-2.5 px-3 text-gray-400">{slab.units_in_slab} units</td>
                            <td className="py-2.5 px-3 text-gray-400 font-mono">₹{slab.rate_per_unit}</td>
                            <td className="py-2.5 px-3 text-right font-mono font-bold text-gray-200">₹{slab.amount_inr.toLocaleString()}</td>
                          </tr>
                        ))}
                        <tr className="bg-slate-900/40 font-medium">
                          <td className="py-2.5 px-3 text-gray-400">Fixed Demand Charge (Connected Load)</td>
                          <td className="py-2.5 px-3 text-gray-500">—</td>
                          <td className="py-2.5 px-3 text-gray-500">—</td>
                          <td className="py-2.5 px-3 text-right font-mono">₹{workflowResult.forecast.bill_breakdown.fixed_charges_inr}</td>
                        </tr>
                        <tr className="bg-slate-900/40 font-medium">
                          <td className="py-2.5 px-3 text-gray-400">Fuel Adjustment Charges (FAC @ ₹0.35/u)</td>
                          <td className="py-2.5 px-3 text-gray-500">—</td>
                          <td className="py-2.5 px-3 text-gray-500">—</td>
                          <td className="py-2.5 px-3 text-right font-mono">₹{workflowResult.forecast.bill_breakdown.fuel_adjustment_charge_inr}</td>
                        </tr>
                        <tr className="bg-slate-900/40 font-medium">
                          <td className="py-2.5 px-3 text-gray-400">Electricity Duty (16%)</td>
                          <td className="py-2.5 px-3 text-gray-500">—</td>
                          <td className="py-2.5 px-3 text-gray-500">—</td>
                          <td className="py-2.5 px-3 text-right font-mono">₹{workflowResult.forecast.bill_breakdown.electricity_duty_inr}</td>
                        </tr>
                        <tr className="bg-emerald-950/20 text-emerald-400 font-bold text-sm">
                          <td className="py-3 px-3">Total Monthly Billed Demand</td>
                          <td className="py-3 px-3">{workflowResult.forecast.bill_breakdown.total_kwh} kWh</td>
                          <td className="py-3 px-3">Avg: ₹{workflowResult.forecast.bill_breakdown.effective_rate_per_kwh}/u</td>
                          <td className="py-3 px-3 text-right font-mono text-base">₹{workflowResult.forecast.bill_breakdown.gross_monthly_bill_inr.toLocaleString()}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* TAB 3: ANOMALY RADAR */}
            {activeTab === "anomalies" && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-white">
                    Diagnosed Operational Anomalies ({workflowResult.forecast.anomaly_report.total_anomalies_detected})
                  </h3>
                  <span className="text-xs text-rose-400 font-medium">
                    Financial Leak: ₹{workflowResult.forecast.anomaly_report.total_monthly_financial_loss_inr.toLocaleString()}/mo
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {workflowResult.forecast.anomaly_report.anomalies.map((anom) => (
                    <div
                      key={anom.id}
                      className={`glass-panel rounded-2xl p-5 border ${
                        anom.severity === "HIGH"
                          ? "border-rose-500/40 bg-rose-950/10"
                          : anom.severity === "MEDIUM"
                          ? "border-amber-500/40 bg-amber-950/10"
                          : "border-slate-700 bg-slate-900/50"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2 mb-2">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                          anom.severity === "HIGH" ? "bg-rose-500 text-white" : "bg-amber-500 text-slate-950"
                        }`}>
                          {anom.severity} Severity
                        </span>
                        <span className="text-xs font-mono font-bold text-rose-400">
                          -₹{anom.monthly_financial_loss_inr.toLocaleString()}/mo
                        </span>
                      </div>

                      <h4 className="font-bold text-sm text-gray-100 mb-1">{anom.title}</h4>
                      <p className="text-xs text-gray-400 mb-3">{anom.description}</p>

                      <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800 text-[11px] space-y-1">
                        <span className="text-gray-500 block font-semibold">Root Cause:</span>
                        <p className="text-gray-300">{anom.root_cause}</p>
                      </div>

                      <div className="mt-3 flex items-center justify-between text-[11px] text-gray-400 pt-2 border-t border-slate-800">
                        <span>Wasted: <strong className="text-white">{anom.excess_wasted_kwh_month} kWh/mo</strong></span>
                        <span className="text-teal-400 font-medium">👉 {anom.urgency_recommendation}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 4: DELIBERATION & CRITIC AUDIT */}
            {activeTab === "deliberation" && (
              <div className="space-y-6">
                <div className="glass-panel rounded-2xl p-5">
                  <div className="mb-4">
                    <h3 className="text-base font-bold text-white flex items-center gap-2">
                      <span>🔄 Multi-Agent Deliberation & Constraint Reflection Loop</span>
                    </h3>
                    <p className="text-xs text-gray-400">
                      Shows how the Strategy Agent formulated recommendations and how the Critic Agent audited them
                      against user constraints (Budget cap, Tenancy, Lifestyle), forcing refinement before final approval.
                    </p>
                  </div>

                  <div className="space-y-6">
                    {deliberationHistory.map((round) => (
                      <div key={round.round_number} className="border border-slate-800 rounded-xl p-4 bg-slate-950/60 space-y-4">
                        <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-800 text-teal-400 font-bold">
                              ROUND {round.round_number}
                            </span>
                            <span className="font-bold text-sm text-white">
                              {round.round_number === 1 ? "Initial Proposal & Constraint Audit" : "Critique-Driven Plan Refinement"}
                            </span>
                          </div>
                          <span className={`px-2.5 py-0.5 rounded text-xs font-bold ${
                            round.critic_verdict === "APPROVED"
                              ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                              : "bg-rose-500/20 text-rose-400 border border-rose-500/30"
                          }`}>
                            Verdict: {round.critic_verdict} ({round.critic_score}/100)
                          </span>
                        </div>

                        {/* Strategy Agent Proposal */}
                        <div className="flex items-start gap-3 text-xs">
                          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-400 flex items-center justify-center font-bold shrink-0">
                            SA
                          </div>
                          <div className="flex-1">
                            <span className="font-bold text-emerald-400 block mb-0.5">Strategy & Optimization Agent</span>
                            <p className="text-gray-300">{round.strategy_summary}</p>
                          </div>
                        </div>

                        {/* Critic Agent Feedback */}
                        <div className="flex items-start gap-3 text-xs">
                          <div className="w-8 h-8 rounded-lg bg-rose-500/10 text-rose-400 flex items-center justify-center font-bold shrink-0">
                            CA
                          </div>
                          <div className="flex-1">
                            <span className="font-bold text-rose-400 block mb-0.5">User Simulation & Verification Critic</span>
                            <div className="space-y-2 mt-1">
                              {round.critique_feedback.critique_comments.map((c, i) => (
                                <div key={i} className="p-2 rounded bg-rose-950/20 border border-rose-500/20 text-gray-300">
                                  {c}
                                </div>
                              ))}
                              {round.critique_feedback.critique_comments.length === 0 && (
                                <div className="p-2 rounded bg-emerald-950/20 border border-emerald-500/20 text-emerald-300">
                                  ✓ All user constraints verified: Budget envelope respected, tenant property protections enforced, and comfort limits upheld.
                                </div>
                              )}
                            </div>
                          </div>
                        </div>

                        {round.strategy_response && (
                          <div className="bg-slate-900 p-2.5 rounded-lg text-xs text-teal-300 border border-teal-500/20 flex items-center gap-2">
                            <span>✅</span>
                            <span>{round.strategy_response}</span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 5: INTERACTIVE ROADMAP & SAVINGS SIMULATOR */}
            {activeTab === "roadmap" && (
              <div className="space-y-6">
                {/* Live Interactive Simulator Bar */}
                <div className="glass-panel rounded-2xl p-5 border border-emerald-500/30 bg-gradient-to-r from-emerald-950/20 via-slate-900 to-teal-950/20 sticky top-20 z-30">
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    <div>
                      <span className="text-xs uppercase font-mono font-semibold text-emerald-400 block mb-1">
                        Interactive Action Simulator
                      </span>
                      <h3 className="font-bold text-white text-base">
                        Select interventions to simulate your adjusted utility bill
                      </h3>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                      <div className="bg-slate-950/80 p-2.5 rounded-xl border border-slate-800">
                        <span className="text-gray-400 block">Actions Active</span>
                        <span className="text-base font-bold text-white font-mono">{appliedActionIds.size} / {workflowResult.final_action_plan.length}</span>
                      </div>
                      <div className="bg-slate-950/80 p-2.5 rounded-xl border border-slate-800">
                        <span className="text-gray-400 block">Simulated Bill</span>
                        <span className="text-base font-bold text-emerald-400 font-mono">₹{simulated.newBill.toLocaleString()}</span>
                      </div>
                      <div className="bg-slate-950/80 p-2.5 rounded-xl border border-slate-800">
                        <span className="text-gray-400 block">Annual Savings</span>
                        <span className="text-base font-bold text-teal-300 font-mono">₹{(simulated.inrSaved * 12).toLocaleString()}</span>
                      </div>
                      <div className="bg-slate-950/80 p-2.5 rounded-xl border border-slate-800">
                        <span className="text-gray-400 block">CapEx Needed</span>
                        <span className="text-base font-bold text-gray-200 font-mono">₹{simulated.capex.toLocaleString()}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Prioritized Recommendation Cards */}
                <div className="space-y-4">
                  {workflowResult.final_action_plan.map((act) => {
                    const isApplied = appliedActionIds.has(act.id);
                    return (
                      <div
                        key={act.id}
                        className={`glass-panel rounded-2xl p-5 border transition-all ${
                          isApplied ? "border-emerald-500/50 bg-slate-900/90" : "border-slate-800 bg-slate-950/40 opacity-70"
                        }`}
                      >
                        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-3">
                          <div className="flex items-start gap-3">
                            <input
                              type="checkbox"
                              checked={isApplied}
                              onChange={() => toggleActionApplied(act.id)}
                              className="mt-1 w-5 h-5 rounded border-slate-700 text-emerald-500 focus:ring-emerald-500 bg-slate-800 cursor-pointer"
                            />
                            <div>
                              <div className="flex flex-wrap items-center gap-2 mb-1">
                                <span className="font-bold text-base text-white">{act.title}</span>
                                <span className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase ${
                                  act.tier.includes("Tier 1") ? "bg-teal-500/20 text-teal-300" :
                                  act.tier.includes("Tier 2") ? "bg-indigo-500/20 text-indigo-300" :
                                  "bg-purple-500/20 text-purple-300"
                                }`}>
                                  {act.tier}
                                </span>
                                <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-gray-400">
                                  {act.difficulty} Difficulty
                                </span>
                              </div>
                              <p className="text-xs text-gray-400">{act.description}</p>
                            </div>
                          </div>

                          <div className="flex sm:flex-col items-end gap-1 text-right shrink-0">
                            <span className="text-sm font-black text-emerald-400 font-mono">
                              +₹{act.monthly_inr_saved.toLocaleString()}/mo
                            </span>
                            <span className="text-xs text-gray-500">
                              {act.monthly_kwh_saved} kWh saved
                            </span>
                          </div>
                        </div>

                        {/* Implementation Steps */}
                        <div className="bg-slate-950/60 p-3 rounded-xl border border-slate-800 text-xs mt-3">
                          <span className="text-gray-400 font-semibold block mb-1.5">Actionable Implementation Steps:</span>
                          <ul className="space-y-1 list-disc list-inside text-gray-300 text-[11px]">
                            {act.action_steps.map((st, i) => (
                              <li key={i}>{st}</li>
                            ))}
                          </ul>
                        </div>

                        <div className="mt-3 flex flex-wrap items-center justify-between text-xs text-gray-400 pt-2 border-t border-slate-800/80">
                          <div>
                            Upfront CapEx: <strong className="text-white">₹{act.upfront_cost_inr.toLocaleString()}</strong>
                            {act.payback_period_months > 0 && (
                              <span className="ml-2 text-teal-400">
                                (Payback: {act.payback_period_months} mo)
                              </span>
                            )}
                          </div>
                          <div className="text-gray-400">
                            Carbon Offset: <strong className="text-emerald-400">{act.co2_saved_kg_month} kg CO2/mo</strong>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
