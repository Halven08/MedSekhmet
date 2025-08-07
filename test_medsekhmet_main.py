import os
import json
import tempfile
import numpy as np
import pytest
from unittest import mock
from MedSekhmet_main import ImageAnalyzer

class DummyRoot:
    def __init__(self):
        self.title = lambda x: None

@pytest.fixture
def analyzer(tmp_path):
    # Use a dummy Tk root and override regions_file to a temp file
    root = DummyRoot()
    analyzer = ImageAnalyzer(root)
    analyzer.regions_file = str(tmp_path / "regions.json")
    return analyzer

def test_is_dicom_file_true_false(tmp_path, analyzer):
    dicom_file = tmp_path / "file.dcm"
    not_dicom_file = tmp_path / "file.txt"
    # Write DICOM header
    with open(dicom_file, "wb") as f:
        f.write(b"\x00" * 128 + b"DICM" + b"\x00" * 100)
    # Write non-DICOM file
    with open(not_dicom_file, "wb") as f:
        f.write(b"not a dicom")
    assert analyzer.is_dicom_file(str(dicom_file)) is True
    assert analyzer.is_dicom_file(str(not_dicom_file)) is False

def test_save_and_load_regions(analyzer):
    analyzer.selected_regions = [
        {"x": 1, "y": 2, "width": 3, "height": 4}
    ]
    shape = (10, 10)
    analyzer.save_regions(shape)
    loaded = analyzer.load_saved_regions(shape)
    assert loaded == analyzer.selected_regions
    # Shape mismatch returns empty
    assert analyzer.load_saved_regions((5, 5)) == []

def test_add_manual_region_edge_case(analyzer, monkeypatch):
    analyzer.image_data = np.zeros((20, 20), dtype=np.uint8)
    # Simulate user entering coordinates at the edge
    monkeypatch.setattr("tkinter.simpledialog.askinteger", side_effect=[19, 19, 1, 1])
    monkeypatch.setattr("tkinter.messagebox.showwarning", lambda *a, **k: None)
    analyzer.add_manual_region()
    assert analyzer.selected_regions[-1] == {"x": 19, "y": 19, "width": 1, "height": 1}

def test_calculate_metrics_typical(monkeypatch, analyzer):
    # Prepare two regions with known values
    img = np.ones((10, 10), dtype=np.float32) * 10
    img[5:, 5:] = 20
    analyzer.image_data = img
    analyzer.selected_regions = [
        {"x": 0, "y": 0, "width": 5, "height": 5},   # All 10s
        {"x": 5, "y": 5, "width": 5, "height": 5},   # All 20s
    ]
    # Patch messagebox to capture output
    results = {}
    def fake_showinfo(title, msg):
        results["msg"] = msg
    monkeypatch.setattr("tkinter.messagebox.showinfo", fake_showinfo)
    analyzer.calculate_metrics()
    assert "Region 1 SNR" in results["msg"]
    assert "CNR between regions" in results["msg"]

def test_calculate_metrics_insufficient_regions(monkeypatch, analyzer):
    analyzer.selected_regions = [{"x": 0, "y": 0, "width": 1, "height": 1}]
    monkeypatch.setattr("tkinter.messagebox.showwarning", lambda *a, **k: None)
    analyzer.calculate_metrics()  # Should not raise

def test_clear_regions(analyzer):
    analyzer.selected_regions = [{"x": 1, "y": 2, "width": 3, "height": 4}]
    # Create a dummy regions file
    with open(analyzer.regions_file, "w") as f:
        json.dump({}, f)
    analyzer.clear_regions()
    assert analyzer.selected_regions == []
    assert not os.path.exists(analyzer.regions_file)