---
title: Keep free shipping at the threshold
type: decision
status: accepted
updated: 2026-12-26
---
# 0001. Keep free shipping at the threshold

On December 25 the store owner [confirmed](../../raw/answers/2026-12-25-boundary.md) that the threshold is inclusive. Charge zero for standard shipping on a 3,000 RUB order.

**Context.** The [help page and implementation disagreed](../questions/0001-boundary.md). A strict “over” rule would increase the price by 300 RUB for existing customers at the threshold. Preserving the behavior matches both the request and the owner's reply.

**Consequences.** Keep `total >= 3000` and the existing tests. Handle express in the same function. Two fixed conditions suffice, so we can skip a rate catalog and data migration. The help page should say “3,000 RUB or more.” We have not verified publication of that correction.

[Requirement](../spec/pricing.md) · [Acceptance plan](../stages/01-pricing.md)
