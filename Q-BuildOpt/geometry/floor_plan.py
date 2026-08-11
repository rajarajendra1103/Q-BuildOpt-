import pandas as pd
from typing import List
from model.building_representation import Building

class FloorPlanExporter:
    """Exports 2D floorplan data into CSV and JSON formats."""

    @staticmethod
    def export_csv(bldg: Building, filepath: str):
        rows = []
        for r in bldg.rooms:
            rows.append({
                'component_id': r.id,
                'building_id': bldg.id,
                'floor_id': f"{bldg.id}_FL{r.floor}",
                'component_type': r.type,
                'room_type': r.type,
                'x': r.x, 'y': r.y, 'z': r.z,
                'width': r.width, 'length': r.length, 'height': r.height,
                'area': r.area, 'rotation': r.rotation
            })
        pd.DataFrame(rows).to_csv(filepath, index=False)
