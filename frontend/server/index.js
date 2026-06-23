import express from 'express'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { createStore, publicPaper } from './data-store.js'

const app = express()
const port = Number(process.env.PORT || 3000)
const here = path.dirname(fileURLToPath(import.meta.url))
const distDir = path.resolve(here, '../dist')
const dataDir = path.resolve(here, '../../data')
const storeFiles = [
  'filtered_papers_dedup.json',
  'research_problems.json',
  'theory_models.json',
  'algorithms.json',
  'progress/raw_papers.json',
  'progress/author_ids.json'
].map((name) => path.join(dataDir, name))

function dataVersion() {
  return storeFiles
    .map((file) => fs.existsSync(file) ? fs.statSync(file).mtimeMs : 0)
    .join(':')
}

let store = createStore()
let storeVersion = dataVersion()

function getStore() {
  const version = dataVersion()
  if (version !== storeVersion) {
    store = createStore()
    storeVersion = version
    console.log(`Reloaded ${store.stats.total} papers, ${store.stats.analyzed} fully analyzed`)
  }
  return store
}

app.disable('x-powered-by')
app.use(express.json())

app.get('/api/health', (_req, res) => {
  const store = getStore()
  res.json({ ok: true, papers: store.stats.total })
})
app.get('/api/stats', (_req, res) => {
  const store = getStore()
  res.json({ stats: store.stats, filters: store.filters })
})

app.get('/api/papers', (req, res) => {
  const store = getStore()
  const page = Math.max(1, Number(req.query.page) || 1)
  const limit = Math.min(50, Math.max(5, Number(req.query.limit) || 20))
  const q = (req.query.q || '').toString().trim().toLowerCase().normalize('NFKC')
  const year = Number(req.query.year) || null
  const analyzed = req.query.analyzed
  const pdf = req.query.pdf
  const sort = (req.query.sort || 'recent').toString()
  const excludedAuthors = new Set(
    (req.query.excludedAuthors || '').toString().split(',').map((name) => name.trim()).filter(Boolean)
  )

  let items = store.papers.filter((paper) => {
    if (q && !paper.searchText.includes(q)) return false
    if (year && paper.year !== year) return false
    if (analyzed === 'true' && !paper.analyzed) return false
    if (analyzed === 'false' && paper.analyzed) return false
    if (pdf === 'true' && !paper.pdfFile) return false
    const trackedAuthors = paper.fetched_for_authors || []
    if (trackedAuthors.length && trackedAuthors.every((name) => excludedAuthors.has(name))) return false
    return true
  })

  const sorters = {
    recent: (a, b) => (b.publicationDate || `${b.year || 0}`).localeCompare(a.publicationDate || `${a.year || 0}`),
    citations: (a, b) => (b.citationCount || 0) - (a.citationCount || 0),
    title: (a, b) => (a.title || '').localeCompare(b.title || '')
  }
  items.sort(sorters[sort] || sorters.recent)

  const total = items.length
  const start = (page - 1) * limit
  res.json({
    items: items.slice(start, start + limit).map((paper) => publicPaper(paper)),
    pagination: { page, limit, total, pages: Math.max(1, Math.ceil(total / limit)) }
  })
})

app.get('/api/authors', (req, res) => {
  const store = getStore()
  const q = (req.query.q || '').toString().trim().toLowerCase().normalize('NFKC')
  const institution = (req.query.institution || '').toString()
  const sort = (req.query.sort || 'papers').toString()

  let items = store.authors.filter((author) => {
    if (q && !author.searchText.includes(q)) return false
    if (institution && author.institution !== institution) return false
    return true
  })

  const sorters = {
    papers: (a, b) => b.paperCount - a.paperCount || a.name.localeCompare(b.name),
    works: (a, b) => b.worksCount - a.worksCount || a.name.localeCompare(b.name),
    name: (a, b) => a.name.localeCompare(b.name)
  }
  items.sort(sorters[sort] || sorters.papers)
  res.json({
    items: items.map(({ searchText, ...author }) => author),
    total: items.length,
    institutions: store.filters.institutions
  })
})

app.get('/api/papers/:id', (req, res) => {
  const store = getStore()
  const paper = store.paperById.get(req.params.id)
  if (!paper) return res.status(404).json({ error: 'Paper not found' })
  res.json(publicPaper(paper, true))
})

app.get('/api/pdfs/:name', (req, res) => {
  const store = getStore()
  const file = path.basename(req.params.name)
  res.sendFile(path.join(store.pdfDir, file), (error) => {
    if (error && !res.headersSent) res.status(error.statusCode || 404).json({ error: 'PDF not found' })
  })
})

if (process.env.NODE_ENV === 'production') {
  app.use(express.static(distDir))
  app.use((_req, res) => res.sendFile(path.join(distDir, 'index.html')))
}

app.listen(port, '0.0.0.0', () => {
  console.log(`ScholarPulse API: http://localhost:${port}`)
  console.log(`Loaded ${store.stats.total} papers, ${store.stats.analyzed} fully analyzed`)
})
