from typing import Dict, List, Tuple
from .building_representation import BuildingRequirements, Building, Site, Room, Wall, Opening

class SolutionDecoder:
    """Decodes binary optimization sample into geometric Building representation."""

    def __init__(self, reqs: BuildingRequirements, variables: Dict[str, dict]):
        self.reqs = reqs
        self.variables = variables

    def decode_building(self, active_rooms: List[Room], building_id: str = "OPT_BLDG_001") -> Building:
        """Construct full Building instance with derived walls and openings."""
        site = Site(
            width=self.reqs.site_width,
            length=self.reqs.site_length,
            shape="rectangular",
            boundary_polygon=[
                (0.0, 0.0),
                (self.reqs.site_width, 0.0),
                (self.reqs.site_width, self.reqs.site_length),
                (0.0, self.reqs.site_length)
            ]
        )

        bldg = Building(
            id=building_id,
            site=site,
            floors=self.reqs.floors,
            rooms=active_rooms
        )

        # Generate wall segments for rooms
        wall_counter = 0
        opening_counter = 0
        for r in active_rooms:
            # 4 wall segments for each room box
            corners = [
                (r.x, r.y),
                (r.x + r.width, r.y),
                (r.x + r.width, r.y + r.length),
                (r.x, r.y + r.length)
            ]

            for idx in range(4):
                p1 = corners[idx]
                p2 = corners[(idx + 1) % 4]
                w_id = f"{building_id}_W{wall_counter}"
                wall_counter += 1

                # Check if wall is on compound / site perimeter
                is_ext = (
                    abs(p1[0]) < 1e-3 and abs(p2[0]) < 1e-3 or
                    abs(p1[1]) < 1e-3 and abs(p2[1]) < 1e-3 or
                    abs(p1[0] - self.reqs.site_width) < 1e-3 and abs(p2[0] - self.reqs.site_width) < 1e-3 or
                    abs(p1[1] - self.reqs.site_length) < 1e-3 and abs(p2[1] - self.reqs.site_length) < 1e-3
                )
                w_type = "external" if is_ext else "internal"
                length = ((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)**0.5

                wall = Wall(
                    id=w_id,
                    building_id=building_id,
                    floor_id=f"{building_id}_FL{r.floor}",
                    wall_type=w_type,
                    x1=round(p1[0], 4), y1=round(p1[1], 4), z1=round(r.z, 4),
                    x2=round(p2[0], 4), y2=round(p2[1], 4), z2=round(r.z, 4),
                    height=r.height,
                    length=round(length, 4)
                )
                bldg.walls.append(wall)

                # Add a door opening for main living/bedroom components
                if r.type in ['living_room', 'bedroom', 'master_bedroom', 'kitchen', 'bathroom'] and idx == 0:
                    op = Opening(
                        id=f"{building_id}_O{opening_counter}",
                        building_id=building_id,
                        floor_id=f"{building_id}_FL{r.floor}",
                        opening_type="door",
                        parent_wall_id=w_id,
                        x=round((p1[0] + p2[0]) / 2.0, 4),
                        y=round((p1[1] + p2[1]) / 2.0, 4),
                        z=round(r.z + 1.0, 4),
                        width=0.9,
                        height=2.0,
                        orientation=0.0
                    )
                    bldg.openings.append(op)
                    opening_counter += 1

        return bldg
