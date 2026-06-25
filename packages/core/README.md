# @mantleio/mantle-core

Shared Mantle L2 business logic for chain reads, DeFi queries, registry lookups, endpoint policy, and unsigned transaction construction.

This package is used by both `@mantleio/mantle-cli` and `@mantleio/mantle-mcp`.

## Install

```bash
npm install @mantleio/mantle-core
```

## Contents

| Area | Purpose |
| --- | --- |
| `tools/` | Callable handlers for chain, registry, account, token, DeFi, indexer, and diagnostics operations |
| `lib/` | Viem clients, network normalization, token registry, endpoint policy, and contract helpers |
| `config/` | Chain configs, token lists, protocol metadata, DEX pairs, and Aave reserves |
| `capability-catalog.ts` | Structured capability metadata for agents and CLIs |
| `errors.ts` | `MantleMcpError` |
| `types.ts` | Shared TypeScript types |

## Usage

```ts
import { allTools } from "@mantleio/mantle-core/tools/index.js";

const result = await allTools["mantle_getChainInfo"].handler({
  network: "mainnet",
});

console.log(result);
```

## Development

```bash
npm install
npm run build -w packages/core
npm run typecheck -w packages/core
```

## Related Packages

- [`@mantleio/mantle-cli`](../cli/README.md) - CLI interface built on mantle-core
- [`@mantleio/mantle-mcp`](../mcp/README.md) - MCP server for AI agents

## License

MIT
