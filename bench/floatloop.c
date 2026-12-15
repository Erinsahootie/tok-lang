#include <stdio.h>
#include <stdint.h>
int main(void) {
  double x = 0.0;
  for (int64_t i = 0; i < 50000000; i++) {
    x += 1.0000001;
    x *= 0.9999999;
  }
  printf("%f\n", x);
  return 0;
}
