# Topic 20: Household Energy Consumption Predictor and Energy-Saving Action Recommender (Agentic AI PBL)

> **Academic Context:** Bharati Vidyapeeth (Deemed to be University) College of Engineering, Pune  
> **Department:** Department of Computer Science & Business Systems (CSBS)  
> **Practical Curriculum:** B.Tech (CSBS) Practical List (Academic Year 2026-27)  
> **Topic:** Topic 20 - Agentic AI-Powered Household Energy Management  

---

## 🌟 Executive Summary

Unlike standard static energy calculators that rely on rudimentary fixed arithmetic formulas, this project implements an autonomous, collaborative **Multi-Agent System (MAS)** for residential energy management. Built specifically for urban household settings in Maharashtra (Pune Circle), the framework models dynamic seasonal weather factors, appliance degradation curves, Bureau of Energy Efficiency (BEE) standards, and **MSEDCL LT-I Domestic telescopic slab electricity tariffs**.

The core architecture introduces an **iterative reflection & critique loop** between four specialized agents: an Energy Consultant Agent iteratively formulates multi-tiered interventions, while a User Simulation Critic Agent audits proposals against budget caps, tenancy rights, and comfort guardrails, forcing automated revisions before issuing a formal **Verification Certificate**.

---

## 🤖 Multi-Agent Architecture

```
                    ┌───────────────────────────────────────────────┐
                    │            Household Input Manifest           │
                    │   (Appliances, Tariffs, Occupants, Budget)    │
                    └───────────────────────┬───────────────────────┘
                                            │
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │      Agent 1: Data Intake & Profiling         │
                    │  • Normalizes rated watts & BEE duty cycles   │
                    │  • Computes baseline vampire/phantom loads    │
                    └───────────────────────┬───────────────────────┘
                                            │ Standardized Profile
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │    Agent 2: Forecasting & Anomaly Detection   │
                    │  • MSEDCL LT-I domestic slab tariff engine    │
                    │  • 24-Hour hourly load curve simulation       │
                    │  • 5 Algorithmic energy leak anomaly detectors│
                    └───────────────────────┬───────────────────────┘
                                            │ Anomaly Report & Forecast
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │    Agent 3: Strategy & Optimization Agent     │◄──────────────┐
                    │  • Tier 1: Zero-cost behavioral shifting      │               │
                    │  • Tier 2: Low-cost operational retrofits     │               │ (Reflection Loop)
                    │  • Tier 3: Capital upgrades & Rooftop Solar   │               │ Re-allocation
                    └───────────────────────┬───────────────────────┘               │ & CapEx trim
                                            │ Action Plan Proposal                  │
                                            ▼                                       │
                    ┌───────────────────────────────────────────────┐               │
                    │  Agent 4: User Simulation & Critic Agent      │               │
                    │  • Audits CapEx against user budget cap       │               │
                    │  • Enforces tenancy property protection rules │───────────────┘
                    │  • Validates thermal comfort limits (e.g. 24°C)│  REVISE_REQUIRED
                    └───────────────────────┬───────────────────────┘
                                            │ APPROVED (Fidelity Score 100/100)
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │      Final Verified Optimization Plan         │
                    │  & MSEDCL Marginal Savings Certificate (PBL)  │
                    └───────────────────────────────────────────────┘
```

### The 4 Specialized Agents:

1. **Data Intake & Profiling Agent (`profiling_agent.py`)**:
   - Ingests appliance manifests, rated power (Watts), operational hours, standby durations, BEE star ratings, inverter motor presence, and maintenance status.
   - Computes appliance active load, standby vampire load, category distributions (HVAC, Water Heating, Refrigeration, Heavy Motors, Lighting, IT/Office), and total connected load in kW.

2. **Forecasting & Anomaly Detection Agent (`forecasting_agent.py`)**:
   - Evaluates monthly kWh demand against MSEDCL LT-I telescopic slabs (0-100, 101-300, 301-500, >500 units), fixed charges, Fuel Adjustment Charges (FAC @ ₹0.35/u), and 16% Electricity Duty.
   - Simulates a 24-hour hourly load profile curve (00:00 to 23:00) with peak grid windows (18:00 - 22:00) highlighted.
   - Runs 5 algorithmic anomaly detectors:
     - *AC Thermal Degradation & Gas Leakage*: flags fouled condenser coils / obsolete compressors.
     - *Water Heater Overrun*: flags continuous standby cycling without timer.
     - *Peak-Hour Coincidence*: flags high-power draws (EV chargers, water booster pumps) operating in expensive 18:00 - 22:00 windows.
     - *Vampire / Phantom Load Bleed*: flags excessive standby power (>10% of total consumption).
     - *Induction Fan Motor Inefficiency*: flags legacy 75W fans vs 28W BLDC benchmarks.

