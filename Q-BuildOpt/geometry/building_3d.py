import json
import os
from typing import List
from model.building_representation import Building

class Building3DExporter:
    """Exports complete 3D building configuration into Wavefront .OBJ and .JSON formats."""

    @staticmethod
    def export_json(bldg: Building, filepath: str):
        data = {
            'building_id': bldg.id,
            'site': {
                'width': bldg.site.width,
                'length': bldg.site.length,
                'area': bldg.site.area,
                'boundary': bldg.site.boundary_polygon
            },
            'floors': bldg.floors,
            'rooms': [
                {
                    'id': r.id,
                    'type': r.type,
                    'floor': r.floor,
                    'x': r.x, 'y': r.y, 'z': r.z,
                    'width': r.width, 'length': r.length, 'height': r.height,
                    'area': r.area, 'rotation': r.rotation
                } for r in bldg.rooms
            ],
            'walls': [
                {
                    'id': w.id,
                    'wall_type': w.wall_type,
                    'x1': w.x1, 'y1': w.y1, 'z1': w.z1,
                    'x2': w.x2, 'y2': w.y2, 'z2': w.z2,
                    'height': w.height, 'length': w.length
                } for w in bldg.walls
            ],
            'openings': [
                {
                    'id': o.id,
                    'type': o.opening_type,
                    'parent_wall_id': o.parent_wall_id,
                    'x': o.x, 'y': o.y, 'z': o.z,
                    'width': o.width, 'height': o.height
                } for o in bldg.openings
            ]
        }
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)

    @staticmethod
    def export_obj(bldg: Building, filepath: str):
        """Export 3D building box meshes into standard Wavefront OBJ file."""
        vertices = []
        faces = []

        def add_box(x, y, z, dx, dy, dz):
            start_v = len(vertices) + 1
            pts = [
                (x, y, z),
                (x + dx, y, z),
                (x + dx, y + dy, z),
                (x, y + dy, z),
                (x, y, z + dz),
                (x + dx, y, z + dz),
                (x + dx, y + dy, z + dz),
                (x, y + dy, z + dz)
            ]
            vertices.extend(pts)
            f_list = [
                (start_v, start_v+1, start_v+2, start_v+3),
                (start_v+4, start_v+7, start_v+6, start_v+5),
                (start_v, start_v+4, start_v+5, start_v+1),
                (start_v+2, start_v+6, start_v+7, start_v+3),
                (start_v, start_v+3, start_v+7, start_v+4),
                (start_v+1, start_v+5, start_v+6, start_v+2)
            ]
            faces.extend(f_list)

        for r in bldg.rooms:
            add_box(r.x, r.y, r.z, r.width, r.length, r.height)

        with open(filepath, 'w') as f:
            f.write(f"# Q-BuildOpt Generated 3D Building Mesh: {bldg.id}\n")
            for vx, vy, vz in vertices:
                f.write(f"v {vx:.4f} {vy:.4f} {vz:.4f}\n")
            for f1, f2, f3, f4 in faces:
                f.write(f"f {f1} {f2} {f3} {f4}\n")
