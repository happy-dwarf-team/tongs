#include "image_scale.hpp"

#include <cmath>
#include <cstddef>

namespace tongs {
namespace {

// The pixels of one side that each new pixel covers: `first[o]` is the first of them, and its
// weights (their shares of the new pixel, 1 in sum) start at `weight[start[o]]`.
struct Spans {
    std::vector<int> first;
    std::vector<int> start;  // one more entry than new pixels: where the last weights end
    std::vector<float> weight;
};

Spans MakeSpans(int in, int out) {
    Spans s;
    s.first.reserve(static_cast<std::size_t>(out));
    s.start.reserve(static_cast<std::size_t>(out) + 1);
    const double step = static_cast<double>(in) / out;  // >= 1: pixels of the picture per new pixel
    for (int o = 0; o < out; ++o) {
        const double low = o * step;
        const double high = o == out - 1 ? in : (o + 1) * step;
        int from = static_cast<int>(std::floor(low));
        int to = static_cast<int>(std::ceil(high));  // one past the last
        if (from >= in) from = in - 1;
        if (to > in) to = in;
        if (to <= from) to = from + 1;
        s.first.push_back(from);
        s.start.push_back(static_cast<int>(s.weight.size()));
        for (int i = from; i < to; ++i) {
            const double inside = std::fmin(high, i + 1.0) - std::fmax(low, static_cast<double>(i));
            s.weight.push_back(static_cast<float>((inside > 0 ? inside : 0) / (high - low)));
        }
    }
    s.start.push_back(static_cast<int>(s.weight.size()));
    return s;
}

}  // namespace

std::vector<std::uint8_t> ShrinkPixels(const std::vector<std::uint8_t>& pixels, int width, int height, int out_width,
                                       int out_height) {
    if (width < 1 || height < 1 || out_width < 1 || out_height < 1 || out_width > width || out_height > height ||
        pixels.size() < static_cast<std::size_t>(width) * height * 4) {
        return {};
    }
    if (out_width == width && out_height == height) return pixels;
    const Spans columns = MakeSpans(width, out_width);
    const Spans rows = MakeSpans(height, out_height);
    const std::size_t row_values = static_cast<std::size_t>(out_width) * 4;
    std::vector<std::uint8_t> out(row_values * out_height);
    // One row of the picture shrunk along its width. Neighbouring new rows share the row on
    // their border, so the last one is kept.
    std::vector<float> narrow(row_values);
    int narrow_row = -1;
    const auto shrink_row = [&](int y) {
        if (y == narrow_row) return;
        narrow_row = y;
        const std::uint8_t* row = pixels.data() + static_cast<std::size_t>(y) * width * 4;
        for (int o = 0; o < out_width; ++o) {
            float sum[4] = {0, 0, 0, 0};
            const std::uint8_t* p = row + static_cast<std::size_t>(columns.first[o]) * 4;
            for (int w = columns.start[o]; w < columns.start[o + 1]; ++w, p += 4) {
                const float weight = columns.weight[w];
                sum[0] += weight * p[0];
                sum[1] += weight * p[1];
                sum[2] += weight * p[2];
                sum[3] += weight * p[3];
            }
            float* to = narrow.data() + static_cast<std::size_t>(o) * 4;
            to[0] = sum[0];
            to[1] = sum[1];
            to[2] = sum[2];
            to[3] = sum[3];
        }
    };
    std::vector<float> total(row_values);
    for (int o = 0; o < out_height; ++o) {
        total.assign(row_values, 0.0f);
        int y = rows.first[o];
        for (int w = rows.start[o]; w < rows.start[o + 1]; ++w, ++y) {
            shrink_row(y);
            const float weight = rows.weight[w];
            for (std::size_t i = 0; i < row_values; ++i) total[i] += weight * narrow[i];
        }
        std::uint8_t* to = out.data() + static_cast<std::size_t>(o) * row_values;
        for (std::size_t i = 0; i < row_values; ++i) {
            const float value = total[i] + 0.5f;
            to[i] = value >= 255.0f ? 255 : static_cast<std::uint8_t>(value);
        }
    }
    return out;
}

}  // namespace tongs
