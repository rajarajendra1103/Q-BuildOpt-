from dataclasses import dataclass, field
from typing import List, Optional, Tuple

@dataclass
class Site:
    width: float
    length: float
    shape: str = "rectangular"
    boundary_polygon: Optional[List[Tuple[float, float]]] = None

    @property
    def area(self) -> float:
        return self.width * self.length

@dataclass
class Room:
    id: str
    type: str
    floor: int
    x: float
    y: float
    z: float
    width: float
    length: float
    height: float
    area: float
    rotation: float = 0.0
    original_type: str = ""

    def bounding_box_2d(self) -> Tuple[float, float, float, float]:
        """Return (min_x, min_y, max_x, max_y)."""
        return (self.x, self.y, self.x + self.width, self.y + self.length)

    def intersects(self, other: 'Room') -> bool:
        """Check 2D bounding box intersection on same floor."""
        if self.floor != other.floor:
            return False
        ax1, ay1, ax2, ay2 = self.bounding_box_2d()
        bx1, by1, bx2, by2 = other.bounding_box_2d()
        return not (ax2 <= bx1 or bx2 <= ax1 or ay2 <= by1 or by2 <= ay1)

@dataclass
class Wall:
    id: str
    building_id: str
    floor_id: str
    wall_type: str
    x1: float
    y1: float
    z1: float
    x2: float
    y2: float
    z2: float
    height: float
    length: float
    thickness: Optional[float] = None

@dataclass
class Opening:
    id: str
    building_id: str
    floor_id: str
    opening_type: str
    parent_wall_id: Optional[str]
    x: float
    y: float
    z: float
    width: float
    height: float
    orientation: float = 0.0

@dataclass
class BuildingRequirements:
    site_width: float
    site_length: float
    floors: int = 1
    staircase_required: bool = False
    staircase_position: str = "inside"  # "inside" or "outside"
    compound_wall: bool = True
    main_gate: bool = True
    small_gate_count: int = 1
    master_bedrooms: int = 1
    bedrooms: int = 2
    kitchens: int = 1
    bathrooms: int = 2
    living_rooms: int = 1
    study_rooms: int = 0
    parking_spaces: int = 1
    garden_required: bool = True
    pool_required: bool = False
    roof_type: str = "flat"
    north_direction: float = 0.0

    def get_room_specifications(self) -> List[dict]:
        """Generate list of required room specs with default sizes."""
        specs = []
        spec_map = [
            ('master_bedroom', self.master_bedrooms, 5.0, 5.0),
            ('bedroom', self.bedrooms, 4.0, 4.0),
            ('living_room', self.living_rooms, 6.0, 6.0),
            ('kitchen', self.kitchens, 3.5, 3.5),
            ('bathroom', self.bathrooms, 2.5, 2.5),
            ('study', self.study_rooms, 3.5, 3.5),
        ]
        if self.staircase_required:
            spec_map.append(('staircase', 1, 3.0, 4.0))
        if self.parking_spaces > 0:
            spec_map.append(('parking', self.parking_spaces, 3.0, 6.0))
        if self.garden_required:
            spec_map.append(('garden', 1, 5.0, 8.0))
        if self.pool_required:
            spec_map.append(('pool', 1, 4.0, 8.0))

        idx = 0
        for rtype, count, default_w, default_l in spec_map:
            for _ in range(count):
                specs.append({
                    'req_id': f"req_{rtype}_{idx}",
                    'type': rtype,
                    'width': default_w,
                    'length': default_l,
                    'area': default_w * default_l
                })
                idx += 1
        return specs

@dataclass
class Building:
    id: str
    site: Site
    floors: int = 1
    rooms: List[Room] = field(default_factory=list)
    walls: List[Wall] = field(default_factory=list)
    openings: List[Opening] = field(default_factory=list)

    def total_room_area(self) -> float:
        return sum(r.area for r in self.rooms)
