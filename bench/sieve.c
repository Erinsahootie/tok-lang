#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
int main(void) {
  int64_t n = 2000000;
  uint8_t *flags = malloc(n);
  memset(flags, 1, n);
  int64_t count = 0;
  for (int64_t i = 2; i < n; i++) {
    if (flags[i] == 1) {
      count += 1;
      for (int64_t j = i + i; j < n; j += i) flags[j] = 0;
    }
  }
  printf("%lld\n", (long long)count);
  return 0;
}