3. **Strategy & Optimization Agent (`strategy_agent.py`)**:
   - Acts as an expert energy consultant / BEE energy auditor.
   - Formulates a 3-tiered action roadmap:
     - **Tier 1 (Zero-Cost, ₹0 CapEx)**: Thermostat calibration (24°C default saves ~6%/°C), off-peak EV load shifting, phantom socket cutoff.
     - **Tier 2 (Low-Cost, <₹5,000 CapEx)**: AC deep chemical jet clean, 16A smart countdown timer for geysers, LED bulb retrofits.
     - **Tier 3 (Strategic Capital & Solar)**: 28W BLDC fan retrofit, 5-star Inverter AC upgrade, and **PM Surya Ghar Rooftop Solar PV sizing** (kWp capacity, panel area, gross cost, national subsidy, net CapEx, simple payback in ~2.8 years).
   - Computes *marginal tariff savings* using highest telescopic slab rates.

4. **User Simulation & Verification Agent (Critic Loop) (`critic_agent.py`)**:
   - Audits recommendations against real-world user constraints:
     - *Budget Limit Compliance*: Checks cumulative CapEx against user budget limit; rejects expensive items if budget is exceeded.
     - *Tenancy Rights Protection*: If user is a tenant, flags structural modifications (e.g. rooftop solar or AC unit changes) and converts them to tenant-safe portable actions.
     - *Thermal Comfort Guardrails*: Ensures AC setpoint does not violate medical/comfort tolerance.
   - Triggers the automated reflection loop (`REVISE_REQUIRED`), forcing the Strategy Agent to refine the plan before issuing the final **Verification Certificate**.

---

## 💻 Tech Stack

- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2, Starlette (Server-Sent Events / SSE streaming), NumPy.
- **Agentic Engine**: Modular multi-agent state graph with hybrid reasoning (Google Gemini 2.5 Flash via `google-genai` + high-precision deterministic algorithmic energy expert fallback).
- **Frontend Dashboard**: React 18, Tailwind CSS, Chart.js, JetBrains Mono & Plus Jakarta Sans typography.
- **Testing**: Pytest automated test suite (11 test suites covering all agents, tariffs, and endpoints).

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.12)
- Web browser (Chrome, Edge, Firefox, Brave)

### 2. Installation
Open a terminal in this project directory:
```bash
# Install required dependencies
pip install -r requirements.txt
```

### 3. Running the System
Run the unified launcher script:
```bash
python run.py
```
*(On Windows, you can also simply double-click `run.bat`)*

The system will start the FastAPI backend on `http://localhost:8000` and automatically open your default web browser to the interactive React dashboard!

### 4. Optional: Enabling Google Gemini API
To run the agents with generative reasoning using Google Gemini:
1. Create a `.env` file from `.env.example`:
   ```bash
   cp .env.example .env
   ```
2. Set your Google Gemini API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
*(Note: If no API key is provided, the system seamlessly runs in Algorithmic Energy Expert mode with zero degradation in analytical accuracy or speed!)*

---

## 🧪 Running Automated Tests

Run the comprehensive Pytest test suite:
```bash
pytest tests/ -v
```

All 11 tests will execute and validate:
- ✅ Appliance normalization and star-rating degradation factors
- ✅ MSEDCL LT-I telescopic slab tariff math & fixed charge tiers
- ✅ 24-hour load curve modeling and anomaly detection algorithms
- ✅ 3-tier action formulation & PM Surya Ghar solar PV calculations
- ✅ Critic budget cap enforcement, tenant property rights, and reflection loops
- ✅ FastAPI REST and Server-Sent Events (SSE) streaming endpoints

---

## 📂 Project Directory Structure

