#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
int main(void) {
  int64_t *xs = malloc(1024 * sizeof(int64_t));
  for (int64_t i = 0; i < 1024; i++) xs[i] = i * 8;
  int64_t total = 0;
  for (int64_t round = 0; round < 200000; round++)
    for (int64_t i = 0; i < 1024; i++) total += xs[i];
  printf("%lld\n", (long long)total);
  return 0;
}
