#pragma once

#include <cstdint>
#include <vector>

namespace tongs {

// Shrinks a top-down picture of 4 bytes per pixel (`pixels` holds width * height of them) to
// out_width x out_height, each from 1 up to the picture's own side. Every new pixel is the
// average of the part of the picture it covers, with a pixel on the edge of that part counted
// by the share that lies inside (a box filter): interface text stays readable at half size,
// where taking every second pixel would break its strokes. The four channels are averaged
// alike, so the order of the colours does not matter. The same size gives a copy.
std::vector<std::uint8_t> ShrinkPixels(const std::vector<std::uint8_t>& pixels, int width, int height, int out_width,
                                       int out_height);

}  // namespace tongs
