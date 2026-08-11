from model.building_representation import Building

class DoorExporter:
    """Helper module for door and opening geometry processing."""
    @staticmethod
    def get_door_summary(bldg: Building) -> dict:
        return {
            'count': len(bldg.openings),
            'doors': sum(1 for o in bldg.openings if o.opening_type == 'door'),
            'windows': sum(1 for o in bldg.openings if o.opening_type == 'window')
        }
