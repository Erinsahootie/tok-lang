#include <stdio.h>
#include <stdint.h>
int main(void) {
  int64_t count = 0;
  for (int64_t py = 0; py < 800; py++) {
    double ci = (double)py * 0.00375 - 1.5;
    for (int64_t px = 0; px < 800; px++) {
      double cr = (double)px * 0.00375 - 2.0;
      double zr = 0.0, zi = 0.0;
      int64_t n = 0;
      while (n < 100 && zr * zr + zi * zi <= 4.0) {
        double tmp = zr * zr - zi * zi + cr;
        zi = 2.0 * zr * zi + ci;
        zr = tmp;
        n++;
      }
      count += n;
    }
  }
  printf("%ld\n", count);
  return 0;
}
