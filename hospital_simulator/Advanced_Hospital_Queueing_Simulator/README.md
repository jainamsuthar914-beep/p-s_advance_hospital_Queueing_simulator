# Advanced Hospital Queueing Simulator

A complete Python desktop application for simulating, analyzing, and visualizing multi-department hospital patient flow using **Discrete-Event Simulation (DES)**, priority-based clinical triage scheduling, and an interactive healthcare analytics GUI built with **Tkinter**, **NumPy**, **Pandas**, and **Matplotlib**.

---

## Project Overview

Hospitals manage unpredictable patient arrivals across multiple specialized departments with limited doctors, nurses, and diagnostic equipment. **Advanced Hospital Queueing Simulator** models this operational flow in Python so students, healthcare analysts, and administrators can study how arrival rates, treatment durations, patient patience, and staffing levels affect waiting times, queue congestion, resource utilization, and patient abandonment.

---

## Features

- **Discrete-Event Simulation (DES) Engine (`heapq`)**:
  - Models **Emergency Department**, **Outpatient Department (OPD)**, and **Diagnostic Department**.
  - Exponential interarrival times (Poisson arrival process), exponential service times, and exponential patient patience times.
  - Non-blocking execution driven safely via Tkinter's `after()` scheduler (zero `time.sleep()` calls, zero thread-UI conflicts).
  - Supports **Start**, **Pause**, **Resume**, **Reset**, **Run Instant**, and configurable **Simulation Speed** (`1x`–`120x`).
- **4-Level Priority Triage + FIFO**:
  - Prioritizes patients in strict clinical order: **Critical > High > Medium > Low**.
  - Enforces **First-In, First-Out (FIFO)** fairness within the same priority level.
- **Abandonment & Edge-Case Handling**:
  - Tracks patients who leave without treatment when patience expires before service begins.
  - Distinguishes between **Treated**, **Abandoned**, **In Treatment**, and **Still Waiting** patients without division-by-zero errors across zero-patient, zero-resource, and high-surge stress tests.
- **Modern Healthcare Desktop Dashboard**:
  - 6 KPI cards (`Total Patients`, `Patients Treated`, `Patients Waiting`, `Left Without Treatment`, `Average Waiting Time`, `Doctor Utilization`), live queue preview, Canvas patient-flow diagram, department meters, and embedded live charts.
  - Dedicated pages for **Patient Queue**, **Departments**, **Simulation Settings**, **Analytics (6 Matplotlib charts)**, **Patient Records (Pandas + CSV export)**, and **About Project**.
- **Persistence & Reporting**:
  - Save and load simulation profiles via **JSON**.
  - Export full or filtered patient records to **CSV** using a file-save dialog.

---

## Technologies Used

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| Language | Python 3 | Core application and discrete-event logic |
| Desktop GUI | Tkinter + `ttk` | Modern multi-page healthcare dashboard |
| Numerical Computing | NumPy | Exponential random variates & percentiles |
| Data Analysis | Pandas | Tabular patient records & CSV generation |
| Charts & Graphs | Matplotlib | 6 embedded analytical charts |
| Imaging | Pillow (PIL) | Local medical icon assets |
| Documentation | `python-docx` | Academic BTech IT project report |

---

## Installation Steps (Windows)

No virtual environment is required.

1. Ensure Python 3.10+ is installed (`python --version`).
2. Open Command Prompt or PowerShell inside `Advanced_Hospital_Queueing_Simulator`.
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## How to Run the Application

```powershell
python main.py
```

To run the automated unit and GUI test suite:

```powershell
python -m unittest discover -s tests -v
```

---

## How to Use the Simulator

1. **Configure Parameters (Optional)**: Go to **Simulation Settings** to adjust duration, arrival rate (patients/hour), mean service time, patience time, department staff counts, service-level target, or load a preset/JSON profile. Click **Apply Settings & Reset Simulation**.
2. **Run Simulation**: Use **Start Simulation**, **Pause Simulation**, **Resume Simulation**, **Run Instant**, or **Reset Simulation** in the top navigation bar.
3. **Monitor Queues & Departments**: Check **Patient Queue** to filter patients by department/status and **Departments** to view per-resource utilization and live roster status.
4. **Analyze Results**: Open **Analytics** to inspect full waiting-time, service-time, queue, and resource statistics along with 6 synchronized graphs.

---

## How to Export Patient Records

1. Navigate to **Patient Records** from the left sidebar.
2. Optionally search by Patient ID or filter by Department, Triage Level, or Patient Outcome.
3. Click **Export All Records (CSV)...** or **Export Filtered (CSV)...** and choose the destination file path.
4. The exported CSV includes:
   `Patient ID`, `Department`, `Triage Level`, `Arrival Time`, `Service Start Time`, `Service End Time`, `Waiting Time`, `Service Time`, `Time in Hospital`, `Patient Outcome`.

---

## Project Structure

```text
Advanced_Hospital_Queueing_Simulator/
├── main.py
├── requirements.txt
├── README.md
├── RUN_ME_FIRST.txt
├── simulation/
│   ├── __init__.py
│   ├── engine.py
│   ├── patient.py
│   ├── department.py
│   └── statistics.py
├── gui/
│   ├── __init__.py
│   ├── app.py
│   ├── dashboard.py
│   ├── queue_page.py
│   ├── department_page.py
│   ├── analytics_page.py
│   ├── settings_page.py
│   ├── records_page.py
│   ├── about_page.py
│   └── theme.py
├── utils/
│   ├── __init__.py
│   ├── csv_export.py
│   └── settings_manager.py
├── assets/
│   └── icons/
├── documentation/
│   └── Hospital_Queueing_Simulator_Project_Report.docx
├── screenshots/
│   └── screenshot_placeholders.txt
└── tests/
    ├── test_simulation.py
    └── test_gui.py
```

---

## Statistical Formulas

- **Mean Interarrival Time**: $E[A] = \frac{60}{\lambda}$ minutes (where $\lambda$ is arrival rate in patients/hour)
- **Waiting Time**:
  - Treated / In-Treatment patient: $W_i = t_{\text{start}, i} - t_{\text{arr}, i}$
  - Abandoned patient: $W_i = t_{\text{abandon}, i} - t_{\text{arr}, i}$
  - Still Waiting at clock $T$: $W_i = T - t_{\text{arr}, i}$
- **Service Time** (Completed): $S_i = t_{\text{end}, i} - t_{\text{start}, i}$
- **Total Time in Hospital**: $T_{\text{sys}, i} = t_{\text{end}, i} - t_{\text{arr}, i} = W_i + S_i$
- **Time-Average Queue Length**: $L_q = \frac{1}{T} \int_0^T Q(t)\,dt$
- **Resource Utilization (%)**: $U = \frac{\text{Total Busy Time}}{C \times T} \times 100$ (where $C$ is resource count and $T$ is elapsed time)
- **Service Level (%)**: $SL = \frac{\text{Patients starting service with } W_i \le W_{\text{target}}}{\text{Total Arrived Patients}} \times 100$
- **Completion Rate (%)**: $\frac{N_{\text{treated}}}{N_{\text{arrived}}} \times 100$, **Abandonment Rate (%)**: $\frac{N_{\text{abandoned}}}{N_{\text{arrived}}} \times 100$
