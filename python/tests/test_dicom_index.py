"""DICOM point index lists (formats.md, DICOM "Annotations"): the standard counts values, x and y
each one; a list that's bad as values but fits exactly as points (ALOVAS 1 writes those) is read
as points, reported; one that fits neither way skips its annotations."""
import io
import json
import struct
from pathlib import Path

import pytest

import wsiannotations as wa

pydicom = pytest.importorskip("pydicom")

SAMPLE = Path(__file__).resolve().parents[2] / "corpus/formats/dicom/sm_image.every-graphic-type.dcm"
TRIANGLE = [(0, 0), (10, 0), (10, 10)]
SQUARE = [(20, 0), (30, 0), (30, 10), (20, 10)]


def read(points, index):
    """The sample with its polygon group (group 5) replaced: `points` and `index`."""
    ds = pydicom.dcmread(SAMPLE)
    g = ds.AnnotationGroupSequence[4]
    assert g.GraphicType == "POLYGON"
    g.NumberOfAnnotations = len(index)
    g.PointCoordinatesData = struct.pack(f"<{2 * len(points)}f", *(c for p in points for c in p))
    g.LongPrimitivePointIndexList = struct.pack(f"<{len(index)}I", *index)
    out = io.BytesIO()
    ds.save_as(out, enforce_file_format=True)
    doc = wa.Document.from_data(out.getvalue())
    layer = json.loads(doc.to_json())["layers"][4]
    geoms = [f["geometry"] for f in layer["features"]["features"]]
    issues = [(i.code, i.message) for i in doc.issues if "group 5" in i.message]
    return geoms, issues


def ring(points):
    return [list(map(float, p)) for p in points + points[:1]]


def test_values_as_the_standard_says():
    geoms, issues = read(TRIANGLE + SQUARE, [1, 7])
    assert [g["coordinates"][0] for g in geoms] == [ring(TRIANGLE), ring(SQUARE)]
    assert issues == []


def test_points_read_as_points_and_reported():
    geoms, issues = read(TRIANGLE + SQUARE, [1, 4])  # 4 is a point: as a value, it's a y
    assert [g["coordinates"][0] for g in geoms] == [ring(TRIANGLE), ring(SQUARE)]
    assert [code for code, _ in issues] == ["index-unit"]


def test_a_list_that_fits_both_ways_is_read_as_values():
    # Meant as points (4 then 3), but 5 is also a value index: 2 points, then 5.
    geoms, issues = read(SQUARE + TRIANGLE, [1, 5])
    assert [g["type"] for g in geoms] == ["LineString", "Polygon"]
    assert "index-unit" not in [code for code, _ in issues]


def test_a_list_that_fits_neither_way_skips_its_annotations():
    geoms, issues = read(TRIANGLE + SQUARE, [1, 30])
    assert geoms == []
    assert [code for code, _ in issues] == ["feature-skipped", "feature-skipped"]
