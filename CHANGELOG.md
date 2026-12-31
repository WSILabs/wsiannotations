# Changelog

The library, the C API, the Python package and the browser build share one version. The
canonical model's spec version (`wsiAnnotations.version` in documents, `spec_version` in
Python) is separate: several library versions read the same spec.

## 0.1.9 (2026-12-31)

**Writers use the radius hint only while the ring is round.** Like the ellipse and `angle`
hints, a `radius` whose ring is no longer a round 129-position ring (or 33, older circles) is
ignored, and the shape written as the polygon it is. Before, any `radius` was taken as a
circle: Aperio wrote it as an ellipse in the ring's box, HistomicsTK as a circle of the
hint's radius.

## 0.1.8 (2026-12-30)

**Spec 1.1: the `angle` hint.** A turned ellipse, rectangle or square keeps its polygon,
as in 1.0, and says how far it's turned (`angle`, degrees, clockwise on screen), so
editors keep it the shape it is and HistomicsTK and DICOM can get their turned shapes back
(model.md, "Shape hints"). A 1.0 reader keeps the key and draws the ring as before.
`schema/wsiannotations-1.1.schema.json` is the 1.1 schema, and `validate.py` checks that an
angle fits its ring.

**The library writes 1.1, and knows the hint.** Documents are written as version 1.1
(`spec_version` is `"1.1"`; a file without a version block still reads as 1.0). Readers
repair an angle outside -180 to 180 by whole turns and leave out one of no turn.
HistomicsTK's turned ellipses, rectangles and squares read with the hint (their rotation in
degrees) and are written turned from it, wherever they came from. Formats with no turned
shapes (Aperio, NDPA, ASAP) write them as polygons and report it.

**DICOM: turned ellipses and rectangles, and ellipses written back as they were.** A turned
`ELLIPSE` reads with the ellipse and `angle` hints (it had none), a turned `RECTANGLE` with
the `angle` hint, and both are written turned from the hint. An `ELLIPSE`'s 4 points are kept
as `dicom.points` and written back while the ring is still the one read from them: IDC's 2024
Connectathon ellipses, whose axes are 1e-4 px off perpendicular, now rewrite byte for byte,
as floats (TCGA-AF-2687: 11.5 MiB, as the source, where the rewrite was 21.8 MiB of doubles;
TCGA-AF-2690's 1.15 million too), directly and through canonical JSON. The kept points add
about 2% to such a file's JSON, and 0.7 s to reading its 335,628 ellipses (about 4 s).

**Writers use a shape hint only where it fits.** An ellipse hint on a ring that isn't the
model's axis-aligned ellipse (a turned one, or one edited since) was written to Aperio,
NDPA, HistomicsTK and DICOM as the ellipse in the ring's bounding box; it's now written as
the polygon it is, as model.md says readers treat a hint that doesn't fit.

## 0.1.7 (2026-12-30)

**DICOM: index lists that count points are read.** In a group of several polylines or
polygons, the index list gives where each one's coordinates start, counted in values (x and
y each one). ALOVAS (NCKU SmileLAB) counts points instead, and its multi-polygon groups were
skipped as having a bad index. A list that's bad as values but fits exactly as points is now
read as points, with an `index-unit` warning. All 35 annotation objects of the 2025 WG-26
Pathology Connectathon now read, and three of them are in the corpus.

**Python and Go: documents whose output passes 2 GiB.** Both bindings copied the library's
buffers with a function whose length is a C `int` (`ctypes.string_at`, `C.GoBytes`), so
`to_json` on a document of more than 2 GiB of JSON failed in Python and panicked in
Go. IDC's ellipses for one 2024 Connectathon slide, about 500,000 of them, write 2.5 GiB. Both
now copy by the full `size_t` length.

