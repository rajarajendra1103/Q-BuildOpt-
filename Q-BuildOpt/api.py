import os
import yaml
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Import core Q-BuildOpt modules without modifying any of them
from model.building_representation import BuildingRequirements
from model.qubo_builder import QUBOBuilder
from model.simulated_annealing import SimulatedAnnealingSolver
from model.dwave_solver import DWaveSolver
from model.validator import SolutionValidator
from model.solution_decoder import SolutionDecoder
from evaluation.metrics import EvaluationMetrics

app = FastAPI(
    title="Q-BuildOpt Architectural Layout Optimization API",
    description="REST API backend exposing QUBO/BQM spatial floorplan optimization engine.",
    version="1.0.0"
)

# Enable CORS middleware for web frontend interaction
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load configuration rules
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config", "building_rules.yaml")

def load_rules_config():
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"Configuration file missing: {CONFIG_PATH}")
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)

# Request Data Model
class OptimizationRequest(BaseModel):
    site_width: float = Field(20.0, gt=0, description="Site width in meters")
    site_length: float = Field(20.0, gt=0, description="Site length in meters")
    floors: int = Field(1, ge=1, le=10, description="Number of floor levels")
    bedrooms: int = Field(2, ge=0, description="Number of standard bedrooms")
    master_bedrooms: int = Field(0, ge=0, description="Number of master bedrooms")
    kitchens: int = Field(1, ge=0, description="Number of kitchens")
    bathrooms: int = Field(1, ge=0, description="Number of bathrooms")
    living_rooms: int = Field(1, ge=0, description="Number of living rooms")
    parking_spaces: int = Field(1, ge=0, description="Number of parking spaces")
    staircase_required: bool = Field(False, description="Require staircase placement")
    staircase_position: str = Field("inside", description="Staircase position: 'inside' or 'outside'")
    garden: bool = Field(True, description="Include outdoor garden space")
    pool: bool = Field(False, description="Include swimming pool")
    solver: str = Field("classical", description="Solver backend: 'classical' or 'dwave'")
    num_reads: int = Field(200, ge=10, le=1000, description="Number of solver reads")

# Response Data Model
class OptimizationResponse(BaseModel):
    success: bool
    valid: bool
    building_id: str
    space_utilization: float
    design_score: float
    solver_label: str
    quantum_execution: bool
    site: dict
    floors: list
    rooms: list
    walls: list
    openings: list

@app.get("/", summary="Health Check")
def health_check():
    """Health check endpoint returning API status."""
    return {
        "status": "healthy",
        "service": "Q-BuildOpt Optimization API",
        "version": "1.0.0"
    }

@app.post("/api/optimize", response_model=OptimizationResponse, summary="Optimize Layout")
def optimize_layout(req: OptimizationRequest):
    """
    Accepts building requirements, builds QUBO / BQM model, runs local solver,
    validates hard constraint feasibility, decodes solution geometry, and returns
    structured JSON layout data for web frontend 2D/3D rendering.
    """
    try:
        rules_config = load_rules_config()

        # 1. Build User Requirements
        user_reqs = BuildingRequirements(
            site_width=req.site_width,
            site_length=req.site_length,
            floors=req.floors,
            staircase_required=req.staircase_required,
            staircase_position=req.staircase_position,
            master_bedrooms=req.master_bedrooms,
            bedrooms=req.bedrooms,
            kitchens=req.kitchens,
            bathrooms=req.bathrooms,
            living_rooms=req.living_rooms,
            parking_spaces=req.parking_spaces,
            garden_required=req.garden,
            pool_required=req.pool
        )

        # 2. Build BQM QUBO Model
        builder = QUBOBuilder(user_reqs, rules_config, cell_size=2.0)
        bqm, room_specs, variables = builder.build_bqm()
        validator = SolutionValidator(user_reqs, room_specs, variables)

        # 3. Solve BQM using requested solver backend
        if req.solver == "dwave":
            solver = DWaveSolver(num_reads=req.num_reads)
        else:
            solver = SimulatedAnnealingSolver(num_reads=req.num_reads)

        sampleset = solver.solve(bqm)

        # 4. Feasibility Selection
        best_sample = None
        best_energy = float('inf')
        best_report = None
        best_active_rooms = None

        for datum in sampleset.data():
            sample = datum.sample
            energy = datum.energy
            is_valid, report, active_rooms = validator.validate_sample(sample)

            if is_valid and energy < best_energy:
                best_energy = energy
                best_sample = sample
                best_report = report
                best_active_rooms = active_rooms

        if best_report is None or best_active_rooms is None:
            raise HTTPException(
                status_code=422,
                detail="Optimization failed: No feasible building layout configuration found for supplied requirements."
            )

        # 5. Solution Decoding & Metrics Calculation
        building_id = "API_BLDG_001"
        decoder = SolutionDecoder(user_reqs, variables)
        building = decoder.decode_building(best_active_rooms, building_id=building_id)
        utilization = EvaluationMetrics.calculate_space_utilization(building)

        design_score = round(0.95 - (best_energy / 10000.0) * 0.05, 2) if best_energy < 0 else 0.90
        solver_label = "D-Wave Ocean SDK Local" if req.solver == "dwave" else "Simulated Annealing"

        rooms_list = [
            {
                "id": r.id,
                "type": r.type,
                "floor": r.floor,
                "x": r.x, "y": r.y, "z": r.z,
                "width": r.width, "length": r.length, "height": r.height,
                "area": r.area, "rotation": r.rotation
            } for r in building.rooms
        ]

        walls_list = [
            {
                "id": w.id,
                "wall_type": w.wall_type,
                "x1": w.x1, "y1": w.y1, "z1": w.z1,
                "x2": w.x2, "y2": w.y2, "z2": w.z2,
                "height": w.height, "length": w.length
            } for w in building.walls
        ]

        openings_list = [
            {
                "id": o.id,
                "type": o.opening_type,
                "parent_wall_id": o.parent_wall_id,
                "x": o.x, "y": o.y, "z": o.z,
                "width": o.width, "height": o.height
            } for o in building.openings
        ]

        floors_list = [
            {
                "floor_level": f,
                "rooms": [r for r in rooms_list if r["floor"] == f]
            } for f in range(building.floors)
        ]

        return OptimizationResponse(
            success=True,
            valid=best_report["valid"],
            building_id=building_id,
            space_utilization=round(utilization * 100, 2),
            design_score=design_score,
            solver_label=solver_label,
            quantum_execution=False,
            site={
                "width": building.site.width,
                "length": building.site.length,
                "area": building.site.area,
                "boundary": building.site.boundary_polygon
            },
            floors=floors_list,
            rooms=rooms_list,
            walls=walls_list,
            openings=openings_list
        )

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
