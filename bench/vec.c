#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
int main(void) {
  int64_t n = 100003;
  double *a = malloc(n * sizeof(double));
  double *b = malloc(n * sizeof(double));
  int64_t *xs = malloc(n * sizeof(int64_t));
  for (int64_t i = 0; i < n; i++) a[i] = (double)(i % 97) * 0.25;
  for (int64_t i = 0; i < n; i++) b[i] = 1.5;
  for (int64_t i = 0; i < n; i++) xs[i] = i % 13;
  for (int64_t r = 0; r < 50; r++)
    for (int64_t i = 0; i < n; i++) a[i] = a[i] * 0.5 + b[i];
  int64_t total = 0;
  for (int64_t r = 0; r < 200; r++)
    for (int64_t i = 0; i < n; i++) total += xs[i];
  for (int64_t i = 0; i < n; i++) total += (int64_t)(a[i] * 8.0);
  printf("%lld\n", (long long)total);
  return 0;
}
