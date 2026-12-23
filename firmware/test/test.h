#ifndef TEST_H
#define TEST_H
#include <math.h>
#include <stdio.h>
#include <string.h>
static int fails, checks;
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("%s:%d: %s\n", __FILE__, __LINE__, #c); } } while (0)
#define EQ(a, b) do { long long a_ = (a), b_ = (b); checks++; if (a_ != b_) { fails++; printf("%s:%d: %s is %lld, expected %lld\n", __FILE__, __LINE__, #a, a_, b_); } } while (0)
#define NEAR(a, b, tol) do { double a_ = (a), b_ = (b); checks++; if (!(fabs(a_ - b_) <= (tol))) { fails++; printf("%s:%d: %s is %g, expected %g\n", __FILE__, __LINE__, #a, a_, b_); } } while (0)
#define DONE() (printf("%d checks, %d failed\n", checks, fails), fails != 0)
#endif
