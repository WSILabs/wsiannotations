import json
import shutil
from pathlib import Path

import pytest

import wsiannotations as wa

SQUARE = {"type": "Polygon", "coordinates": [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]}
SHIFTED = {"type": "Polygon", "coordinates": [[[5, 5], [15, 5], [15, 15], [5, 15], [5, 5]]]}


def test_versions():
    assert wa.spec_version == "1.0"
    assert wa.__version__


def test_read_inspect_write():
    doc = wa.Document.from_json(json.dumps({
        "layers": [{"id": "l", "features": [
            {"type": "Feature", "id": 7, "geometry": SQUARE, "properties": {"name": "sq", "color": "#ff8000"}},
            {"type": "Feature", "id": "bad", "geometry": None},
        ]}]}))
    (layer,) = doc.layers
    (f,) = layer.features
    assert f.id == "7"
    assert f.properties == {"name": "sq", "color": "#ff8000"}
    assert f.geometry.area == 100
    assert f.geometry.is_area
    assert [(i.code, i.path) for i in doc.issues] == [("feature-skipped", "/layers/0/features/1/geometry")]
    out = json.loads(doc.to_json())
    assert out["wsiAnnotations"]["version"] == "1.0"
    assert out["wsiAnnotations"]["writer"]["name"] == "wsiannotations"


def test_geojson_goes_in_one_layer_named_after_the_file(tmp_path):
    p = tmp_path / "slide.geojson"
    p.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": SQUARE, "properties": {}}]}))
    doc = wa.Document.read(p)
    assert len(doc.layers) == 1
    assert json.loads(doc.to_json())["layers"][0]["name"] == "slide.geojson"


def test_errors():
    with pytest.raises(wa.WsiAnnotationsError, match="not JSON") as e:
        wa.Document.from_json("{")
    assert e.value.kind == "parse error"
    v2 = '{"wsiAnnotations":{"version":"2.0"},"layers":[]}'
    with pytest.raises(wa.WsiAnnotationsError) as e:
        wa.Document.from_json(v2)
    assert e.value.kind == "unsupported version"
    assert [i.code for i in wa.Document.from_json(v2, best_effort=True).issues] == ["newer-version"]


def test_union():
    u = wa.union([SQUARE, json.dumps(SHIFTED)])
    assert u.area == 175
    assert u.type == "Polygon"
    assert wa.union([]).area == 0
    with pytest.raises(wa.WsiAnnotationsError) as e:
        wa.union([SQUARE, {"type": "Point", "coordinates": [1, 2]}])
    assert e.value.kind == "geometry error"


def test_round_trip_to_a_file(tmp_path):
    doc = wa.Document.from_json(json.dumps({"layers": [{"id": "l", "features": [
        {"type": "Feature", "id": "a", "geometry": SQUARE, "properties": {"keep": {"me": [1, None]}}}]}]}))
    p = tmp_path / "out.json"
    doc.write(p)
    again = wa.Document.read(p)
    assert again.layers[0].features[0].properties == {"keep": {"me": [1, None]}}


SLIDEVIEWER = (Path(__file__).resolve().parents[2] / "corpus" / "formats" / "3dhistech"
               / "CMU-3.one-of-each.slideviewer")


def test_slideviewer_from_a_folder_an_mrxs_and_memory(tmp_path):
    folder = wa.Document.read(SLIDEVIEWER)
    assert folder.format == "slideviewer"
    assert [len(layer) for layer in folder.layers] == [16, 7, 63]
    assert [i.code for i in folder.issues] == ["no-area"]  # Annotation 10, a rectangle drawn flat

    # A slide's .mrxs file names the data folder beside it.
    (tmp_path / "slide.mrxs").write_bytes(b"")
    shutil.copytree(SLIDEVIEWER, tmp_path / "slide")
    assert wa.Document.read(tmp_path / "slide.mrxs").to_json() == folder.to_json()

    # In memory: Slidedat.ini and Index.dat say which data files to load.
    ini, index = (SLIDEVIEWER / "Slidedat.ini").read_bytes(), (SLIDEVIEWER / "Index.dat").read_bytes()
    names = wa.slideviewer_data_files(ini, index)
    assert names == ["Data0023.dat", "Data0025.dat", "Data0026.dat", "Data0027.dat", "Data0028.dat"]
    files = {"slidedat.INI": ini, "Index.dat": index, **{n: (SLIDEVIEWER / n).read_bytes() for n in names}}
    assert wa.Document.from_slideviewer(files).to_json() == folder.to_json()

    # A data file missing is a file error, not a parse error.
    (tmp_path / "slide" / "Data0027.dat").unlink()
    with pytest.raises(wa.WsiAnnotationsError) as e:
        wa.Document.read(tmp_path / "slide")
    assert e.value.kind == "file error"
    del files["Data0027.dat"]
    with pytest.raises(wa.WsiAnnotationsError) as e:
        wa.Document.from_slideviewer(files)
    assert e.value.kind == "file error"


def test_buffers_are_copied_whole():
    """The library's buffers are copied by their size_t length, not through ctypes.string_at,
    whose C int length fails past 2 GiB (IDC's 2024 Connectathon ellipses write 2.5 GiB of
    JSON): every byte, NULs included, and nothing for an empty one."""
    import ctypes
    from wsiannotations import _capi

    data = b"ab\x00cd\xff" * 1000
    buf = ctypes.create_string_buffer(data, len(data))
    assert _capi.copy_out(ctypes.addressof(buf), len(data)) == data
    assert _capi.copy_out(ctypes.addressof(buf), 0) == b""


def test_strings_are_decoded_where_they_are():
    """take_string decodes the library's buffer in place (not through bytes) and frees it:
    UTF-8 whole, NULs included; nothing for an empty one."""
    from wsiannotations import _capi

    doc = wa.Document.from_data(json.dumps({"layers": [{"id": "l", "name": "Tümor \U0001f600 café",
                                                       "features": []}]}).encode(), name="doc.json")
    text = doc.to_json()
    assert "Tümor \U0001f600 café" in text
    assert json.loads(text)["layers"][0]["name"] == "Tümor \U0001f600 café"
    assert _capi.take_string(None, 0) == ""
