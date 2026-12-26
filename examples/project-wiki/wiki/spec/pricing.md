---
title: Shipping price
type: spec
status: approved
updated: 2026-12-26
---
# Shipping price

The function takes the order total in whole rubles and an optional express flag. Existing calls without the flag retain standard rates. See the [request](../../raw/briefs/2026-12-24-express.md), [owner's reply](../../raw/answers/2026-12-25-boundary.md), and [boundary decision](../decisions/0001-boundary.md).

| Order total (RUB) | Standard (RUB) | Express (RUB) |
|---:|---:|---:|
| 2,999 | 300 | 500 |
| 3,000 | 0 | 500 |
| 3,001 | 0 | 500 |

Express costs 500 RUB at any total. [Acceptance](../stages/01-pricing.md) requires testing all six examples. [Coupons](../questions/0002-coupons.md), checkout, and payment are out of scope.
