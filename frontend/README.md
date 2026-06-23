# ScholarPulse Frontend

Vue 3 + Node.js research dashboard for the ScholarPulse paper pipeline.

## Development

```bash
npm install
npm run dev
```

- Vue: http://localhost:5173
- API: http://localhost:3000

## Production

```bash
npm run build
NODE_ENV=production npm start
```

The Node server reads the JSON and PDF files from `../data` at startup.
