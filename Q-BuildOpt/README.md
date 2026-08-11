# 🏗️ Q-BuildOpt: Automated Building Layout & Floorplan Optimizer

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![D-Wave Ocean SDK](https://img.shields.io/badge/D--Wave-Ocean%20SDK-purple.svg)](https://ocean.dwavesys.com/)
[![Optimization](https://img.shields.io/badge/Model-QUBO%20%2F%20BQM-emerald.svg)](https://dimod.readthedocs.io/)

**Q-BuildOpt** is the core optimization engine of **QuantumPlan**. It uses **Binary Quadratic Models (BQM)** and **Quantum-Unconstrained Binary Optimization (QUBO)** formulations to generate optimal 2D/3D floorplan layouts from user requirements and empirical architectural rules.

For full repository documentation, datasets, and vision pipelines, see the [Root README](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/README.md).

---

## ⚡ Quick Execution

```bash
# 1. Calibrate room dimension rules from empirical datasets
python train_or_calibrate.py

# 2. Run floorplan optimization using Simulated Annealing
python optimize.py --solver classical --site_width 20.0 --site_length 20.0 --bedrooms 2 --kitchens 1 --bathrooms 1

# 3. Run floorplan optimization using D-Wave Ocean SDK local TabuSampler
python optimize.py --solver dwave --site_width 25.0 --site_length 20.0 --floors 2 --bedrooms 3 --staircase_required

# 4. Start REST API Server (FastAPI / Uvicorn)
python api.py
```

---

## 📊 End-to-End System Flowchart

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

---

## 🧩 Module Architecture

* [`optimize.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/optimize.py): Main entry point orchestrating setup, QUBO assembly, solver execution, feasibility validation, and output generation.
* [`model/`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model):
  * [`building_representation.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/building_representation.py): User layout parameters.
  * [`candidate_generator.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/candidate_generator.py): Discretizes spatial candidate placement decision variables.
  * [`constraints.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/constraints.py): Implements hard penalty terms (non-overlap, single placement, ground floor constraints).
  * [`objective.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/objective.py): Implements soft layout scores (adjacency rewards, centralization, aspect ratio penalties).
  * [`qubo_builder.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/qubo_builder.py): Combines variables, constraints, and objectives into a `dimod.BinaryQuadraticModel`.
  * [`dwave_solver.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/dwave_solver.py): Local `TabuSampler` solver from D-Wave Ocean SDK.
  * [`simulated_annealing.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/simulated_annealing.py): Local `SimulatedAnnealingSampler`.
  * [`validator.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/validator.py): Feasibility-first candidate solution validator.
  * [`solution_decoder.py`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/model/solution_decoder.py): Decodes binary decision vector into 3D building primitives.
* [`geometry/`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/geometry): Exporters for 3D JSON, 2D CSV layouts, wall segments, door positions, staircases, and 3D Wavefront OBJ models.
* [`evaluation/`](file:///c:/Users/Thilak%20chodagiri/Desktop/QuantumPlan/Q-BuildOpt/evaluation): Benchmark framework and metrics calculation (space utilization, layout quality).
