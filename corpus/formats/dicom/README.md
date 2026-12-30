# DICOM Microscopy Bulk Simple Annotations

DICOM Supplement 222 (Microscopy Bulk Simple Annotations Storage, modality `ANN`), now in
PS3.3 A.87 and C.37. All but `sm_image.implicit-vr.dcm` are explicit VR little endian;
none is compressed. Each has `<…>.expected.json`, made by
`python tools/reference_reader.py` (with pydicom); rules in
[formats.md](../../../formats.md#dicom-microscopy-bulk-simple-annotations).

| File | From | What's in it |
|------|------|--------------|
| `sm_image.highdicom-points.dcm` | highdicom's test files (`data/test_files/sm_annotations.dcm`), made by highdicom 0.20.0 | One group, `POINT`, 2 nuclei, coordinates as doubles (`OD`), an area per point. Synthetic patient (`Test^Patient`). Refers to highdicom's `sm_image.dcm`. |
| `TCGA-AA-3712-01Z-00-DX1.nuclei.dcm` | IDC, Pan-Cancer-Nuclei-Seg-DICOM (TCGA-COAD), converted by IDC | One group, `POLYGON`, 235 automatically detected nuclei, with an index list (`OL`), floats (`OF`), an algorithm and an area per nucleus. Undefined-length sequences. |
| `SCC_04_1.regions.dcm` | IDC, CATCH (canine cutaneous tumors), converted by IDC from the original annotations | Four groups of hand-drawn `POLYGON` regions (epidermis, dermis, SCC, inflammation/necrosis), colors as CIELab. Undefined-length sequences. |
| `70EFDF2EC9B086079795C442636B55FB_1_bm.cell-boxes.dcm` | IDC, BoneMarrowWSI-PediatricLeukemia (Erlangen and Fraunhofer MEVIS) | 37 groups of hand-drawn `RECTANGLE` cell boxes, each group a cell type with a coded type and a CIELab color, with cell and region identifiers per box. |
| `sm_image.every-graphic-type.dcm` | Ours: `python tools/make_dicom_samples.py` (pydicom) | Synthetic: lines (doubles, a measurement for one of two), ellipses (across, down, turned), a square, a rectangle and a turned square, points with no color and two elements no standard defines yet (as Supplement 255's will be), polygons (one of 2 points). |
| `sm_image.implicit-vr.dcm` | Ours, the same script | The same in implicit VR little endian, without the undefined elements. |
| `VE0CFA900015D5.alovas-point-index.dcm` | 2025 WG-26 Pathology Connectathon, made by NCKU SmileLAB's ALOVAS 1 on a Grundium slide | Two groups of hand-drawn `POLYGON` regions (tumor, normal), floats. The tumor group's index list counts points, not values (read as points, reported). |
| `19238769999177_20250225_081446.hologic-cytology-points.dcm` | 2025 WG-26 Pathology Connectathon, made by Hologic's Genius Digital Imager v1.2.0.14 | One group, `POINT`, 60 objects of interest on a Papanicolaou smear, coded as cytology. |
| `Slide-A-2.3dhistech-ruler.dcm` | 2025 WG-26 Pathology Connectathon, made by 3DHISTECH software (2.8.0.233020) | A ruler (`POLYLINE`, its length as a measurement, its label `1407.1 µm` in UTF-8) and two `POLYGON` regions, each its own group. |

Names are `<slide>.<case>.dcm`, the slide being the container (slide) identifier of the
image the file refers to. The research identifiers in the files (TCGA barcodes, CATCH and
BoneMarrowWSI IDs) are public, de-identified ones and are kept as they are; so are the
Connectathon files' test patients (`25SP_…`), made up for the event.

The slides are DICOM WSI, in IDC or in the Connectathon's set (none yet in `slides.json`),
so these are read without slide geometry for now; coordinates are level-0 pixels of the
slide's total pixel matrix (`PixelOriginInterpretation` `VOLUME`).

**The 2025 Connectathon:** its objects are on NEMA's FTP server
(`ftp://medical.nema.org/MEDICAL/Dicom/DataSets/WG26/WG26Connectathon2025_SP/`) under
CC BY 4.0. Its 35 `ANN` objects, from 5 writers (Visiopharm, ALOVAS, Gestalt, Hologic,
3DHISTECH), all read; these three are kept for what the others here don't already cover.
Gestalt's AI segmentations (2,600 to 3,200 cells each) read too, but their expected JSON
would be 10 MB or more each.

Sources, terms and changes: [../../SOURCES.md](../../SOURCES.md).
