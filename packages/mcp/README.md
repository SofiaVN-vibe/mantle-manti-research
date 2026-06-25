# @mantleio/mantle-mcp

MCP server for AI-driven Mantle L2 development and research. It exposes chain reads, registry resolution, DeFi data, diagnostics, simulation helpers, and unsigned transaction builders over stdio.

## Safety Model

- The server never holds private keys
- Transaction tools return unsigned payloads only
- Callers must verify addresses before transaction building
- Signing and broadcasting must happen outside the MCP server
- Native gas estimates and balances are denominated in MNT

## Install

```bash
npm install @mantleio/mantle-mcp
```

## Run

```bash
npx @mantleio/mantle-mcp
```

## MCP Client Configuration

```json
{
  "mcpServers": {
    "mantle": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@mantleio/mantle-mcp"]
    }
  }
}
```

After adding the config, restart your MCP client.

## Local Development

From the repository root:

```bash
npm install
npm run build -w packages/core
npm run build -w packages/mcp
npm start -w packages/mcp
```

## Related Packages

- [`@mantleio/mantle-core`](../core/README.md) - shared Mantle business logic
- [`@mantleio/mantle-cli`](../cli/README.md) - CLI for Mantle chain reads and DeFi operations

## License

MIT
