import os
import pandas as pd

class DatasetLoader:
    """Loader and inspector for Q-BuildOpt final dataset."""
    
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.tables = {}
        self.load_dataset()
        
    def load_dataset(self):
        """Load all final dataset CSV files into DataFrames."""
        required_files = [
            'buildings.csv', 'floors.csv', 'components.csv', 
            'walls.csv', 'openings.csv', 'design_quality.csv'
        ]
        optional_files = ['site.csv', 'polygons.csv']
        
        for file in required_files + optional_files:
            file_path = os.path.join(self.data_dir, file)
            table_name = file.replace('.csv', '')
            if os.path.exists(file_path):
                self.tables[table_name] = pd.read_csv(file_path)
            elif file in required_files:
                raise FileNotFoundError(f"Required dataset file missing: {file_path}")

    def inspect_and_report(self) -> dict:
        """Inspect columns, data types, counts, and categories, then print a detailed dataset report."""
        report = {}
        
        num_buildings = len(self.tables.get('buildings', []))
        num_floors = len(self.tables.get('floors', []))
        num_components = len(self.tables.get('components', []))
        num_walls = len(self.tables.get('walls', []))
        num_openings = len(self.tables.get('openings', []))
        
        comp_df = self.tables.get('components', pd.DataFrame())
        room_types = comp_df['room_type'].dropna().unique().tolist() if 'room_type' in comp_df.columns else []
        component_types = comp_df['component_type'].dropna().unique().tolist() if 'component_type' in comp_df.columns else []
        
        dq_df = self.tables.get('design_quality', pd.DataFrame())
        quality_metrics = [c for c in dq_df.columns if c != 'building_id']
        
        report = {
            'num_buildings': num_buildings,
            'num_floors': num_floors,
            'num_components': num_components,
            'num_walls': num_walls,
            'num_openings': num_openings,
            'room_types': sorted(room_types),
            'component_types': sorted(component_types),
            'quality_metrics': quality_metrics,
            'tables_summary': {}
        }
        
        for name, df in self.tables.items():
            report['tables_summary'][name] = {
                'row_count': len(df),
                'columns': list(df.columns),
                'dtypes': {col: str(dtype) for col, dtype in df.dtypes.items()}
            }
            
        print("==================================================")
        print("           Q-BUILDOPT FINAL DATASET REPORT        ")
        print("==================================================")
        print(f"Buildings: {num_buildings:,}")
        print(f"Floors:    {num_floors:,}")
        print(f"Components:{num_components:,}")
        print(f"Walls:     {num_walls:,}")
        print(f"Openings:  {num_openings:,}")
        print("\nRoom Types:")
        for rt in sorted(room_types):
            count = (comp_df['room_type'] == rt).sum()
            print(f"  - {rt:18s}: {count} occurrences")
        print("\nComponent Types:")
        for ct in sorted(component_types):
            count = (comp_df['component_type'] == ct).sum()
            print(f"  - {ct:18s}: {count} occurrences")
        print("\nAvailable Design Quality Metrics:")
        for qm in quality_metrics:
            print(f"  - {qm}")
        print("==================================================\n")
        
        return report

if __name__ == '__main__':
    data_dir = r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\final_dataset"
    loader = DatasetLoader(data_dir)
    loader.inspect_and_report()
