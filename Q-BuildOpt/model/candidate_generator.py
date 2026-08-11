import math
from typing import List, Dict, Tuple
from .building_representation import BuildingRequirements

class CandidateGenerator:
    """Generates discrete grid candidate variables for requested building components."""

    def __init__(self, reqs: BuildingRequirements, cell_size: float = 2.0):
        self.reqs = reqs
        self.cell_size = cell_size
        self.grid_nx = max(1, math.floor(reqs.site_width / cell_size))
        self.grid_ny = max(1, math.floor(reqs.site_length / cell_size))

    def generate_candidates(self) -> Tuple[List[dict], Dict[str, dict]]:
        """
        Generate candidate variables.
        Returns:
            room_specs: list of required rooms
            variables: dict mapping var_name -> candidate Placement metadata
        """
        room_specs = self.reqs.get_room_specifications()
        variables = {}

        for spec in room_specs:
            r_id = spec['req_id']
            r_type = spec['type']
            w = spec['width']
            l = spec['length']

            # Orientations (0 deg: w x l, 90 deg: l x w)
            orientations = [(w, l, 0)]
            if abs(w - l) > 1e-3:
                orientations.append((l, w, 90))

            for floor in range(self.reqs.floors):
                # Filter outdoor vs indoor placement
                if r_type in ['garden', 'pool', 'parking'] and floor > 0:
                    continue  # Outdoor components stay on ground floor

                for rw, rl, rot in orientations:
                    # Check grid cells where room fits within site boundary
                    max_i = int(math.floor((self.reqs.site_width - rw) / self.cell_size))
                    max_j = int(math.floor((self.reqs.site_length - rl) / self.cell_size))

                    for i in range(max_i + 1):
                        for j in range(max_j + 1):
                            x = i * self.cell_size
                            y = j * self.cell_size
                            var_name = f"x_{r_id}_f{floor}_i{i}_j{j}_rot{rot}"
                            
                            # Covered grid cells
                            covered_cells = set()
                            c_i_min = i
                            c_i_max = int(math.floor((x + rw - 1e-4) / self.cell_size))
                            c_j_min = j
                            c_j_max = int(math.floor((y + rl - 1e-4) / self.cell_size))
                            
                            for ci in range(c_i_min, c_i_max + 1):
                                for cj in range(c_j_min, c_j_max + 1):
                                    covered_cells.add((ci, cj, floor))

                            variables[var_name] = {
                                'var_name': var_name,
                                'room_id': r_id,
                                'room_type': r_type,
                                'floor': floor,
                                'x': x,
                                'y': y,
                                'width': rw,
                                'length': rl,
                                'rotation': rot,
                                'covered_cells': covered_cells
                            }

        return room_specs, variables
