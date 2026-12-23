# Frontend

React + TypeScript dashboard for YEDBot. The backend serves the built files from `dist/`.

## Requirements

- Node 20 or newer (tested with Node 26.13.1 and npm 11.20.0)

## Install

```bash
npm ci
```

## Test

```bash
npm test
```

`npm test` runs the Vitest suite once.

## Build

```bash
npm run build
```

## Dev server

```bash
npm run dev
```

The dev server runs on port 5173 and proxies `/api` to `http://127.0.0.1:8765`.
