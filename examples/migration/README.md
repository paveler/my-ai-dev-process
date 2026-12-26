# Recovering the behavior of a legacy system

Start with one user action and the conditions under which it runs. Give the agent read-only access to the old source. Compare isolated versions on synthetic data, with live databases and real notifications out of reach.

## Build a compatibility matrix

1. Collect promises from documentation and user examples. Identify the version of each source.
2. Trace the request handler, calculation, writes, and side effects. Cite the exact revision. Label conclusions drawn from code alone.
3. Give both implementations identical inputs. Compare responses, persisted state, errors, and external events. Agree on normalization for timestamps and random IDs up front. Keep amounts, permissions, and writes observable.
4. For each discrepancy, record whether to preserve, convert, deliberately change with approval, or defer with an owner. Write a separate test for an intentional change.

| Case | Promise | Legacy observation | Decision |
|---|---|---|---|
| 2,999 RUB | Charge 300 | Response and order both show 300 | Preserve |
| 3,000 RUB | Help says “over” | Response and order both show zero | [Preserve per owner](../project-wiki/wiki/decisions/0001-boundary.md) |
| 3,001 RUB | Free | Response and order both show zero | Preserve |
| Negative total | Unspecified | Error 400, no new order | Record observation and clarify contract |
| Coupon | Unspecified | Untested | [Open question](../project-wiki/wiki/questions/0002-coupons.md) |

This exercise includes a small order store. The main wiki example tests only the pricing function. Keep their evidence separate.

## Try it locally

Run these commands separately from the repository root.

```sh
python3 -I examples/migration/compare.py --broken
python3 -I examples/migration/compare.py
```

The first run exits with code 1. At 3,000 RUB both functions return the same response, but the replacement records an extra 300 RUB. The second run exits with code 0. All four pairs match. Each case starts with independent copies of the same data. Agreement only establishes compatibility on the chosen inputs. Both implementations could still violate the requirement.
