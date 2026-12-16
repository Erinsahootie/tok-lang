#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
int main(void) {
  int64_t n = 100000;
  double *a = malloc(n * sizeof(double));
  double *b = malloc(n * sizeof(double));
  for (int64_t i = 0; i < n; i++) {
    a[i] = (double)i * 0.001;
    b[i] = (double)(n - i) * 0.002;
  }
  double s = 0.0;
  for (int64_t r = 0; r < 200; r++)
    for (int64_t i = 0; i < n; i++) s += a[i] * b[i];
  printf("%f\n", s);
  return 0;
}
