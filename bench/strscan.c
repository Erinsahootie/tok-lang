#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
int main(void) {
  uint8_t *s = malloc(100000);
  for (int64_t i = 0; i < 100000; i++) s[i] = (uint8_t)(i % 26) + 'a';
  int64_t total = 0;
  for (int64_t round = 0; round < 2000; round++)
    for (int64_t i = 0; i < 100000; i++) {
      uint8_t c = s[i];
      if (c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u')
        total += 1;
    }
  printf("%lld\n", (long long)total);
  return 0;
}
