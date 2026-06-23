import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(here, '../..')
const dataDir = path.join(root, 'data')
const pdfDir = path.join(dataDir, 'papers')

const readJson = (name) => JSON.parse(fs.readFileSync(path.join(dataDir, name), 'utf8'))
const normalize = (value = '') => value.toString().toLowerCase().normalize('NFKC')
const normalizeTitle = (value = '') => normalize(value).replace(/[^\p{L}\p{N}_\s]/gu, '').replace(/\s+/g, ' ').trim()
const safePdfName = (title = '') => title.replace(/[^\w\s-]/g, '').replace(/\s+/g, '_').slice(0, 80)

function identityKeys(paper) {
  const ids = paper.externalIds || {}
  const keys = []
  if (ids.DOI) keys.push(`doi:${normalize(ids.DOI).replace('https://doi.org/', '')}`)
  if (ids.ArXiv) keys.push(`arxiv:${normalize(ids.ArXiv).replace('https://arxiv.org/abs/', '')}`)
  if (paper.title) keys.push(`title:${normalizeTitle(paper.title)}`)
  if (paper.paperId) keys.push(`paper:${paper.paperId}`)
  return keys
}

function findPdf(paper) {
  const ids = paper.externalIds || {}
  const candidates = []
  if (ids.ArXiv) candidates.push(`${ids.ArXiv}.pdf`)
  if ((ids.DOI || '').toLowerCase().startsWith('10.48550/arxiv.')) candidates.push(`${ids.DOI.slice('10.48550/arxiv.'.length)}.pdf`)
  candidates.push(`${safePdfName(paper.title)}.pdf`)
  return candidates.find((name) => fs.existsSync(path.join(pdfDir, name))) || null
}

function buildAnalysisMap(items, aliasOwner) {
  const result = new Map()
  for (const item of items) {
    if (item.error) continue
    const canonicalKey = aliasOwner.get(item.dedup_key) || aliasOwner.get(`title:${normalizeTitle(item.title)}`)
    if (canonicalKey && !result.has(canonicalKey)) result.set(canonicalKey, item)
  }
  return result
}

export function createStore() {
  const basePapers = readJson('filtered_papers_dedup.json')
  const authorRecords = readJson('progress/author_ids.json')
  const rawPath = path.join(dataDir, 'progress', 'raw_papers.json')
  const rawPapers = fs.existsSync(rawPath) ? JSON.parse(fs.readFileSync(rawPath, 'utf8')) : []
  const rawById = new Map(rawPapers.map((paper) => [paper.paperId, paper]))
  const aliasOwner = new Map()

  for (const paper of basePapers) {
    for (const key of identityKeys(paper)) aliasOwner.set(key, paper.dedup_key)
    aliasOwner.set(paper.dedup_key, paper.dedup_key)
    for (const id of paper.merged_paper_ids || []) {
      const raw = rawById.get(id)
      if (raw) for (const key of identityKeys(raw)) aliasOwner.set(key, paper.dedup_key)
    }
  }

  const research = buildAnalysisMap(readJson('research_problems.json'), aliasOwner)
  const theories = buildAnalysisMap(readJson('theory_models.json'), aliasOwner)
  const algorithms = buildAnalysisMap(readJson('algorithms.json'), aliasOwner)

  const papers = basePapers.map((paper) => {
    const researchItem = research.get(paper.dedup_key)
    const theoryItem = theories.get(paper.dedup_key)
    const algorithmItem = algorithms.get(paper.dedup_key)
    const authorsText = (paper.authors || []).map((author) => author.name).join(', ')
    const pdfFile = findPdf(paper)
    return {
      ...paper,
      id: paper.paperId || paper.dedup_key,
      pdfFile,
      analyzed: Boolean(researchItem && theoryItem && algorithmItem),
      analysis: { research: researchItem || null, theory: theoryItem || null, algorithm: algorithmItem || null },
      searchText: normalize([paper.title, paper.abstract, paper.venue, authorsText, paper.filter_reason, researchItem?.summary, theoryItem?.theory_name, ...(algorithmItem?.methods || [])].filter(Boolean).join(' '))
    }
  })

  const paperCountByTrackedAuthor = new Map()
  for (const paper of papers) {
    for (const name of paper.fetched_for_authors || []) {
      paperCountByTrackedAuthor.set(name, (paperCountByTrackedAuthor.get(name) || 0) + 1)
    }
  }
  const authors = authorRecords.map((author, index) => {
    const ids = [...new Set([author.authorId, ...(author.authorIds || [])].filter(Boolean))]
    const primaryCandidate = (author.candidates || []).find((candidate) => candidate.authorId === author.authorId)
    const affiliations = [...new Set([
      author.institution,
      ...(primaryCandidate?.affiliations || [])
    ].filter(Boolean))]
    return {
      id: author.authorId || ids[0] || `author-${index + 1}`,
      name: author.name,
      openalexName: author.openalex_name || author.name,
      institution: author.institution || '',
      affiliations,
      authorIds: ids,
      worksCount: primaryCandidate?.works_count || 0,
      paperCount: paperCountByTrackedAuthor.get(author.name) || 0,
      source: author.source || '',
      ambiguous: Boolean(author.ambiguous),
      searchText: normalize([author.name, author.openalex_name, author.institution, ...affiliations, ...ids].filter(Boolean).join(' '))
    }
  })
  const institutions = [...new Set(authors.map((author) => author.institution).filter(Boolean))].sort()

  const years = [...new Set(papers.map((paper) => paper.year).filter(Boolean))].sort((a, b) => b - a)
  const venues = [...new Set(papers.map((paper) => paper.venue).filter(Boolean))].sort()
  const analyzed = papers.filter((paper) => paper.analyzed).length
  const withPdf = papers.filter((paper) => paper.pdfFile).length
  const citations = papers.reduce((sum, paper) => sum + (paper.citationCount || 0), 0)

  return {
    papers,
    authors,
    authorById: new Map(authors.map((author) => [author.id, author])),
    paperById: new Map(papers.map((paper) => [paper.id, paper])),
    filters: { years, venues, institutions },
    stats: { total: papers.length, authors: authors.length, analyzed, withPdf, citations, latestYear: years[0] || null },
    pdfDir
  }
}

export function publicPaper(paper, includeAnalysis = false) {
  const { searchText, analysis, ...base } = paper
  return includeAnalysis ? { ...base, analysis } : base
}
