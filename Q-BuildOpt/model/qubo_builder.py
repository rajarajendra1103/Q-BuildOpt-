import dimod  # type: ignore
from typing import Tuple, Dict, List
from .building_representation import BuildingRequirements
from .candidate_generator import CandidateGenerator
from .constraints import ConstraintEngine
from .objective import ObjectiveEngine

class QUBOBuilder:
    """Constructs BinaryQuadraticModel (BQM) for building optimization."""

    def __init__(self, reqs: BuildingRequirements, rules_config: dict, cell_size: float = 2.0):
        self.reqs = reqs
        self.rules = rules_config
        self.cell_size = cell_size

    def build_bqm(self) -> Tuple[dimod.BinaryQuadraticModel, List[dict], Dict[str, dict]]:
        """
        Build and return BQM, room_specs, variables.
        """
        generator = CandidateGenerator(self.reqs, cell_size=self.cell_size)
        room_specs, variables = generator.generate_candidates()

        bqm = dimod.BinaryQuadraticModel(vartype='BINARY')

        # Add all variables
        for var_name in variables:
            bqm.add_variable(var_name, 0.0)

        # Apply Hard Constraints
        hard_w = self.rules.get('weights', {}).get('hard_penalty', 10000.0)
        c_engine = ConstraintEngine(room_specs, variables, hard_weight=hard_w)
        c_engine.apply_hard_constraints(bqm)

        # Apply Soft Objectives
        soft_w = self.rules.get('weights', {}).get('soft_weights', {})
        o_engine = ObjectiveEngine(variables, self.reqs.site_width, self.reqs.site_length, soft_weights=soft_w)
        o_engine.apply_soft_objectives(bqm)

        print(f"Constructed BQM: {len(bqm.variables)} variables, {len(bqm.quadratic)} interactions")
        return bqm, room_specs, variables
