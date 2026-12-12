Check one saved GPOS line: three decimal strings, with the published ranges on the first and second fields.

![Checks](https://github.com/bde-labs/gpos-rr-check/actions/workflows/checks.yml/badge.svg)

Python 3.9+ · Zero dependencies · MIT

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/gpos-rr-check gpos-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/gpos-rr-check
python3 -B -m gpos_rr_check samples/clean.txt
```

A clean line has no output:

```text
```

```sh
python3 -B -m gpos_rr_check samples/bad-range.txt
```

```text
error bad-range
```

## What it checks

The line contains three decimal strings, optionally preceded by GPOS. Field 1 is -90 through 90 and field 2 is -180 through 180. The third field has no range limit. Findings are printed as one error line.

## Scope and non-goals

This offline checker reads one saved line. It does not look up a place, connect to a network, or parse an owner, class, or TTL.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
