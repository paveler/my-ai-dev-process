# Acceptance test-driven development (ATDD)

This is a small, fictional exercise in agreeing on observable behavior before implementing it. A shopper wants to compare shipping options. The existing quote command shows only standard shipping. The requested feature adds express.

## Agree on the examples

Three perspectives shape the same acceptance test.

- **Product.** The [store owner](../project-wiki/raw/answers/2026-12-25-boundary.md) confirms that standard shipping is already free at 3,000 RUB. Express always costs 500 RUB.
- **Development.** Preserve the existing standard quote. The command takes a nonnegative whole-ruble order total and prints one line per available service, such as `Standard 0 RUB`.
- **Testing.** Check each service just below, at, and just above the threshold. A missing option or a second price for the same option fails the check.

The [approved table](../project-wiki/wiki/spec/pricing.md) is the source of expected prices. The command must calculate its quotes independently. Coupons, checkout, and payment are out of scope.

The [original demo](../delivery.md) still illustrates an incomplete run against an earlier implementation. This exercise uses the same business rules and a separate program. Its results do not close gaps in that earlier run.
