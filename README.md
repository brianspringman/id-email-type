# id-email-type

Adds an `email_type` column — `business` or `personal` — to a csv or xlsx file,
based on the email's domain.

Runs locally. No API key, no network call, no addresses leaving your machine.

## Install

```bash
uv sync
```

## Use

```bash
uv run id-email-type contacts.csv
# -> contacts.classified.csv
```

```
usage: id-email-type INPUT [-o OUTPUT] [--sheet NAME] [--email-column NAME] [--in-place]
```

Give it any csv or xlsx with an email column. It finds the column itself, appends
`email_type` as the last column, and writes a new file. The source is never
modified unless you pass `--in-place`.

- **The email column can be called anything.** Both the title and the cell
  contents get a vote, and contents win — a column full of addresses is the email
  column whatever its header says, and a column named `email_status` holding
  `verified`/`bounced` is not.
- **Cells holding several addresses are split into one row each**, repeating every
  other field. Duplicates within a cell collapse.
- **Re-running is idempotent** — an existing `email_type` is overwritten, not
  duplicated.

## How it classifies

The rule is domain membership, nothing else:

| | |
|---|---|
| `personal` | The domain is a public email service — gmail, yahoo, a consumer ISP. |
| `business` | Anything else. |
| `unknown` | Blank, missing, or unparseable. Not a verdict. |

`unknown` exists because blank cells and junk like `not-an-email` are neither
business nor personal. `business` is already the catch-all, so folding junk in
there would make it invisible.

**The domain list is the product.** A domain that isn't on it doesn't error — it
quietly labels a real person `business`. Three layers guard that:

1. **`data/personal_domains.txt`** — 13,033 domains vendored from
   [Kikobeats/free-email-domains](https://github.com/Kikobeats/free-email-domains)
   (MIT, CI-refreshed daily). Vendored rather than depended on: reproducible
   output, offline operation, and a list update becomes a reviewable diff.
2. **`ISP_PARENTS`** in `domains.py` — consumer ISPs mint regional subdomains
   faster than any list tracks them. `rr.com` is on every list; `carolina.rr.com`
   is on almost none and `triad.rr.com` on none at all. Matching the registrable
   parent catches the ones nobody has enumerated yet. Kept deliberately small and
   explicit: the vendored list contains `cox.com`, so a general "is any ancestor
   listed?" rule would silently make every `*.cox.com` subdomain personal.
3. **`data/overrides.txt`** — consumer domains upstream misses, layered on top so
   a refresh can't clobber them.

### Refreshing the list

```bash
python scripts/refresh_domains.py    # prints a diff; review before committing
```

Quarterly is plenty — the list moves slowly. Read the diff: an unreviewed refresh
can *add* a false positive and silently flip real business addresses to
`personal`.

## Known limits

- **Domains the list misses classify as `business`, silently.** There's no miss
  report; nothing surfaces a newly-appeared ISP domain. If that matters to you,
  the fix is a report of every domain classified `business`, sorted by row count —
  the tail is usually scannable in minutes.
- **Typo domains are business.** `carolina.rr.co` (a truncated `carolina.rr.com`)
  and `gmail.com.com` are personal in intent, but no list has them and none
  should. That's a data-quality problem upstream, not a gap here.
- **Placeholders parse.** `noemail@noemail.com` is syntactically valid, so it's
  `business`, not `unknown`.
- **Lead-gen aliases are business.** Lead-routing domains aren't public email
  services, so an address there reads as `business` — even though the alias is a
  routing address, not the person's employer. A two-value taxonomy has nowhere
  else to put it.
- **Splitting can't recover lost pairings.** A row can hold two people's addresses
  under one combined name cell ("A & B"). Repeating that name produces two rows,
  one of which is wrong. The source already lost which address belonged to whom;
  nothing downstream can reconstruct it.
- **xlsx:** the header must be row 1. Formatting, formulas, and number formats on
  untouched cells survive; charts, pivots, and macros are not guaranteed.

## Why not an existing library

There isn't one that does this offline. [EmailKind](https://emailkind.com/) is
marketed for exactly this task, but it's a client for a paid remote API — your
addresses leave the machine. Everything else is either a *disposable*-domain list
(a different problem entirely: those lists contain no mainstream providers, so
every Gmail user would read as `business`) or a raw domain list with no classifier
attached.

Which is the actual finding: once you have the list, classification is
`domain in DOMAINS`. One line. There's nothing to abstract, so nobody packaged it.
The work is everything around it — csv *and* xlsx, unknown column names,
multi-email cells, and not falling over on blanks.

## Layout

```
src/id_email_type/
    addresses.py               split a cell into addresses; parse one
    domains.py                 the list, the overrides, the ISP suffix rule
    classifier.py              one address -> business | personal | unknown
    columns.py                 find the email column (content beats title)
    io/                        csv and xlsx read/write
    pipeline.py                read -> detect -> split -> classify -> write
    cli.py
    data/                      vendored list + overrides + upstream MIT licence
scripts/refresh_domains.py     regenerate the vendored list
tests/
```

No sample dataset ships here. The file this was built against is real contact
data, and contact data committed once stays in history permanently — a later
`git rm` doesn't remove it from earlier commits. Nothing depends on it: the tests
build their own fixtures, and the CLI classifies whatever path you hand it.

## Development

```bash
uv run pytest
uv run ruff check .
```

## License

MIT — see [LICENSE](LICENSE).

The bundled domain list is from
[Kikobeats/free-email-domains](https://github.com/Kikobeats/free-email-domains),
also MIT. Third-party attribution is in [NOTICE](NOTICE), and the upstream
copyright notice is retained verbatim in
`src/id_email_type/data/LICENSE.free-email-domains`.

The broader [okutbay gist](https://gist.github.com/okutbay/5b4974b70673dfdcc21c517632c1f984)
(96k domains) was deliberately not used. It carries no license, and it lists
`att.com`, `verizon.com`, and `comcast.com` as free-email domains — which would
classify those companies' employees as `personal`. Measured against a real
5,199-address dataset, it beat the MIT list by four rows, two of which were junk.
