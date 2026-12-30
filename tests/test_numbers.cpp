// Numbers in the C locale (internal.hpp, c_locale.cpp).
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>

#include "doctest.h"
#include "internal.hpp"

using namespace wsiannotations;

// dicom.cpp reads a float's shortest text (6 to 9 digits) as float(cStrtod(...)), there being
// no strtof in the C locale on every Windows runtime. Going through double could in principle
// round differently from strtof, so check it doesn't, on floats across the range.
TEST_CASE("a short decimal read as a double and narrowed is the float strtof reads") {
    std::mt19937 rng(20261224);
    int checked = 0;
    for (int i = 0; i < 200000; ++i) {
        uint32_t bits = rng();
        float x;
        std::memcpy(&x, &bits, 4);
        if (!std::isfinite(x)) continue;
        for (int p = 6; p <= 9; ++p) {
            const std::string text = detail::cFormatG(double(x), p);
            REQUIRE(!text.empty());
            const float viaDouble = float(detail::cStrtod(text.c_str(), nullptr));
            const float direct = std::strtof(text.c_str(), nullptr);  // the test runs in "C"
            if (std::memcmp(&viaDouble, &direct, 4) != 0) {
                FAIL_CHECK(text << ": " << viaDouble << " through double, " << direct << " by strtof");
            }
            ++checked;
        }
    }
    CHECK(checked > 700000);
    // Halfway between two floats, exactly: both read it ties-to-even.
    CHECK(float(detail::cStrtod("16777217", nullptr)) == 16777216.0f);
    CHECK(float(detail::cStrtod("20.4", nullptr)) == 20.4f);
}

// DICOM floats are read as their shortest decimal (dicom.cpp), the same on every runtime.
TEST_CASE("a float's shortest decimal reads back, the nearest, ties to even") {
    CHECK(detail::shortestFloat(20.4f) == 20.4);
    CHECK(detail::shortestFloat(0.1f) == 0.1);
    CHECK(detail::shortestFloat(16777216.0f) == 16777216.0);
    // Exactly halfway between 2575.5312 and 2575.5313, both of which read back as it.
    // msvcrt.dll's printf("%.8g") gives 2575.5313.
    CHECK(detail::shortestFloat(2575.53125f) == 2575.5312);
    CHECK(detail::shortestFloat(1234.5625f) == 1234.5625);
    std::mt19937 rng(20261230);
    for (int i = 0; i < 200000; ++i) {
        uint32_t bits = rng();
        float x;
        std::memcpy(&x, &bits, 4);
        if (!std::isfinite(x)) continue;
        const double d = detail::shortestFloat(x);
        if (float(d) != x) FAIL_CHECK(bits << ": " << d << " doesn't read back");
    }
}
