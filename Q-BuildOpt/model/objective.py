import math
import dimod  # type: ignore
from typing import Dict

class ObjectiveEngine:
    """Applies soft architectural objective penalties and rewards to BQM."""

    def __init__(self, variables: Dict[str, dict], site_w: float, site_l: float, soft_weights: dict):
        self.variables = variables
        self.site_w = site_w
        self.site_l = site_l
        self.weights = soft_weights

    def apply_soft_objectives(self, bqm: dimod.BinaryQuadraticModel):
        """Apply adjacency rewards and circulation/centralization terms."""
        adj_reward = self.weights.get('adjacency_reward', 50.0)
        central_reward = self.weights.get('centralization_reward', 25.0)

        site_center_x = self.site_w / 2.0
        site_center_y = self.site_l / 2.0

        # Linear centralization reward for main indoor rooms
        for var_name, meta in self.variables.items():
            if meta['room_type'] in ['living_room', 'bedroom', 'master_bedroom']:
                cx = meta['x'] + meta['width'] / 2.0
                cy = meta['y'] + meta['length'] / 2.0
                dist_to_center = math.sqrt((cx - site_center_x)**2 + (cy - site_center_y)**2)
                # Linear bonus for being closer to center
                bonus = -central_reward * (1.0 / (1.0 + dist_to_center))
                bqm.add_variable(var_name, bonus)

        # Pairwise adjacency rewards (e.g., bathroom near bedroom, kitchen near living room)
        var_items = list(self.variables.items())
        for i in range(len(var_items)):
            v1_name, meta1 = var_items[i]
            r1_type = meta1['room_type']
            cx1 = meta1['x'] + meta1['width'] / 2.0
            cy1 = meta1['y'] + meta1['length'] / 2.0

            for j in range(i + 1, len(var_items)):
                v2_name, meta2 = var_items[j]
                if meta1['room_id'] == meta2['room_id']:
                    continue
                if meta1['floor'] != meta2['floor']:
                    continue

                r2_type = meta2['room_type']
                # Pairwise relationships
                is_adjacent_pair = (
                    ('bedroom' in r1_type and r2_type == 'bathroom') or
                    (r1_type == 'bathroom' and 'bedroom' in r2_type) or
                    (r1_type == 'kitchen' and r2_type == 'living_room') or
                    (r1_type == 'living_room' and r2_type == 'kitchen')
                )

                if is_adjacent_pair:
                    cx2 = meta2['x'] + meta2['width'] / 2.0
                    cy2 = meta2['y'] + meta2['length'] / 2.0
                    dist = math.sqrt((cx1 - cx2)**2 + (cy1 - cy2)**2)
                    if dist <= 5.0:
                        # Reward proximity
                        reward = -adj_reward * (1.0 - dist / 5.0)
                        bqm.add_interaction(v1_name, v2_name, reward)
