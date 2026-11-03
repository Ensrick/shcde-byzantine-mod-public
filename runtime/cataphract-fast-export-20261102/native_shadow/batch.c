/* Exact Pillow12.3.0 L-mode polygon engine, batched behind a plain C ABI.
 * No Pillow/Python pointers or private binary offsets cross this boundary.
 * See LICENSE.Pillow and UPSTREAM.json for the unchanged engine excerpts.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

typedef uint8_t UINT8;
typedef struct { int xsize, ysize, mode; UINT8 **image8; } ImageL;
typedef ImageL *Imaging;
/* Only L,fill255,no-mask is exposed. I16/RGBA dispatch cannot be selected. */
#define isModeI16(mode) 0
#define IMAGING_MODE_I_16B 0
#define hline32rgba ((hline_handler)0)
/* Preserve upstream's intentional conversions and unused eofill parameter.
 * These two warning exemptions apply only to the unchanged licensed excerpt. */
#pragma warning(push)
#pragma warning(disable: 4244 4100)
#include "pillow_polygon.inc"
#pragma warning(pop)

static int covered_bbox(Imaging im, const int32_t *xy) {
    int xmin = xy[0], xmax = xy[0], ymin = xy[1], ymax = xy[1];
    int corner, x, y;
    for (corner = 0; corner < 3; corner++) {
        int px = xy[corner * 2], py = xy[corner * 2 + 1];
        /* Original projection guarantees native vertices inside the canvas.
         * Outside/extreme input must retain the original engine's clipping
         * and float-cancellation behavior, which can exceed vertex bounds. */
        if (px < 0 || py < 0 || px >= im->xsize || py >= im->ysize) return 0;
        if (px < xmin) xmin = px;
        if (px > xmax) xmax = px;
        if (py < ymin) ymin = py;
        if (py > ymax) ymax = py;
    }
    for (y = ymin; y <= ymax; y++) {
        const UINT8 *row = im->image8[y];
        for (x = xmin; x <= xmax; x++) {
            if (row[x] != 255) return 0;
        }
    }
    return 1;
}

static int fill_triangle(Imaging im, const int32_t *xy) {
    /* ImagingDrawPolygon's filled edge setup, count=3, stack-owned edges.
     * Stack storage changes allocation only; every edge/merge rule is retained.
     */
    Edge e[3];
    int i, n, x0, y0, x1, y1;
    for (i = n = 0; i < 2; i++) {
        x0 = xy[i * 2]; y0 = xy[i * 2 + 1];
        x1 = xy[i * 2 + 2]; y1 = xy[i * 2 + 3];
        if (y0 == y1 && i != 0 && y0 == xy[i * 2 - 1]) {
            Edge *last_e = &e[n - 1];
            if (x1 > x0 && x0 > xy[i * 2 - 2]) { last_e->xmax = x1; continue; }
            else if (x1 < x0 && x0 < xy[i * 2 - 2]) { last_e->xmin = x1; continue; }
        }
        add_edge(&e[n++], x0, y0, x1, y1);
    }
    if (xy[i * 2] != xy[0] || xy[i * 2 + 1] != xy[1]) {
        add_edge(&e[n++], xy[i * 2], xy[i * 2 + 1], xy[0], xy[1]);
    }
    return polygon_generic(im, n, e, 255, 0, hline8, NULL);
}

__declspec(dllexport) uint32_t shadow_abi(void) { return 0x00010001; }

__declspec(dllexport) int MaskOr(uint8_t *destination, const uint8_t *source, uint64_t bytes) {
    uintptr_t dst = (uintptr_t)destination, src = (uintptr_t)source;
    uint64_t index;
    if (bytes > 16 * 1024 * 1024) return 1;
    if (!bytes) return 0;
    if (!destination || !source || dst > UINTPTR_MAX - bytes || src > UINTPTR_MAX - bytes) return 1;
    if (dst == src) return 0;
    /* Reject every different overlapping range before touching output. */
    if (dst < src + bytes && src < dst + bytes) return 2;
    for (index = 0; index < bytes; index++) destination[index] |= source[index];
    return 0;
}

__declspec(dllexport) int RasterTriangles(
    uint8_t *mask, uint64_t mask_bytes, uint32_t width, uint32_t height,
    const int32_t *points32, uint64_t vertices,
    const int32_t *triangles, uint64_t count
) {
    ImageL image;
    int32_t *pixels;
    uint64_t index;
    uint32_t row;
    int result = 0;
    if (!mask || width < 1 || height < 1 || width > 6144 || height > 6144 ||
        (uint64_t)width * height != mask_bytes || mask_bytes > 16 * 1024 * 1024 ||
        vertices > 2000000 || count > 4000000 ||
        (vertices && !points32) || (count && (!triangles || !vertices))) return 1;
    /* Validate the complete topology before changing any output pixel. */
    for (index = 0; index < count * 3; index++) {
        if (triangles[index] < 0 || (uint64_t)triangles[index] >= vertices) return 2;
    }
    if (!count) return 0;
    pixels = malloc((size_t)(vertices * 2) * sizeof(int32_t));
    image.image8 = malloc((size_t)height * sizeof(UINT8 *));
    if (!pixels || !image.image8) { free(pixels); free(image.image8); return 3; }
    image.xsize = (int)width; image.ysize = (int)height; image.mode = 0;
    for (row = 0; row < height; row++) image.image8[row] = mask + (uint64_t)row * width;
    for (index = 0; index < vertices * 2; index++) {
        /* Dyadic float64 decode/multiply/shift is exact for every int32 input;
         * C casts and NumPy astype(int32) both truncate toward zero. */
        int32_t decoded = (int32_t)((double)points32[index] / 32.0 * 3.0 - 0.5);
        /* ImageDraw's Python-integer coordinate path uses float32 before
         * ImagingDrawPolygon receives ints. Reproduce even its large-integer
         * precision loss; actual bounded native-canvas pixels are unchanged. */
        pixels[index] = (int32_t)(float)decoded;
    }
    for (index = 0; index < count; index++) {
        int32_t xy[6];
        int corner;
        for (corner = 0; corner < 3; corner++) {
            uint64_t vertex = (uint64_t)triangles[index * 3 + corner] * 2;
            xy[corner * 2] = pixels[vertex]; xy[corner * 2 + 1] = pixels[vertex + 1];
        }
        if (!covered_bbox(&image, xy) && fill_triangle(&image, xy) != 0) {
            result = 3; break;
        }
    }
    free(image.image8); free(pixels);
    return result;
}
