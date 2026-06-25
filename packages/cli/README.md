# @mantleio/mantle-cli

Command-line interface for Mantle L2 chain reads, registry lookups, DeFi queries, swaps, LP operations, and Aave workflows.

The CLI is built on `@mantleio/mantle-core`. Transaction-building commands return unsigned payloads; they do not sign or broadcast.

## Install

```bash
npm install -g @mantleio/mantle-cli
```

Or run with `npx`:

```bash
npx @mantleio/mantle-cli chain info
```

## Discover Capabilities

Start with the catalog when you are not sure which command to use:

```bash
mantle-cli catalog list --json
mantle-cli catalog search "swap" --json
mantle-cli catalog show mantle_buildSwap --json
```

The catalog exposes each capability category, wallet requirement, and CLI command template.

## Common Commands

```bash
mantle-cli chain info
mantle-cli chain status
mantle-cli registry resolve USDC --json
mantle-cli account balance 0x1234... --json
mantle-cli token prices --tokens USDC,WETH --json
mantle-cli diagnostics rpc-health
mantle-cli --help
```

## Options

| Option | Purpose |
| --- | --- |
| `--json` | Return raw JSON |
| `--no-color` | Disable colored output |
| `-n, --network <network>` | Select `mainnet` or `sepolia`; default is `mainnet` |
| `--rpc-url <url>` | Override the configured RPC endpoint |

## Development

```bash
npm install
npm run build -w packages/cli
npm run typecheck -w packages/cli
```

## Related Packages

- [`@mantleio/mantle-core`](../core/README.md) - shared Mantle business logic
- [`@mantleio/mantle-mcp`](../mcp/README.md) - MCP server for AI agents

## License

MIT
