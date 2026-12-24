# Contributing

Clone the repository and prepare the checkout:

```sh
make bootstrap
```

Install pre-commit to run quick automatic fixes against your work.

```sh
uv run pre-commit install
```

Run the fast, non-mutating checks, then the full local suite before opening a pull request.

```sh
make check
make verify
```

This bot posts to a public Mastodon account. Do not run `make toot` locally. The tests use
fakes and never post anything.
