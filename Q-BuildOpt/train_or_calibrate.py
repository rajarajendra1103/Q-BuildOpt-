import os
import yaml
from model.data_loader import DatasetLoader
from model.feature_builder import FeatureBuilder

def calibrate_rules(data_dir: str, config_path: str):
    """Calibrate default room dimensions using empirical dataset statistics."""
    print("Loading final dataset for empirical room calibration...")
    loader = DatasetLoader(data_dir)
    comp_df = loader.tables.get('components', None)
    
    if comp_df is None or comp_df.empty:
        print("[Calibration Warning] components.csv missing or empty. Keeping default rules.")
        return

    fb = FeatureBuilder(comp_df)
    stats = fb.extract_room_statistics()
    print("\nEmpirical Room Statistics Extracted:")
    for rtype, s in stats.items():
        print(f"  {rtype:15s}: mean width={s['mean_width']}m, mean length={s['mean_length']}m, min area={s['min_area']}m2")

    with open(config_path, 'r') as f:
        rules = yaml.safe_load(f)

    # Update default room dimensions with empirical averages if available
    room_dims = rules.get('default_room_dimensions', {})
    for rtype, s in stats.items():
        if rtype in room_dims:
            room_dims[rtype]['width'] = s['mean_width']
            room_dims[rtype]['length'] = s['mean_length']
            room_dims[rtype]['min_area'] = s['min_area']

    rules['default_room_dimensions'] = room_dims
    with open(config_path, 'w') as f:
        yaml.dump(rules, f, default_flow_style=False)

    print(f"\nSuccessfully calibrated rules configuration in: {config_path}")

if __name__ == '__main__':
    data_dir = r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\final_dataset"
    config_path = r"c:\Users\Thilak chodagiri\Desktop\QuantumPlan\Q-BuildOpt\config\building_rules.yaml"
    calibrate_rules(data_dir, config_path)
