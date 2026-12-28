# skip-the-rest

Find software for a small team and what it costs for your headcount, in the terminal.

[Skip The Rest](https://skiptherest.com) answers which online software fits a kind of work, a number of people and a budget. This command asks its public API. Each price comes with the maker's own page and the day it was last seen there.

No key, no account, and nothing but Python's standard library.

## Use

```sh
skip-the-rest find invoicing for 4 people
skip-the-rest find booking appointments -n 6 --under 30 --money usd --per month
skip-the-rest cost "Acuity Scheduling" -n 20
skip-the-rest compare acuity-scheduling booksy -n 6
skip-the-rest tool odoo
skip-the-rest kinds
skip-the-rest changed
```

`-n` is the number of people. `--json` after any command prints the whole answer for a script:

```sh
skip-the-rest cost odoo -n 8 --json | jq .costs.a_year
```

It ends with 0 when there is an answer and with 1 when there is none, with the reason on stderr.

## What an answer means

- A price is in the money that its maker asks. It isn't converted.
- "seen" is the day on which that price was last seen on the maker's page. Pass it on together with the price.
- When nothing was found on the maker's site, that isn't a no. Ask the maker to be sure.

## What it sends

Your question goes to skiptherest.com: the words, the number of people and the budget you type. Nothing else from your computer.

## Also

- For assistants there is an MCP server: https://github.com/LaunchYay/skip-the-rest-mcp
- The API behind it: https://skiptherest.com/api

MIT licence.
