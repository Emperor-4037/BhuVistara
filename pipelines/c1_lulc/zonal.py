"""Optional network-dependent LULC zonal extraction. Not run by seed in the offline prototype."""
import numpy as np

ESRI_CLASSES = {1: "water", 2: "trees", 4: "crops", 5: "built", 7: "bare", 8: "flooded_veg", 9: "clouds", 10: "rangeland", 11: "snow_ice"}

def pixel_counts_to_area_km2(counts, pixel_width_m=10.0, pixel_height_m=10.0):
    area_each = pixel_width_m * pixel_height_m / 1_000_000.0
    return {int(k): float(v) * area_each for k, v in counts.items()}

def stratified_sample_indices(labels, per_class, seed=42, valid_mask=None):
    """Return deterministic indices sampled without replacement from each class stratum."""
    labels = np.asarray(labels).ravel()
    valid = np.ones(labels.shape, dtype=bool) if valid_mask is None else np.asarray(valid_mask).ravel().astype(bool)
    rng = np.random.default_rng(seed)
    selected = []
    for cls in sorted(np.unique(labels[valid])):
        idx = np.flatnonzero((labels == cls) & valid)
        take = min(int(per_class), len(idx))
        if take:
            selected.extend(rng.choice(idx, size=take, replace=False).tolist())
    return np.asarray(sorted(selected), dtype=int)

def run():
    raise RuntimeError("Network-dependent STAC extraction is intentionally not run in the offline prototype. Install requirements-lulc.txt and adapt this entry point when network access is approved.")

if __name__ == "__main__":
    run()
