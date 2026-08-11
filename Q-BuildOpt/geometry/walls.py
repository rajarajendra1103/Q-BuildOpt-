from typing import List
from model.building_representation import Building, Wall

class WallExporter:
    """Helper module for wall geometry processing."""
    @staticmethod
    def get_wall_summary(bldg: Building) -> dict:
        return {
            'count': len(bldg.walls),
            'external_count': sum(1 for w in bldg.walls if w.wall_type == 'external'),
            'internal_count': sum(1 for w in bldg.walls if w.wall_type == 'internal')
        }
