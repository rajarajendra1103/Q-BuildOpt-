# 🏛️ QuantumPlan / Q-BuildOpt: Automated Architectural Layout & Building Design Optimizer

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![D-Wave Ocean SDK](https://img.shields.io/badge/D--Wave-Ocean%20SDK-purple.svg)](https://ocean.dwavesys.com/)
[![Optimization](https://img.shields.io/badge/Model-QUBO%20%2F%20BQM-emerald.svg)](https://dimod.readthedocs.io/)
[![Dataset](https://img.shields.io/badge/Datasets-Structured3D%20%7C%20CubiCasa5K-orange.svg)](https://github.com/hnzhang-ai/Structured3D)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**QuantumPlan / Q-BuildOpt** is a state-of-the-art framework for automated 2D floorplan optimization, 3D architectural reconstruction, and empirical spatial rule learning. By formulating building layout requirements into **Binary Quadratic Models (BQM)** and **Quantum-Unconstrained Binary Optimization (QUBO)** problems, Q-BuildOpt finds optimal, non-overlapping spatial layouts satisfying hard physical constraints and architectural design preferences.

---

## 📌 Key Highlights

- **🧮 QUBO & BQM Spatial Optimization**: Formulates room placement, floor levels, site boundaries, and adjacency preferences into quadratic binary models.
- **⚡ Dual Solver Backends**:
  - **Local D-Wave Ocean SDK Solver**: Runs locally using `dwave.samplers.TabuSampler` (no cloud token or API key required).
  - **Classical Simulated Annealing**: Local stochastic sampler using `dwave.samplers.SimulatedAnnealingSampler` / `neal`.
- **📊 Empirical Data Calibration**: Learns default room dimensions and min-area rules directly from raw **Structured3D** 3D house annotations.
- **🖼️ Vision & Raster-to-Vector Parsing**: Integrated support for the **CubiCasa5K** floorplan dataset and multi-task neural networks.
- **🏠 Multi-Format 3D Exporters**: Reconstructs 3D building geometry and exports complete designs into 3D JSON, 2D CSV floorplans, and Wavefront 3D OBJ models.

---

## 📊 Datasets & Preprocessing

The system integrates real-world architectural datasets and extracts structured relational schemas for rule calibration and layout optimization.

### 1. **Structured3D Dataset (`S3D_dataset`)**
A large-scale synthetic dataset of 3D house designs containing annotated room boundaries, wall planes, line segments, junctions, doors, and windows.
* **Extraction Script**: [`extract_structured3d.py`](QuantumPlan/extract_structured3d.py) parses raw `annotation3d.json` files and extracts tabular CSV files:
  * `buildings.csv`, `floors.csv`, `components.csv`, `walls.csv`, `openings.csv`, `polygons.csv`, `site.csv`, and `design_quality.csv`.
* **Empirical Calibration**: [`train_or_calibrate.py`](QuantumPlan/Q-BuildOpt/train_or_calibrate.py) extracts empirical room statistics (mean width, mean length, min area) from `components.csv` to dynamically update [`config/building_rules.yaml`](QuantumPlan/Q-BuildOpt/config/building_rules.yaml).

### 2. **CubiCasa5K Dataset**
Located under `dataset/CubiCasa5k/`, this dataset includes 5,000 vector/raster floorplans annotated into 80+ floorplan categories.
* Features a deep **Multi-Task Floorplan Transformer** model using multi-task uncertainty loss for room segmentation and architectural keypoint extraction.

### 3. **Q-BuildOpt Tabular Relational Dataset (`Q-BuildOpt/final_dataset`)**
Loaded via [`DatasetLoader`](QuantumPlan/Q-BuildOpt/model/data_loader.py), providing empirical architectural distributions for the optimization engine.

---

## 🧠 Models & Optimization Formulation

```mermaid
flowchart TD
    subgraph Data_Pipeline ["1. Data Ingestion & Empirical Calibration"]
        S3D["Structured3D Dataset (3D House Annotations)"] -->|extract_structured3d.py| RelCSV["Relational CSVs (Components, Walls, Openings)"]
        RelCSV -->|train_or_calibrate.py| RulesConfig["building_rules.yaml (Calibrated Room Dimensions)"]
    end

    subgraph Optimization_Prep ["2. Variable & Model Formulation"]
        UserReq["User Building Requirements (Site, Rooms, Floors)"] --> ReqObj["BuildingRequirements Engine"]
        RulesConfig --> QUBOBuild["QUBO / BQM Builder"]
        ReqObj --> CandGen["Candidate Generator"]
        CandGen -->|Grid Discretization| VarSpace["Binary Decision Variables x(r,f,i,j,rot)"]
        VarSpace --> QUBOBuild
    end

    subgraph QUBO_Engines ["3. Constraints & Objectives"]
        QUBOBuild -->|"Hard Penalty (Weight = 10000)"| HardEngine["Constraint Engine (Single Placement, Non-Overlap, Ground Floor)"]
        QUBOBuild -->|"Soft Weights"| SoftEngine["Objective Engine (Adjacency Reward, Centralization, Aspect Ratio)"]
        HardEngine --> BQM["Binary Quadratic Model (dimod.BQM)"]
        SoftEngine --> BQM
    end

    subgraph Solvers ["4. Local Solvers Execution"]
        BQM --> SolverChoice{"Select Solver Backend"}
        SolverChoice -->|"--solver dwave"| DWaveLocal["D-Wave Ocean SDK (TabuSampler)"]
        SolverChoice -->|"--solver classical"| ClassicalSA["Simulated Annealing (SimulatedAnnealingSampler)"]
    end

    subgraph Evaluation_Export ["5. Validation & 3D Generation"]
        DWaveLocal --> RawSamples["Raw Optimization Sampleset"]
        ClassicalSA --> RawSamples
        RawSamples --> ValEngine["Solution Validator (Hard Feasibility Filter)"]
        ValEngine -->|"Feasible Optimal Layout"| Decoder["Solution Decoder"]
        Decoder --> Exporter["3D & 2D Exporters"]
        Exporter --> JSONOut["final_design.json (3D Layout)"]
        Exporter --> CSVOut["final_design.csv (2D Layout)"]
        Exporter --> OBJOut["final_design.obj (3D Mesh)"]
        Exporter --> RepOut["validation_report.json (Metrics & Score)"]
    end
```

### 1. **QUBO / BQM Formulation**
Layout candidate placement is defined on a discrete 2D spatial grid $(i, j)$ across floors $f$ for room requirements $r$:
$$x_{r, f, i, j, \text{rot}} \in \{0, 1\}$$

#### **Hard Constraints (`ConstraintEngine`)**
Enforced via penalty terms $\lambda_{\text{hard}} = 10,000$:
* **Single Placement**: Each requested room $r$ must be placed exactly once:
  $$\sum_{v \in \text{candidates}(r)} x_v = 1$$
* **Non-Overlapping Grid Cells**: No two active rooms $r_1 \neq r_2$ can occupy the same spatial grid cell $(i, j, f)$.
* **Level Constraints**: Outdoor elements (gardens, pools, parking spaces) are restricted to ground level ($f = 0$).

#### **Soft Objectives (`ObjectiveEngine`)**
Ranks layout candidates according to design score:
* **Adjacency Reward**: Boosts configurations placing complementary rooms near each other (e.g., Kitchen adjacent to Living Room).
* **Centralization & Compactness**: Rewards central placements for primary living areas.
* **Circulation & Aspect Ratio Penalties**: Penalizes elongated or narrow room shapes.

### 2. **Solvers**
* **D-Wave Ocean SDK Local Solver**: Implemented in [`dwave_solver.py`](QuantumPlan/Q-BuildOpt/model/dwave_solver.py) using `dwave.samplers.TabuSampler`.
* **Simulated Annealing Solver**: Implemented in [`simulated_annealing.py`](QuantumPlan/Q-BuildOpt/model/simulated_annealing.py).

---

## 📁 Repository Directory Structure

```gfm
QuantumPlan/
├── dataset/                        # Raw & benchmark floorplan datasets
│   ├── CubiCasa5k/                 # CubiCasa5K floorplan dataset & neural network code
│   └── S3D_dataset/                # Raw Structured3D scene annotations
├── output/                         # Processed Structured3D tabular CSVs
│   └── structured3d/
├── extract_structured3d.py         # Parses Structured3D JSON to relational CSVs
└── Q-BuildOpt/                     # Core Optimization Engine
    ├── config/
    │   └── building_rules.yaml     # Calibrated room rules & QUBO weights
    ├── evaluation/
    │   ├── benchmark.py            # Evaluation & benchmark suite
    │   └── metrics.py              # Space utilization & design metrics
    ├── final_dataset/              # Relational CSV dataset used for optimization
    ├── geometry/
    │   ├── building_3d.py          # 3D JSON & Wavefront OBJ exporters
    │   ├── doors.py                # Door geometric placement
    │   ├── floor_plan.py           # 2D CSV floorplan exporter
    │   ├── stairs.py               # Staircase geometry reconstruction
    │   └── walls.py                # Wall segment generation
    ├── model/
    │   ├── building_representation.py # Encapsulates user requirements
    │   ├── candidate_generator.py     # Discretizes spatial grid variables
    │   ├── constraints.py             # Enforces hard QUBO penalties
    │   ├── data_loader.py             # CSV dataset loader & inspector
    │   ├── dwave_solver.py            # D-Wave Ocean SDK local TabuSampler
    │   ├── feature_builder.py         # Extracts empirical room statistics
    │   ├── objective.py               # Soft design score objective terms
    │   ├── qubo_builder.py            # Assembles BQM model
    │   ├── simulated_annealing.py     # Simulated Annealing local solver
    │   ├── solution_decoder.py        # Maps binary vectors to 3D geometry
    │   └── validator.py               # Hard constraint feasibility validator
    ├── output/                        # Final exported design artifacts
    │   ├── final_design.csv
    │   ├── final_design.json
    │   ├── final_design.obj
    │   └── validation_report.json
    ├── api.py                         # REST API server endpoint (FastAPI / Uvicorn)
    ├── optimize.py                    # Main optimization entry point
    ├── requirements.txt               # Dependencies
    └── train_or_calibrate.py          # Empirical room calibration script
```

---

## ⚙️ Installation & Setup

1. **Clone & Navigate**:
   ```bash
   cd "QuantumPlan"
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r Q-BuildOpt/requirements.txt
   ```
   *Required packages include: `dimod`, `dwave-samplers`, `numpy`, `pandas`, `pyyaml`, `scipy`.*

---

## 🚀 Quickstart & Usage

### 1. **Run Empirical Rule Calibration**
Calibrate default room dimensions using statistical metrics extracted from the dataset:
```bash
python Q-BuildOpt/train_or_calibrate.py
```

### 2. **Execute Building Optimization (`optimize.py`)**

Run layout optimization using **Classical Simulated Annealing**:
```bash
python Q-BuildOpt/optimize.py --solver classical --site_width 20.0 --site_length 20.0 --floors 1 --bedrooms 2 --kitchens 1 --bathrooms 1 --living_rooms 1 --parking_spaces 1 --garden
```

Run layout optimization using **D-Wave Ocean SDK Local TabuSampler**:
```bash
python Q-BuildOpt/optimize.py --solver dwave --site_width 25.0 --site_length 20.0 --floors 2 --bedrooms 3 --master_bedrooms 1 --kitchens 1 --bathrooms 2 --staircase_required
```

#### Available Command Line Arguments:
| Argument | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `--solver` | `str` | `classical` | Solver backend (`classical` or `dwave`) |
| `--site_width` | `float` | `20.0` | Plot site width in meters |
| `--site_length` | `float` | `20.0` | Plot site length in meters |
| `--floors` | `int` | `1` | Number of floor levels |
| `--bedrooms` | `int` | `2` | Number of standard bedrooms |
| `--master_bedrooms`| `int` | `0` | Number of master bedrooms |
| `--kitchens` | `int` | `1` | Number of kitchens |
| `--bathrooms` | `int` | `1` | Number of bathrooms |
| `--living_rooms` | `int` | `1` | Number of living rooms |
| `--parking_spaces` | `int` | `1` | Number of parking spots |
| `--garden` | `flag` | `True` | Include outdoor garden space |
| `--pool` | `flag` | `False` | Include swimming pool |

---

## 📄 Output Artifacts

Upon running `optimize.py`, generated files are written to `Q-BuildOpt/output/`:

* **`final_design.json`**: Complete 3D geometric layout definition containing room vertices, floor levels, wall boundaries, and openings.
* **`final_design.csv`**: Tabular 2D layout specifying coordinates $(x, y, w, l)$ per room component.
* **`final_design.obj`**: 3D Wavefront OBJ mesh file ready for rendering in Blender, CAD tools, or WebGL viewers.
* **`validation_report.json`**: Feasibility summary listing constraint checks, space utilization, and design score:

```json
{
    "valid": true,
    "missing_rooms": 0,
    "duplicate_rooms": 0,
    "room_overlap": 0,
    "boundary_violation": 0,
    "staircase_violation": 0,
    "parking_violation": 0,
    "total_active_rooms": 7,
    "hard_constraint_pass": true,
    "space_utilization": 0.3613,
    "design_score": 1.3,
    "solver_label": "Simulated Annealing",
    "quantum_execution": false
}
```

---

## 📝 License

This project is open-source and available under the **MIT License**.
