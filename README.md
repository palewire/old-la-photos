# old-la-photos

A bot that posts photographs from the Los Angeles Public Library's digital collection.

It runs on a schedule in GitHub Actions (every three hours) and posts one random photograph
to [mastodon.palewi.re](https://mastodon.palewi.re). Do not run it by hand: it posts publicly.

## Development

The project uses [uv](https://docs.astral.sh/uv/) and supports Python 3.11 to 3.14.

```sh
make bootstrap  # install dependencies
make check      # lint, format, types, dependencies, workflows
make verify     # checks plus tests
```

The tests use fakes, so they never post anything. See [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).
