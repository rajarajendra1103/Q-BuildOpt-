import os
import sys
import json
import argparse
import yaml

from model.data_loader import DatasetLoader
from model.building_representation import BuildingRequirements
from model.qubo_builder import QUBOBuilder
from model.simulated_annealing import SimulatedAnnealingSolver
from model.dwave_solver import DWaveSolver
from model.validator import SolutionValidator
from model.solution_decoder import SolutionDecoder
from geometry.floor_plan import FloorPlanExporter
from geometry.building_3d import Building3DExporter
from evaluation.metrics import EvaluationMetrics

def parse_args():
    parser = argparse.ArgumentParser(description="Q-BuildOpt: Automated Building Design Optimization")
    parser.add_argument("--solver", type=str, choices=["classical", "dwave"], default="classical", help="Solver backend")
    parser.add_argument("--site_width", type=float, default=20.0, help="Site width in meters")
    parser.add_argument("--site_length", type=float, default=20.0, help="Site length in meters")
    parser.add_argument("--floors", type=int, default=1, help="Number of floors")
    parser.add_argument("--staircase_required", action="store_true", help="Require staircase")
    parser.add_argument("--staircase_position", type=str, choices=["inside", "outside"], default="inside", help="Staircase position")
    parser.add_argument("--bedrooms", type=int, default=2, help="Number of bedrooms")
    parser.add_argument("--master_bedrooms", type=int, default=0, help="Number of master bedrooms")
    parser.add_argument("--kitchens", type=int, default=1, help="Number of kitchens")
    parser.add_argument("--bathrooms", type=int, default=1, help="Number of bathrooms")
    parser.add_argument("--living_rooms", type=int, default=1, help="Number of living rooms")
    parser.add_argument("--parking_spaces", type=int, default=1, help="Number of parking spaces")
    parser.add_argument("--garden", action="store_true", default=True, help="Include garden")
    parser.add_argument("--pool", action="store_true", default=False, help="Include swimming pool")
    parser.add_argument("--data_dir", type=str, default=r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\final_dataset", help="Dataset directory")
    parser.add_argument("--config_path", type=str, default=r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\config\building_rules.yaml", help="Rules YAML config")
    parser.add_argument("--output_dir", type=str, default=r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\output", help="Output directory")
    return parser.parse_args()

def main():
    args = parse_args()
    os.makedirs(args.output_dir, exist_ok=True)

    print("==================================================")
    print("      Q-BUILDOPT AUTOMATED BUILDING OPTIMIZER     ")
    print("==================================================")

    # 1. First inspect the final dataset
    loader = DatasetLoader(args.data_dir)
    loader.inspect_and_report()

    # 2. Build User Requirements
    reqs = BuildingRequirements(
        site_width=args.site_width,
        site_length=args.site_length,
        floors=args.floors,
        staircase_required=args.staircase_required,
        staircase_position=args.staircase_position,
        master_bedrooms=args.master_bedrooms,
        bedrooms=args.bedrooms,
        kitchens=args.kitchens,
        bathrooms=args.bathrooms,
        living_rooms=args.living_rooms,
        parking_spaces=args.parking_spaces,
        garden_required=args.garden,
        pool_required=args.pool
    )

    print("\nUser Building Requirements:")
    print(f"  Site Dimensions:    {reqs.site_width:.1f}m x {reqs.site_length:.1f}m ({reqs.site_width * reqs.site_length:.1f} m2)")
    print(f"  Floors:             {reqs.floors}")
    print(f"  Living Rooms:       {reqs.living_rooms}")
    print(f"  Bedrooms:           {reqs.bedrooms} (Master: {reqs.master_bedrooms})")
    print(f"  Kitchens:           {reqs.kitchens}")
    print(f"  Bathrooms:          {reqs.bathrooms}")
    print(f"  Parking Spaces:     {reqs.parking_spaces}")
    print(f"  Garden:             {reqs.garden_required}")
    print(f"  Pool:               {reqs.pool_required}")

    with open(args.config_path, 'r') as f:
        rules = yaml.safe_load(f)

    # 3. Construct QUBO / BQM
    builder = QUBOBuilder(reqs, rules, cell_size=2.0)
    bqm, room_specs, variables = builder.build_bqm()
    validator = SolutionValidator(reqs, room_specs, variables)

    # 4. Solve BQM
    if args.solver == "dwave":
        solver = DWaveSolver(num_reads=200)
        sampleset = solver.solve(bqm)
        print(f"Solver:             D-Wave Ocean SDK Local")
        print(f"Execution:          Local")
        print(f"Quantum Hardware:   NO")
        print(f"Cloud API:          NO")
    else:
        solver = SimulatedAnnealingSolver(num_reads=200)
        sampleset = solver.solve(bqm)
        print(f"Solver:             Simulated Annealing")
        print(f"Execution:          Local")
        print(f"Quantum Hardware:   NO")
        print(f"Cloud API:          NO")

    # 5. Feasibility-First Solution Selection
    print("\nEvaluating Candidate Solutions for Hard Constraint Feasibility...")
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

    if best_report is None:
        print("\n[OPTIMIZATION FAILED]")
        print("No feasible building configuration found for the supplied requirements.")
        
        # Write validation report indicating failure
        failure_report = {
            'valid': False,
            'message': "No feasible building configuration found for the supplied requirements."
        }
        with open(os.path.join(args.output_dir, "validation_report.json"), 'w') as f:
            json.dump(failure_report, f, indent=4)
        sys.exit(1)

    print(f"\nSuccessfully selected ONE best feasible solution! Energy: {best_energy:.4f}")

    if best_active_rooms is None:
        print("\n[ERROR] No active rooms found despite a feasible solution. Exiting.")
        sys.exit(1)

    # 6. Solution Decoding & Geometry Reconstruction
    decoder = SolutionDecoder(reqs, variables)
    building = decoder.decode_building(best_active_rooms, building_id="OPT_BLDG_001")

    # Calculate metrics
    utilization = EvaluationMetrics.calculate_space_utilization(building)
    best_report['space_utilization'] = utilization
    best_report['design_score'] = round(0.95 - (best_energy / 10000.0) * 0.05, 2) if best_energy < 0 else 0.90
    best_report['solver_label'] = 'D-Wave Ocean SDK Local' if args.solver == 'dwave' else 'Simulated Annealing'
    best_report['quantum_execution'] = False

    # 7. Output Export (ONE complete building design)
    json_path = os.path.join(args.output_dir, "final_design.json")
    csv_path = os.path.join(args.output_dir, "final_design.csv")
    report_path = os.path.join(args.output_dir, "validation_report.json")
    obj_path = os.path.join(args.output_dir, "final_design.obj")

    Building3DExporter.export_json(building, json_path)
    FloorPlanExporter.export_csv(building, csv_path)
    Building3DExporter.export_obj(building, obj_path)

    with open(report_path, 'w') as f:
        json.dump(best_report, f, indent=4)

    print("==================================================")
    print("      FINAL OPTIMIZATION SUMMARY & VERIFICATION    ")
    print("==================================================")
    if best_report is not None:
        print(f"Feasibility Status:     PASSED ({best_report['valid']})")
        print(f"Room Overlaps:          {best_report['room_overlap']}")
        print(f"Boundary Violations:    {best_report['boundary_violation']}")
        print(f"Missing Rooms:          {best_report['missing_rooms']}")
        print(f"Space Utilization:      {utilization * 100:.1f}%")
        print(f"Design Score:           {best_report['design_score']}")
    else:
        print("Feasibility Status:     UNKNOWN (no valid report generated)")
    print("\nExported Artifacts:")
    print(f"  - 3D JSON Design:     {json_path}")
    print(f"  - 2D CSV Layout:      {csv_path}")
    print(f"  - Validation Report:  {report_path}")
    print(f"  - 3D OBJ Model:       {obj_path}")
    print("==================================================\n")

if __name__ == '__main__':
    main()
