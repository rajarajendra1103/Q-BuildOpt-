from typing import Dict, List, Tuple
from .building_representation import BuildingRequirements, Room

class SolutionValidator:
    """Validates physical building configuration against hard constraints."""

    def __init__(self, reqs: BuildingRequirements, room_specs: List[dict], variables: Dict[str, dict]):
        self.reqs = reqs
        self.room_specs = room_specs
        self.variables = variables

    def validate_sample(self, sample: dict) -> Tuple[bool, dict, List[Room]]:
        """
        Validate binary sample against all hard constraints.
        Returns:
            is_valid (bool)
            report (dict)
            active_rooms (List[Room])
        """
        active_vars = [var_name for var_name, val in sample.items() if val == 1]
        active_rooms = []

        # 1. Room Count Check
        selected_room_ids = set()
        duplicate_room_ids = set()
        for var_name in active_vars:
            if var_name in self.variables:
                meta = self.variables[var_name]
                r_id = meta['room_id']
                if r_id in selected_room_ids:
                    duplicate_room_ids.add(r_id)
                selected_room_ids.add(r_id)

                room = Room(
                    id=f"R_{len(active_rooms)}",
                    type=meta['room_type'],
                    floor=meta['floor'],
                    x=meta['x'],
                    y=meta['y'],
                    z=float(meta['floor'] * 2.8),
                    width=meta['width'],
                    length=meta['length'],
                    height=2.8,
                    area=meta['width'] * meta['length'],
                    rotation=float(meta['rotation']),
                    original_type=meta['room_type']
                )
                active_rooms.append(room)

        total_req_rooms = len(self.room_specs)
        missing_rooms_count = total_req_rooms - len(selected_room_ids)
        duplicate_count = len(duplicate_room_ids)

        # 2. Site Boundary Containment Check
        boundary_violations = 0
        for r in active_rooms:
            if r.x < 0 or r.y < 0 or (r.x + r.width) > (self.reqs.site_width + 1e-4) or (r.y + r.length) > (self.reqs.site_length + 1e-4):
                boundary_violations += 1

        # 3. Room Overlap Check
        room_overlaps = 0
        for i in range(len(active_rooms)):
            for j in range(i + 1, len(active_rooms)):
                if active_rooms[i].intersects(active_rooms[j]):
                    room_overlaps += 1

        # 4. Staircase & Special Requirements Check
        staircase_violation = 0
        if self.reqs.floors > 1 and self.reqs.staircase_required:
            has_stair = any(r.type == 'staircase' for r in active_rooms)
            if not has_stair:
                staircase_violation = 1

        parking_violation = 0
        if self.reqs.parking_spaces > 0:
            p_count = sum(1 for r in active_rooms if r.type == 'parking')
            if p_count < self.reqs.parking_spaces:
                parking_violation = self.reqs.parking_spaces - p_count

        is_valid = (
            missing_rooms_count == 0 and
            duplicate_count == 0 and
            boundary_violations == 0 and
            room_overlaps == 0 and
            staircase_violation == 0 and
            parking_violation == 0
        )

        report = {
            'valid': is_valid,
            'missing_rooms': missing_rooms_count,
            'duplicate_rooms': duplicate_count,
            'room_overlap': room_overlaps,
            'boundary_violation': boundary_violations,
            'staircase_violation': staircase_violation,
            'parking_violation': parking_violation,
            'total_active_rooms': len(active_rooms),
            'hard_constraint_pass': is_valid
        }

        return is_valid, report, active_rooms
