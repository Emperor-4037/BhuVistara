import numpy as np
from pipelines.c1_lulc.zonal import pixel_counts_to_area_km2, stratified_sample_indices

def test_area_conversion():
    assert pixel_counts_to_area_km2({5: 100})[5] == 0.01

def test_stratified_sampling_deterministic_and_counts():
    labels = np.array([1]*20 + [2]*10 + [3]*5)
    a = stratified_sample_indices(labels, 5, seed=7)
    b = stratified_sample_indices(labels, 5, seed=7)
    assert (a == b).all()
    assert len(a) == 15
    assert [len(np.flatnonzero(labels[a] == c)) for c in [1,2,3]] == [5,5,5]
