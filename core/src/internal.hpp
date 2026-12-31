// Helpers the readers (formats.cpp) and writers (writers.cpp) share. Not public API.
#pragma once

#include <optional>
#include <string>

#include "wsiannotations/document.hpp"

namespace wsiannotations::detail {

// strtod and snprintf's "%.*g" in the C locale, whatever locale the process has set: an
// app may set one from the environment (Qt does, on Linux and macOS), and in a
// comma-decimal locale the C library writes 20.5 as "20,5" and reads "20.5" as 20. There's
// no strtof: Windows' msvcrt.dll has no _strtof_l, and only recent MinGW runtimes make one
// up, so a float is read as float(cStrtod(...)) (see dicom.cpp).
double cStrtod(const char* s, char** end);
std::string cFormatG(double v, int precision);

// <cctype>'s tests and case changes for ASCII alone, as in the C locale: in a single-byte
// locale such as ISO 8859-1, <cctype> also takes bytes from 0x80 (0xA0 as a space, 0xC3
// lowered to 0xE3), which are pieces of UTF-8 characters here.
inline bool asciiSpace(unsigned char c) { return c == ' ' || (c >= '\t' && c <= '\r'); }
inline bool asciiAlpha(unsigned char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }
inline bool asciiAlnum(unsigned char c) { return asciiAlpha(c) || (c >= '0' && c <= '9'); }
inline char asciiLower(unsigned char c) { return char(c >= 'A' && c <= 'Z' ? c + ('a' - 'A') : c); }
inline char asciiUpper(unsigned char c) { return char(c >= 'a' && c <= 'z' ? c - ('a' - 'A') : c); }

// The model's ellipse (model.md, "Shape hints"): 128 segments from east, clockwise on screen
// (y down), scaled so the polygon's area is the true ellipse's, closed.
geometry::Ring ellipseRing(double cx, double cy, double rx, double ry);

// The axis-aligned ellipse hint (shape "ellipse", no angle) fits the geometry: one closed
// ring of 129 positions, positions 0 and 32 the bounding box's east and south points
// (model.md, "Shape hints"). Writers act on the hint only when it fits.
bool axisEllipse(const Geometry& g);

// The radius hint fits the geometry: one closed ring of 129 positions (or 33, older circles),
// every one the same distance from the bounding box's center (model.md, "Shape hints").
bool roundCircle(const Geometry& g);

// A turned ellipse, rectangle or square whose angle hint (1.1) fits the geometry:
// `angle` degrees, from +x toward +y; u = (cos, sin) of it, v = (-sin, cos). An ellipse's a
// and b are its true semi-axes along u and v (its ring lies ellipseScale outside them); a
// rectangle's are its full sides along u (positions 0 to 1) and v.
struct TurnedShape {
    enum Kind { Ellipse, Rectangle, Square } kind;
    geometry::Point center;
    double a, b, angle;
};
// The shape's `shape` hint ("ellipse", "square" or none, for a rectangle) and its angle; a
// value when the angle isn't 0 and fits, model.md's rule.
std::optional<TurnedShape> turnedShape(const Geometry& g, const std::string& shape, double angle);

// A DICOM ELLIPSE (its major axis's ends, then its minor's) as the model's ring: axis-aligned
// within 1e-6 of its size (angle 0), else turned to the major axis, angle in -90 to 90. The
// reader makes it, and the writer makes it again to tell whether a ring still fits the
// points the reader kept.
struct DicomEllipse {
    geometry::Ring ring;
    double angle;
};
DicomEllipse dicomEllipse(const geometry::Point (&p)[4]);

// The angle hint written for a shape turned `radians`: degrees, wrapped to -180..180, with
// the noise of the conversion rounded off; 0 for no hint.
double angleDegrees(double radians);

// A ring turned by `rotation` radians about (cx, cy), as large_image turns them (in pixel
// coordinates, y down: positive turns +x toward +y).
geometry::Ring rotated(geometry::Ring r, double cx, double cy, double rotation);

// large_image's color strings (#rgb, #rgba, #rrggbb, #rrggbbaa, rgb(), rgba()); alpha 1 when
// the form has none. False for anything else.
bool dsaColor(const std::string& s, Rgb* rgb, double* alpha);

// The shortest text that reads back as v, as std::to_chars(v) writes it (the plain overload:
// fixed or scientific, whichever is shorter, fixed on a tie) and as
// std::to_chars(v, chars_format::fixed) does (`plainDecimal`: never an exponent).
// Independent of the locale, and of std::to_chars for doubles, which macOS's libc++ has only
// from 13.3 (pip can't tell 13.3 from 13.0, so the wheels mustn't need it).
std::string shortestNumber(double v);
std::string plainDecimal(double v);

// The shortest decimal that reads back as x, as a double (20.4 for 20.3999996f): the nearest
// of those, and on an exact tie the even one. By yyjson, not printf: msvcrt.dll's printf (old
// MinGW runtimes) rounds exact ties away from zero.
double shortestFloat(float x);
// Its text appended ("20.4", "20"), for a caller that writes it, without reading it back; and
// a double's shortest text the same way (yyjson's, the same on every runtime: much quicker
// than shortestNumber, for numbers written by the million).
void appendShortestFloat(std::string* out, float x);
void appendShortest(std::string* out, double x);

// A polygon with holes as one open ring, each hole joined to the outline by a cut walked in
// and back out (COCO's polygons have no holes). Fills the same under even-odd and nonzero.
geometry::Ring keyhole(const geometry::Polygon& poly);

}  // namespace wsiannotations::detail
