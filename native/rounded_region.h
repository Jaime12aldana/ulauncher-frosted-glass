#ifndef ULAUNCHER_ROUNDED_REGION_H
#define ULAUNCHER_ROUNDED_REGION_H
#include <math.h>

/* Radius is already clamped to half the content width and height.
 * Use the furthest edge of each row, so every included pixel lies inside
 * the circle. The approximation has integer steps and no alpha coverage. */
static inline int blur_row_inset(int height, double radius, int row) {
    double dy = fmax(radius - row, row + 1 - (height - radius));
    if (dy <= 0)
        return 0;
    double dx = sqrt(fmax(0, radius * radius - dy * dy));
    return (int)ceil(radius - dx);
}
#endif