**Numbers the same on every Windows runtime.** A DICOM float coordinate is read as its
shortest decimal (20.4, not 20.3999996). On Windows that came from `printf`, and MinGW
builds on msvcrt.dll (winlibs, MSYS2's mingw64) round an exact tie away from zero where
every other runtime rounds it to even: 2575.53125 read as 2575.5313, not 2575.5312. It now
comes from yyjson, the same everywhere; on a tie, the even one. The last two numbers written
with `printf` are moved off it too: HistomicsTK's `rgba(...)` fill opacity, to a millionth
(0.5078125 is 0.507813 everywhere), and the numbers readers put in properties and messages,
now the shortest text (a DSA opacity of 0.1 is `0.1`, not `0.10000000000000001`).

**Large DICOM files read 1.7 to 2.6 times as fast.** IDC's annotations for one 2024
Connectathon slide: 508,000 ellipses in 5.1 s, not 13.2 s, and 335,000 points in 1.9 s, not
3.2 s (Windows, release build). An ellipse's 128 directions are worked out once, not for each
ellipse; rings are moved into their geometry, not copied twice; a float's shortest decimal is
read back by yyjson, not `strtod` with its locale switch; numbers' digits are found once.
The same numbers as before, to the bit.

**DICOM written from DICOM keeps its floats.** The writer used 32-bit floats only for
coordinates that were exactly floats, but the reader reads a float as its shortest decimal
(20.4), which as a double isn't one: a file read from floats was written back as doubles, at
twice the size. Those decimals, and an ellipse's axes worked back from its ring (within
1e-12), now count as floats and are written as the floats they came from. IDC's 335,628
points for one Connectathon slide write back at 3.8 MiB, not 6.4, and its rectangles at
11.5 MiB, the original's size, not 21.8.

**Canonical JSON is written faster, with less memory.** Compact JSON was built as a yyjson
tree first, a node for every coordinate, and then copied four times on its way out: into a
`std::string`, into the C API's buffer, into Python's `bytes` and into its `str`. It's now
written as it goes, the same bytes (pretty JSON is still built as a tree), handed over by
the C API as written, and decoded by Python where it lies. IDC's 335,628 points for one
Connectathon slide: `to_json` in 0.39 s, not 0.64 (Windows, release build), and 2 to 2.8
times as fast on Linux. Its 508,000 ellipses, 2.5 GiB of JSON: 18.6 s, not 23.2, and two
fewer copies of 2.5 GiB in memory; most of what's left is writing 131 million 17-digit
numbers.

## 0.1.6 (2026-12-26)

