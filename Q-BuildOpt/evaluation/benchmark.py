import sys
import os
import time
import yaml

# Add Q-BuildOpt root directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.building_representation import BuildingRequirements
from model.qubo_builder import QUBOBuilder
from model.simulated_annealing import SimulatedAnnealingSolver
from model.dwave_solver import DWaveSolver
from model.validator import SolutionValidator
from evaluation.metrics import EvaluationMetrics

def run_benchmark(reqs: BuildingRequirements, config_path: str):
    """Benchmark Classical Simulated Annealing vs D-Wave Quantum Annealing.

    D-Wave is only executed when DWAVE_API_TOKEN is configured.
    A classical fallback is never labeled as D-Wave.
    """
    with open(config_path, 'r') as f:
        rules = yaml.safe_load(f)

    print("==================================================")
    print("      Q-BUILDOPT SOLVER BENCHMARK COMPARISON      ")
    print("==================================================")

    # Build BQM (shared, identical for both solvers)
    builder = QUBOBuilder(reqs, rules, cell_size=2.0)
    bqm, room_specs, variables = builder.build_bqm()
    validator = SolutionValidator(reqs, room_specs, variables)

    # ------------------------------------------------------------------
    # 1. Classical Simulated Annealing
    # ------------------------------------------------------------------
    print("\nRunning Classical Simulated Annealing (100 reads)...")
    t0 = time.time()
    sa_solver = SimulatedAnnealingSolver(num_reads=100)
    sa_sampleset = sa_solver.solve(bqm)
    sa_time = round(time.time() - t0, 4)
    sa_metrics = EvaluationMetrics.evaluate_solution_set(sa_sampleset, validator)
    print(f"Simulated Annealing completed. Received {len(sa_sampleset)} samples.")

    # ------------------------------------------------------------------
    # 2. D-Wave Ocean SDK Local
    # ------------------------------------------------------------------
    print("\nRunning D-Wave Ocean SDK Local / TabuSampler (100 reads)...")
    t0 = time.time()
    dw_solver = DWaveSolver(num_reads=100)
    dw_executed = False
    dw_time = None
    dw_metrics = None
    dw_error_msg = None
    try:
        dw_sampleset = dw_solver.solve(bqm)
        dw_time = round(time.time() - t0, 4)
        dw_metrics = EvaluationMetrics.evaluate_solution_set(dw_sampleset, validator)
        dw_executed = True
        print(f"Ocean SDK Local completed. Received {len(dw_sampleset)} samples.")
    except SystemExit:
        dw_time = round(time.time() - t0, 4)
        dw_error_msg = "Ocean SDK local solver failed. Check that dwave-samplers is installed."

    print("\n------------------- BENCHMARK RESULTS -------------------")
    print(f"{'Metric':<25} | {'Simulated Annealing':<20} | {'Ocean SDK Local':<20}")
    print("-" * 72)

    if dw_executed and dw_metrics is not None:
        print(f"{'Runtime (seconds)':<25} | {sa_time:<20.4f} | {dw_time:<20.4f}")
        print(f"{'Valid Pass Rate':<25} | {sa_metrics['pass_rate']:<20.4f} | {dw_metrics['pass_rate']:<20.4f}")
        print(f"{'Valid Samples Count':<25} | {sa_metrics['valid_samples']:<20} | {dw_metrics['valid_samples']:<20}")
        print(f"{'Best Valid Energy':<25} | {str(sa_metrics['best_valid_energy']):<20} | {str(dw_metrics['best_valid_energy']):<20}")
    else:
        dw_label = "NOT EXECUTED"
        print(f"{'Runtime (seconds)':<25} | {sa_time:<20.4f} | {dw_label:<20}")
        print(f"{'Valid Pass Rate':<25} | {sa_metrics['pass_rate']:<20.4f} | {dw_label:<20}")
        print(f"{'Valid Samples Count':<25} | {sa_metrics['valid_samples']:<20} | {dw_label:<20}")
        print(f"{'Best Valid Energy':<25} | {str(sa_metrics['best_valid_energy']):<20} | {dw_label:<20}")
        print()
        print(f"Ocean SDK Local: NOT EXECUTED")
        if dw_error_msg:
            print(f"Reason: {dw_error_msg}")

    print("---------------------------------------------------------\n")


if __name__ == '__main__':
    reqs = BuildingRequirements(
        site_width=20.0,
        site_length=20.0,
        floors=1,
        staircase_required=False,
        master_bedrooms=0,
        bedrooms=2,
        kitchens=1,
        bathrooms=1,
        living_rooms=1,
        parking_spaces=1,
        garden_required=True
    )
    config_path = r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\config\building_rules.yaml"
    run_benchmark(reqs, config_path)
