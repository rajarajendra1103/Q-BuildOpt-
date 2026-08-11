import dimod  # type: ignore
from typing import Dict, List, Tuple
from model.building_representation import Building

class EvaluationMetrics:
    """Computes optimization and architectural metrics for generated building designs."""

    @staticmethod
    def calculate_space_utilization(bldg: Building) -> float:
        total_room_area = sum(r.area for r in bldg.rooms)
        site_area = bldg.site.area
        return round(total_room_area / site_area, 4) if site_area > 0 else 0.0

    @staticmethod
    def evaluate_solution_set(sampleset: dimod.SampleSet, validator) -> dict:
        total_samples = len(sampleset)
        valid_samples = 0
        min_energy = float('inf')
        best_valid_energy = float('inf')

        for datum in sampleset.data():
            sample = datum.sample
            energy = datum.energy
            min_energy = min(min_energy, energy)
            
            is_valid, _, _ = validator.validate_sample(sample)
            if is_valid:
                valid_samples += 1
                best_valid_energy = min(best_valid_energy, energy)

        pass_rate = round(valid_samples / total_samples, 4) if total_samples > 0 else 0.0
        return {
            'total_samples': total_samples,
            'valid_samples': valid_samples,
            'pass_rate': pass_rate,
            'min_sample_energy': round(min_energy, 4) if min_energy != float('inf') else None,
            'best_valid_energy': round(best_valid_energy, 4) if best_valid_energy != float('inf') else None
        }
