# Changelog

## [Unreleased]

### Initial public snapshot

- The 0.1.0 alpha indexes extracted specification packages into SQLite or PostgreSQL.
  Five read-only MCP tools, three resource templates and three prompts work over
  stdio and Streamable HTTP. There is no registry release or published image.
- If you used the prototype, refresh your MCP client’s tool list. The
  `validate.instance` placeholder has been removed. There is no instance validation.
- Rebuild old indexes to isolate synthetic examples from supplied packages.
  Definition metadata omits `json_path`. Ambiguous release lookups now report
  an error instead of silently selecting a profile.