```
household-energy-agentic-system/
├── README.md                      # Comprehensive project documentation
├── requirements.txt               # Python package dependencies
├── run.py                         # Single-command server & dashboard launcher
├── run.bat                        # Windows one-click startup script
├── .env.example                   # Environment configuration template
│
├── core/                          # Multi-Agent Framework Core
│   ├── __init__.py
│   ├── models.py                  # Pydantic data contracts and schemas
│   ├── orchestrator.py            # Collaborative agent coordinator & SSE state engine
│   ├── llm_engine.py              # Hybrid LLM engine (Google Gemini + Algorithmic Expert)
│   ├── tariffs.py                 # MSEDCL Pune domestic telescopic slab tariff model
│   │
│   ├── agents/                    # Specialized Agents
│   │   ├── __init__.py
│   │   ├── profiling_agent.py     # Agent 1: Data Intake & Profiling
│   │   ├── forecasting_agent.py   # Agent 2: Forecasting & Anomaly Detection
│   │   ├── strategy_agent.py      # Agent 3: Strategy & Optimization Consultant
│   │   └── critic_agent.py        # Agent 4: User Simulation & Critic Loop
│   │
│   └── data/                      # Presets & Appliance Benchmarks
│       ├── __init__.py
│       ├── appliance_catalog.py   # BEE standards, degradation & seasonal multipliers
│       └── presets.py             # Curated Pune household scenarios (3BHK, Renter, Villa)
│
├── api/                           # FastAPI Service
│   ├── __init__.py
│   ├── main.py                    # App instance, CORS, static mounting
│   └── routes.py                  # REST endpoints & SSE streaming handler
│
├── frontend/                      # Interactive React Dashboard
│   ├── index.html                 # Single Page Application HTML shell
│   ├── app.js                     # React 18 application state, SSE listener & simulator
│   ├── styles.css                 # Glassmorphism, animations, custom typography
│   └── package.json               # Modular npm package descriptor
│
└── tests/                         # Pytest Automated Test Suite
    ├── __init__.py
    ├── test_profiling_agent.py
    ├── test_forecasting_agent.py
    ├── test_strategy_agent.py
    ├── test_critic_agent.py
    └── test_api_workflow.py
```

---

## 📊 Pre-Configured Test Scenarios

The dashboard includes 3 pre-configured realistic household presets to demonstrate diverse agent behaviors:

1. **Pune 3BHK Tech Family (High Consumption & Inefficient AC)**:
   - High load (~2,156 kWh/month), unserviced 6-year-old 2-star AC, 2kW geyser running 3.5h, peak EV charging at 7 PM.
   - Demonstrates the **Critic Reflection Loop**: Initial CapEx of ₹48,000 exceeds user budget of ₹35,000. Critic triggers `REVISE_REQUIRED`, Strategy Agent recalibrates, bringing final approved CapEx within the budget envelope!
2. **2BHK Hinjewadi IT Tenants (Strict Renter Budget Limit)**:
   - Moderate consumption (~1,033 kWh/month), tenant status, strict ₹5,000 budget.
   - Demonstrates **Tenant Rights Protection**: Critic rejects rooftop solar & wall AC upgrades, recommending portable 16A smart plugs and chemical coil servicing.
3. **Kothrud 4BHK Luxury Villa (High Load & Prime Solar Candidate)**:
   - High consumption (~2,906 kWh/month), independent owner, ₹2.2 Lakh budget.
   - Sizing a **10 kWp Rooftop Solar PV system** with PM Surya Ghar subsidy (₹78,000), saving ₹27,500/month with a 2.8-year payback!

---

## 🎓 Academic PBL Evaluation Mapping

| PBL Practical Requirement | Implementation in System | Code Location |
| :--- | :--- | :--- |
| **Data Intake & Normalization** | Ingests appliance manifests, BEE ratings, weather factors, and computes phantom/vampire loads | [`core/agents/profiling_agent.py`](file:///C:/Users/ARNAV/.gemini/antigravity/scratch/household-energy-agentic-system/core/agents/profiling_agent.py) |
| **Forecasting & Anomaly Detection** | Telescopic slab bill forecasting & 5 algorithmic anomaly detectors for energy leaks | [`core/agents/forecasting_agent.py`](file:///C:/Users/ARNAV/.gemini/antigravity/scratch/household-energy-agentic-system/core/agents/forecasting_agent.py) |
| **Strategy & Optimization** | 3-tiered mitigation plan (Zero-Cost, Low-Cost, Solar Feasibility) with marginal slab savings | [`core/agents/strategy_agent.py`](file:///C:/Users/ARNAV/.gemini/antigravity/scratch/household-energy-agentic-system/core/agents/strategy_agent.py) |
| **User Simulation & Critic Loop** | Real-world persona audit (budget cap, tenancy, comfort) forcing multi-round reflection | [`core/agents/critic_agent.py`](file:///C:/Users/ARNAV/.gemini/antigravity/scratch/household-energy-agentic-system/core/agents/critic_agent.py) |
| **Streaming API & Logs** | FastAPI Server-Sent Events (SSE) streaming thought logs & state transitions | [`api/routes.py`](file:///C:/Users/ARNAV/.gemini/antigravity/scratch/household-energy-agentic-system/api/routes.py) |
| **Interactive Dashboard** | React 18 + Tailwind CSS + Chart.js dashboard with live savings simulator | [`frontend/app.js`](file:///C:/Users/ARNAV/.gemini/antigravity/scratch/household-energy-agentic-system/frontend/app.js) |

---
*Created for Bharati Vidyapeeth (Deemed to be University) College of Engineering, Pune — B.Tech (CSBS) Academic Year 2026-27.*
