# Manti Documentation Site

This directory contains the Nextra documentation site for the Mantle MCP and Manti research-agent workflow.

## Scope

The docs cover:

- Mantle MCP concepts and package usage
- External agent integration patterns
- Skills and capability routing
- Architecture notes for the read-only research agent

## Run Locally

```bash
cd docs
npm install --cache ../.npm-cache
npm run dev
```

## Build

```bash
cd docs
HOME=$PWD npm run build
```

Setting `HOME=$PWD` keeps cache writes inside the docs directory, which helps in restricted environments.

## Related Files

- Root project README: `../README.md`
- Vietnamese implementation guide: `../RESEARCH_AGENT_GUIDE_VI.md`
- MCP package README: `../packages/mcp/README.md`
