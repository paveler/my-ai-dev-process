# Acceptance test-driven development (ATDD)

This is a small, fictional exercise in agreeing on observable behavior before implementing it. A shopper wants to compare shipping options. The existing quote command shows only standard shipping. The requested feature adds express.

## Agree on the examples

Three perspectives shape the same acceptance test.

- **Product.** The [store owner](../project-wiki/raw/answers/2026-12-25-boundary.md) confirms that standard shipping is already free at 3,000 RUB. Express always costs 500 RUB.
- **Development.** Preserve the existing standard quote. The command takes a nonnegative whole-ruble order total and prints one line per available service, such as `Standard 0 RUB`.
- **Testing.** Check each service just below, at, and just above the threshold. A missing option or a second price for the same option fails the check.

The [approved table](../project-wiki/wiki/spec/pricing.md) is the source of expected prices. The command must calculate its quotes independently. Coupons, checkout, and payment are out of scope.

The [original demo](../delivery.md) still illustrates an incomplete run against an earlier implementation. This exercise uses the same business rules and a separate program. Its results do not close gaps in that earlier run.

## Red and green in Git

| Revision | What changed | What the shopper could see |
|---|---|---|
| [Baseline](https://github.com/paveler/my-ai-dev-process/commit/2463e5c47442e01e9f36a05843fbe8479ceaf825) | A standard-only quote command and the exercise brief | One standard rate |
| [Red](https://github.com/paveler/my-ai-dev-process/commit/d330f07483fe0c126f77fa8c46d85145001b5bdf) | Added the [acceptance test](../../tests/test_acceptance.py) before the feature | All three standard rates matched. All three express quotes were missing. |
| [Green](https://github.com/paveler/my-ai-dev-process/commit/f66edc92aa84826c45e93f3a69402e5a8d16e15a) | Changed only the [quote command](quote.py) | All six rates matched. |

[Compare red and green](https://github.com/paveler/my-ai-dev-process/compare/d330f07..f66edc9). Neither the approved table nor the acceptance test changed. The test runs the command as a subprocess and checks the same text a shopper would see. It never imports the pricing function. The six cases establish the agreed boundary examples. They cannot prove the result for every possible order total.

## Run the current version

From the root of the repository, run the following commands.

```sh
python3 -I examples/atdd/quote.py 3000
python3 -I tests/test_acceptance.py -v
```

The quote prints `Standard 0 RUB` and `Express 500 RUB`. The test runner reports one test method. It checks six subtests, one for each combination of total and service. The regular CI test discovery includes this file.

## Replay both revisions

Use Bash or zsh in a clone containing both commits. This extracts just the three relevant files into temporary directories, leaving your working tree alone.

```sh
(
  set -eu
  tmp=$(mktemp -d)
  trap 'rm -r "$tmp"' EXIT
  for rev in d330f07 f66edc9; do
    echo "$rev"
    mkdir "$tmp/$rev"
    git archive "$rev" examples/atdd/quote.py tests/test_acceptance.py examples/project-wiki/wiki/spec/pricing.md > "$tmp/files.tar"
    tar -xf "$tmp/files.tar" -C "$tmp/$rev"
    result=0
    python3 -I "$tmp/$rev/tests/test_acceptance.py" -v || result=$?
    echo "Exit code $result"
    case "$rev:$result" in
      d330f07:1|f66edc9:0) ;;
      *) exit 1 ;;
    esac
  done
)
```

Expect three failures for missing `Express 500 RUB` lines on the first revision and a passing run on the second. An unrelated error on the first revision is not a valid red result. Inspect the failure messages as well as the exit codes.