**Geometry: no more slivers crossing themselves** (#83). Where an offset or a boolean leaves a
sliver thinner than Clipper2's grid (1/256 px), Clipper2 rounds the points where its edges
cross, and the sliver can come out crossing itself, which isn't valid. Such a ring is now
split where it crosses and united again on its own, keeping what it encloses the way it turns.

**Validity is quick on large shapes** (#82). Checking a ring took time growing with the square
of its points: a 50,000-point circle took about 6 s, a square with 8,400 points to a side about
10 s, and a 50,000-point outline with 2,000 holes about 2.5 s. They now take about 25, 15 and
50 ms.

## 0.1.5 (2026-12-25)

**The schema is `schema/wsiannotations-1.0.schema.json`**, with `$id`
`https://raw.githubusercontent.com/WSILabs/wsiannotations/master/schema/wsiannotations-1.0.schema.json`
and the old name gone from its title: it was `wsi-annotations-1.0.schema.json`, named before the
project became `wsiannotations`. The schema itself is unchanged, and still spec 1.0.
Schemas are named `wsiannotations-<major>.<minor>.schema.json` from now on.

**Geometry: holes are where the fill changes** (#78). An offset or buffer could return a
hole where Clipper2 fills the area: a sliver, a few 1/256 px grid units across, that
Clipper2's result tree puts at a hole's level while it turns the way outlines do. A ring's
role is now decided by winding, so such a sliver is no hole.

**Geometry: faster on large rings** (#79). On a shape with a 50,000-point outline and 2,000
holes, unite and difference take about 48 ms, down from 100 and 105, and offset about 150,
down from 240. Most of the time went to finding where rings touch themselves, which is now
done by sorting edges into cells. The results are the same.

## 0.1.4 (2026-12-24)

**Groups as classes** (formats.md, "Groups as classes"). Aperio and HALO layers and ASAP
groups are sometimes what a feature is ("Tumor") and sometimes how the work was organized
("Region set 2"). A read option, `groupsAsClasses` (C: `WSIANNOTATIONS_READ_GROUPS_AS_CLASSES`;
Python: `groups_as_classes=True`; Go: `ReadOptions.GroupsAsClasses`), makes each named group
a class of its name as well as a layer, and gives the class to its features that have none.
The classes have no color, so features look as before. Without the option, files read as
before.

**Decimals in DICOM text on older C runtimes.** The library no longer needs `_strtof_l`,
which older MinGW runtimes (msvcrt) lack, so the Go package now links statically with
them; DICOM's float text is read like every other number.

## 0.1.3 (2026-12-24)

**The project is `wsiannotations`**, as its packages already were: the repository is
`WSILabs/wsiannotations` (the old URLs redirect), and the Python reference moved to
https://wsilabs.github.io/wsiannotations/.
- **The Go module is `github.com/wsilabs/wsiannotations`** from this version. 0.1.2's
  `github.com/wsilabs/wsi-annotations` stays at 0.1.2: change the import path and
  require `github.com/wsilabs/wsiannotations v0.1.3`.
- **What the library writes into files** says `wsiannotations`: DICOM's Manufacturer's
  Model Name, content description and local coding scheme's name, and COCO's
  description.
- **Spec 1.0's schema** keeps its file name and `$id`
  (`wsi-annotations-1.0.schema.json`).

## 0.1.2 (2026-12-24)

**Go bindings** (#65; [docs/go.md](docs/go.md)). The package `wsiannotations` in `go/`,
of the module `github.com/wsilabs/wsi-annotations` (tagged with the library's versions):
cgo compiles the library from the module's sources, so a Go project needs only a C++
compiler (gcc, Apple clang, or MinGW gcc on Windows). It reads any format, with its issues;
walks layers and features (id, properties, class, geometry); writes canonical JSON and the
formats the library writes; makes geometry from and to GeoJSON, WKT and WKB; and has union,
difference, intersection, offset, buffer, simplify, make-valid, clipping to a rectangle,
area, length, bounds, validity, distance and the predicates. Tested on the corpus in CI on
Linux, macOS and Windows.

## 0.1.1 (2026-12-23)

**macOS wheels for macOS 11 and later.** 0.1.0's macOS wheels were labeled for macOS 13.0
but needed 13.3 (for `std::to_chars` on doubles), so on 13.0 to 13.2 pip installed a wheel
whose library couldn't load. The library now formats numbers itself, the same text as
before, and the wheels are built for macOS 11.

**DICOM checked by dciodvfy.** Every corpus sample written as DICOM now passes the
standard's validator (dicom3tools), in CI, but for one false positive of dciodvfy's and what
written-back files keep of their inputs. Fixed on the way:
- `AnnotationAppliesToAllZPlanes` is no longer written: the standard has it only for 3D
  coordinates, and ours are 2D.
- The slide's specimen (its Specimen module) and `Laterality` are copied into the
  annotations, so they name the same specimen and readers can tell whether a laterality
  applies. The reader keeps them whole as `dicom.specimen`, in DICOM's JSON model, so a
  DICOM file written back keeps its specimen too.
- `CodingSchemeIdentificationSequence` names the local scheme `99WSIANN` when it's used.

**Independent of the process's locale.** In an app that sets a locale with a decimal comma,
as Qt apps do from the environment on Linux and macOS, 0.1.0 formatted some numbers as
`20,5`: reading DICOM, HistomicsTK and SlideViewer files failed ("not JSON", from the JSON
it builds of what it keeps) and some written files had them. It also read XML coordinates
such as `20.5` as 20 (Aperio, ASAP). In a single-byte locale such as ISO 8859-1 it could also change bytes of
UTF-8 names when lowering or trimming them. Numbers and characters are now handled as in
the C locale whatever the process's, and the corpus is run in a German locale in CI too.

**Numbers in XML read whole** (formats.md, "Numbers"). The XML and INI readers took what
came before the first character that couldn't be part of a number, so `1234,5`, as an app
might write it in a German locale, was read as 1234 without a word. A decimal comma is now
read as a point and reported (`decimal-comma`); any other value that isn't wholly a number
is left out and reported (`not-a-number`).

## 0.1.0 (2026-12-14)

The first release, under the PolyForm Noncommercial License 1.0.0: free for noncommercial
use, with commercial licenses from Toby C. Cornish. Before the release the
repository was public under GPL-3.0-or-later, up to commit `d230e60`.

**Model.** One canonical model: GeoJSON features in level-0 pixels, an open property bag,
layers and a class list, with a JSON Schema (`schema/`). A class is what a feature is,
with optional codes (DICOM's category, type and modifiers, and their equivalents in other
schemes); a layer is how features are organized, with optional provenance (creator,
method, algorithm). Every color is `#rrggbb`. Holes are interior rings; shape hints
(rectangle, ellipse, spline), arrows and their heads, and measures are properties. Spec
version 1.0.

**Reading.** Canonical JSON; plain and QuPath GeoJSON (0.3 and 0.7 spellings, metadata
descriptions and arrowheads, repeated keys); Aperio ImageScope XML; Hamamatsu NDPA (with
the slide's geometry); HALO XML; ASAP XML; HistomicsTK / DSA JSON; BioImagene / VENTANA
XML; DICOM bulk annotations (Sup 222); 3DHISTECH SlideViewer's annotations, from an MRXS
slide's own files (its .mrxs file, its data folder, or the files in memory), and
SlideMaster's XML export. The format is detected from the content, and what a reader
can't take is reported as issues, not dropped silently.

**Writing.** Canonical JSON; plain GeoJSON (with each feature's layer) and QuPath GeoJSON;
Aperio XML; NDPA; ASAP XML; HistomicsTK JSON; DICOM bulk annotations, on the slide's own
DICOM file. Every writer draws a feature in its own color, else its class's, else its
layer's, as far as the format can show it, and reports what the format can't hold.

**Machine learning.** COCO JSON (whole slide or tiles, holes kept) and label or instance
masks, as arrays or PNG.

**Geometry.** On Clipper2 3.0.0 (PolyClipping, which continues it now that the original
repository is archived), in pixels or µm: booleans, offset and buffer, simplify, split
along lines, make valid, fill holes and remove small pieces, convex and concave hulls,
predicates and `select` over many items, distance and nearest points, bounds and clipping,
centroid and a point inside, Feret and minimum-width measures, IoU, Dice and the
Hausdorff distance, affine transforms. [operations.md](operations.md) has every shapely
function and what the library does with it.

**Interchange.** GeoJSON, WKB and WKT in and out; ragged arrays (shapely's
`to_ragged_array`), including a document's features at once; shapely geometries accepted
everywhere in Python.

**Targets.** `libwsiannotations` (the C API, `wsiannotations.h`); the Python package
`wsiannotations` (ctypes, one wheel per platform for every Python 3.9+: Linux x86_64 and
aarch64, macOS 13.3+ arm64 and x86_64, Windows x86_64); `@wsilabs/wsiannotations-geometry`,
the geometry as WebAssembly for browsers and Node 18+.

**Documentation.** A guide to the Python package (`docs/python.md`), whose examples run as
tests, a docstring on every public name, and the API reference generated from them
(https://wsilabs.github.io/wsi-annotations/).

**Tested** against the conformance corpus (`corpus/`: files from each vendor's viewer,
their expected reading, and a reference reader), under ASan and UBSan, and with every
reader fuzzed.
