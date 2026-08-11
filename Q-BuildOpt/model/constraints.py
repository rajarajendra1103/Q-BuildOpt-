import dimod  # type: ignore
from typing import Dict, List

class ConstraintEngine:
    """Applies hard constraint penalties to BQM."""

    def __init__(self, room_specs: List[dict], variables: Dict[str, dict], hard_weight: float = 10000.0):
        self.room_specs = room_specs
        self.variables = variables
        self.hard_weight = hard_weight

    def apply_hard_constraints(self, bqm: dimod.BinaryQuadraticModel):
        """Apply room count and room overlap hard constraints."""
        # 1. Exactly-one placement per room
        room_var_map = {}
        for var_name, meta in self.variables.items():
            r_id = meta['room_id']
            room_var_map.setdefault(r_id, []).append(var_name)

        for r_id, var_list in room_var_map.items():
            # (sum_v v - 1)^2 = sum_v v + 2 sum_{u<v} u*v - 2 sum_v v = -sum_v v + 2 sum_{u<v} u*v
            for v in var_list:
                bqm.add_variable(v, -self.hard_weight)
            for i in range(len(var_list)):
                for j in range(i + 1, len(var_list)):
                    bqm.add_interaction(var_list[i], var_list[j], 2.0 * self.hard_weight)

        # 2. Room non-overlap constraint
        cell_var_map = {}
        for var_name, meta in self.variables.items():
            r_id = meta['room_id']
            for cell in meta['covered_cells']:
                cell_var_map.setdefault(cell, []).append((r_id, var_name))

        for cell, occ_list in cell_var_map.items():
            for i in range(len(occ_list)):
                r1, v1 = occ_list[i]
                for j in range(i + 1, len(occ_list)):
                    r2, v2 = occ_list[j]
                    if r1 != r2:
                        bqm.add_interaction(v1, v2, self.hard_weight)
