# Contributing to FHIR-MCP

Open an issue before a large change. Fork the public repository, branch from `main`,
and open a focused pull request describing the behavior change and the checks you ran.
Use synthetic examples only. Follow the [code of conduct](CODE_OF_CONDUCT.md) and
[security policy](SECURITY.md).

The maintainer develops upstream and periodically exports reviewed snapshots here.
An accepted change is applied upstream with contributor credit and included in the next
sync. The maintainer closes the public pull request with a link to the commit. The
public commit ID may differ from your original. Contributions use the [MIT license](LICENSE).

## Local checks

Use Python 3.13 or 3.14 with SQLite FTS5. Run `uv sync --locked --all-extras` and the
[development checks](README.md#development-and-release-checks). See [release checks](docs/release.md)
for the optional database and container tests.

Keep tools read-only. Bind SQL parameters and test both storage backends when changing
lookups. Preserve complete definition JSON and keep machine paths out of responses.
Keep stdout for stdio protocol traffic and use stderr for diagnostics. When changing a
tool, update its MCP registration, handler, examples, documentation and protocol tests together.

For dependency changes, review the lockfile diff and commit `uv.lock` with the change.
Pin Actions to full commit hashes and container bases to digests. CI has read-only
repository access. Do not add a registry publishing step to a contribution.
