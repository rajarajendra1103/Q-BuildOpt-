import pandas as pd
import numpy as np

class FeatureBuilder:
    """Extracts empirical room statistics from the reference dataset."""

    def __init__(self, components_df: pd.DataFrame):
        self.df = components_df

    def extract_room_statistics(self) -> dict:
        """Extract average width, length, height, and min area per room_type."""
        stats = {}
        if self.df.empty or 'room_type' not in self.df.columns:
            return stats

        for rtype, group in self.df.groupby('room_type'):
            stats[rtype] = {
                'count': len(group),
                'mean_width': round(float(group['width'].mean()), 2) if 'width' in group.columns else 4.0,
                'mean_length': round(float(group['length'].mean()), 2) if 'length' in group.columns else 4.0,
                'mean_height': round(float(group['height'].mean()), 2) if 'height' in group.columns else 2.8,
                'mean_area': round(float(group['area'].mean()), 2) if 'area' in group.columns else 16.0,
                'min_area': round(float(group['area'].min()), 2) if 'area' in group.columns else 5.0
            }
        return stats
