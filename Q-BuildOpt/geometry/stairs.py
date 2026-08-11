from model.building_representation import Building

class StairExporter:
    """Helper module for staircase geometry processing."""
    @staticmethod
    def get_stair_summary(bldg: Building) -> dict:
        stairs = [r for r in bldg.rooms if r.type == 'staircase']
        return {
            'count': len(stairs),
            'positions': [(s.x, s.y, s.z) for s in stairs]
        }
