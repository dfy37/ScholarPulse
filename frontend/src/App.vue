<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  BarChart3, BookOpen, Bot, Check, ChevronLeft, ChevronRight, CircleDot,
  Building2, ExternalLink, FileText, Filter, FlaskConical, Library, Menu, Network, Search, Users, X
} from 'lucide-vue-next'

const currentView = ref('papers')
const stats = ref(null)
const filters = ref({ years: [], venues: [] })
const papers = ref([])
const authors = ref([])
const authorTotal = ref(0)
const authorInstitutions = ref([])
const authorLoading = ref(false)
const hiddenAuthors = ref([])
const pagination = ref({ page: 1, pages: 1, total: 0, limit: 20 })
const loading = ref(true)
const error = ref('')
const selected = ref(null)
const detailLoading = ref(false)
const mobileFilters = ref(false)
const activeTab = ref('overview')
const query = reactive({ q: '', year: '', analyzed: '', pdf: '', sort: 'recent', page: 1 })
const authorQuery = reactive({ q: '', institution: '', sort: 'papers' })
let searchTimer

const visibleAuthorCount = computed(() => Math.max(0, (stats.value?.authors || 0) - hiddenAuthors.value.length))
const isAuthorVisible = (name) => !hiddenAuthors.value.includes(name)

const pages = computed(() => {
  const current = pagination.value.page
  const last = pagination.value.pages
  const start = Math.max(1, Math.min(current - 2, last - 4))
  return Array.from({ length: Math.min(5, last) }, (_, index) => start + index)
})

const formatNumber = (value) => new Intl.NumberFormat('zh-CN', { notation: value > 99999 ? 'compact' : 'standard' }).format(value || 0)
const authorNames = (paper) => (paper.authors || []).map((author) => author.name).join(', ')
const abstract = (paper) => paper.abstract || paper.filter_reason || '暂无摘要。'
const arxivUrl = (paper) => paper.externalIds?.ArXiv ? `https://arxiv.org/abs/${paper.externalIds.ArXiv}` : null
const doiUrl = (paper) => paper.externalIds?.DOI ? `https://doi.org/${paper.externalIds.DOI}` : null

async function loadStats() {
  const response = await fetch('/api/stats')
  if (!response.ok) throw new Error('统计数据加载失败')
  const data = await response.json()
  stats.value = data.stats
  filters.value = data.filters
}

async function loadPapers() {
  loading.value = true
  error.value = ''
  const params = new URLSearchParams()
  Object.entries(query).forEach(([key, value]) => value !== '' && params.set(key, value))
  params.set('limit', '20')
  if (hiddenAuthors.value.length) params.set('excludedAuthors', hiddenAuthors.value.join(','))
  try {
    const response = await fetch(`/api/papers?${params}`)
    if (!response.ok) throw new Error('论文列表加载失败')
    const data = await response.json()
    papers.value = data.items
    pagination.value = data.pagination
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function loadAuthors() {
  authorLoading.value = true
  error.value = ''
  const params = new URLSearchParams()
  Object.entries(authorQuery).forEach(([key, value]) => value && params.set(key, value))
  try {
    const response = await fetch(`/api/authors?${params}`)
    if (!response.ok) throw new Error('作者列表加载失败')
    const data = await response.json()
    authors.value = data.items
    authorTotal.value = data.total
    authorInstitutions.value = data.institutions
  } catch (err) {
    error.value = err.message
  } finally {
    authorLoading.value = false
  }
}

function saveAuthorVisibility() {
  localStorage.setItem('scholarpulse.hiddenAuthors', JSON.stringify(hiddenAuthors.value))
  query.page = 1
  loadPapers()
}

function toggleAuthor(name) {
  hiddenAuthors.value = isAuthorVisible(name)
    ? [...hiddenAuthors.value, name]
    : hiddenAuthors.value.filter((item) => item !== name)
  saveAuthorVisibility()
}

function showAllAuthors() {
  hiddenAuthors.value = []
  saveAuthorVisibility()
}

function hideFilteredAuthors() {
  const names = authors.value.map((author) => author.name)
  hiddenAuthors.value = [...new Set([...hiddenAuthors.value, ...names])]
  saveAuthorVisibility()
}

function showFilteredAuthors() {
  const names = new Set(authors.value.map((author) => author.name))
  hiddenAuthors.value = hiddenAuthors.value.filter((name) => !names.has(name))
  saveAuthorVisibility()
}

function switchView(view) {
  currentView.value = view
  mobileFilters.value = false
  if (view === 'authors' && !authors.value.length) loadAuthors()
}

async function openPaper(paper) {
  selected.value = paper
  activeTab.value = 'overview'
  detailLoading.value = true
  document.body.classList.add('drawer-open')
  try {
    const response = await fetch(`/api/papers/${encodeURIComponent(paper.id)}`)
    if (!response.ok) throw new Error('论文详情加载失败')
    selected.value = await response.json()
  } finally {
    detailLoading.value = false
  }
}

function closePaper() {
  selected.value = null
  document.body.classList.remove('drawer-open')
}

function resetFilters() {
  Object.assign(query, { q: '', year: '', analyzed: '', pdf: '', sort: 'recent', page: 1 })
}

function setPage(page) {
  query.page = page
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

watch(() => [query.year, query.analyzed, query.pdf, query.sort], () => {
  query.page = 1
  loadPapers()
})
watch(() => query.page, loadPapers)
watch(() => query.q, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    query.page = 1
    loadPapers()
  }, 350)
})
watch(() => [authorQuery.institution, authorQuery.sort], loadAuthors)
watch(() => authorQuery.q, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadAuthors, 300)
})

onMounted(async () => {
  try {
    const saved = JSON.parse(localStorage.getItem('scholarpulse.hiddenAuthors') || '[]')
    hiddenAuthors.value = Array.isArray(saved) ? saved : []
    await Promise.all([loadStats(), loadAuthors(), loadPapers()])
  } catch (err) {
    error.value = err.message
  }
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand-block">
        <button class="icon-button mobile-only" title="筛选" @click="mobileFilters = true"><Menu :size="20" /></button>
        <div class="brand-mark"><CircleDot :size="22" /></div>
        <div>
          <div class="brand-name">ScholarPulse</div>
          <div class="brand-subtitle">AI for Social Science</div>
        </div>
      </div>
      <nav class="main-nav" aria-label="主导航">
        <button :class="{ active: currentView === 'papers' }" @click="switchView('papers')"><Library :size="16" />论文</button>
        <button :class="{ active: currentView === 'authors' }" @click="switchView('authors')"><Users :size="16" />作者</button>
      </nav>
      <div class="header-stats" v-if="stats">
        <span><strong>{{ formatNumber(stats.total) }}</strong> 篇论文</span>
        <span><strong>{{ formatNumber(stats.analyzed) }}</strong> 篇深度解析</span>
        <span><strong>{{ formatNumber(stats.withPdf) }}</strong> 份本地全文</span>
      </div>
    </header>

    <main v-if="currentView === 'papers'" class="workspace">
      <aside class="sidebar" :class="{ open: mobileFilters }">
        <div class="sidebar-head mobile-only">
          <strong>筛选论文</strong>
          <button class="icon-button" title="关闭" @click="mobileFilters = false"><X :size="19" /></button>
        </div>
        <section class="filter-section search-section">
          <label for="paper-search">检索</label>
          <div class="search-box">
            <Search :size="17" />
            <input id="paper-search" v-model="query.q" placeholder="标题、作者、摘要、方法..." />
            <button v-if="query.q" class="clear-search" title="清空" @click="query.q = ''"><X :size="15" /></button>
          </div>
        </section>

        <section class="filter-section">
          <label for="sort">排序</label>
          <select id="sort" v-model="query.sort">
            <option value="recent">最新发表</option>
            <option value="citations">引用最多</option>
            <option value="title">标题 A-Z</option>
          </select>
        </section>

        <section class="filter-section">
          <label for="year">发表年份</label>
          <select id="year" v-model="query.year">
            <option value="">全部年份</option>
            <option v-for="year in filters.years" :key="year" :value="year">{{ year }}</option>
          </select>
        </section>

        <section class="filter-section">
          <span class="filter-label">数据状态</span>
          <label class="check-row">
            <input v-model="query.analyzed" type="checkbox" true-value="true" false-value="" />
            <span class="check-icon"><Check :size="13" /></span>
            已完成深度解析
          </label>
          <label class="check-row">
            <input v-model="query.pdf" type="checkbox" true-value="true" false-value="" />
            <span class="check-icon"><Check :size="13" /></span>
            有本地 PDF
          </label>
        </section>

        <button class="reset-button" @click="resetFilters">重置筛选</button>

        <section class="sidebar-summary" v-if="stats">
          <div class="summary-title"><BarChart3 :size="16" /> 数据概览</div>
          <dl>
            <div><dt>显示作者</dt><dd>{{ visibleAuthorCount }} / {{ stats.authors }}</dd></div>
            <div><dt>论文总量</dt><dd>{{ formatNumber(stats.total) }}</dd></div>
            <div><dt>累计引用</dt><dd>{{ formatNumber(stats.citations) }}</dd></div>
            <div><dt>最新年份</dt><dd>{{ stats.latestYear }}</dd></div>
          </dl>
        </section>
      </aside>
      <div v-if="mobileFilters" class="sidebar-backdrop" @click="mobileFilters = false"></div>

      <section class="paper-feed">
        <div class="feed-head">
          <div>
            <div class="eyebrow">文献库</div>
            <h1>个体模拟与计算社会科学</h1>
            <p>追踪使用人工智能研究人类行为、社会互动与治理问题的论文。</p>
          </div>
          <button class="filter-button mobile-only" @click="mobileFilters = true"><Filter :size="17" />筛选</button>
        </div>

        <div class="result-bar">
          <span>找到 <strong>{{ formatNumber(pagination.total) }}</strong> 篇论文</span>
          <span class="page-indicator">第 {{ pagination.page }} / {{ pagination.pages }} 页</span>
        </div>

        <div v-if="loading" class="loading-list">
          <div v-for="n in 7" :key="n" class="paper-skeleton"><span></span><span></span><span></span></div>
        </div>
        <div v-else-if="error" class="empty-state"><strong>{{ error }}</strong><button @click="loadPapers">重新加载</button></div>
        <div v-else-if="!papers.length" class="empty-state"><Search :size="28" /><strong>没有匹配的论文</strong><span>尝试减少筛选条件或更换关键词。</span></div>

        <article v-for="(paper, index) in papers" v-else :key="paper.id" class="paper-row" @click="openPaper(paper)">
          <div class="paper-index">{{ (pagination.page - 1) * pagination.limit + index + 1 }}</div>
          <div class="paper-content">
            <div class="paper-title-line">
              <h2>{{ paper.title }}</h2>
              <span v-if="paper.analyzed" class="status-tag analyzed"><Bot :size="13" />已解析</span>
              <span v-if="paper.pdfFile" class="status-tag"><FileText :size="13" />PDF</span>
            </div>
            <div class="paper-authors">{{ authorNames(paper) || '作者信息缺失' }}</div>
            <p class="paper-abstract">{{ abstract(paper) }}</p>
            <div class="paper-meta">
              <span>{{ paper.venue || '未注明来源' }}</span>
              <span>{{ paper.publicationDate || paper.year || '日期未知' }}</span>
              <span>{{ formatNumber(paper.citationCount) }} 次引用</span>
              <span v-if="paper.externalIds?.ArXiv">arXiv:{{ paper.externalIds.ArXiv }}</span>
            </div>
          </div>
          <ChevronRight class="row-arrow" :size="20" />
        </article>

        <nav v-if="pagination.pages > 1" class="pagination" aria-label="论文分页">
          <button class="page-button" :disabled="pagination.page === 1" title="上一页" @click="setPage(pagination.page - 1)"><ChevronLeft :size="18" /></button>
          <button v-for="page in pages" :key="page" class="page-button" :class="{ active: page === pagination.page }" @click="setPage(page)">{{ page }}</button>
          <button class="page-button" :disabled="pagination.page === pagination.pages" title="下一页" @click="setPage(pagination.page + 1)"><ChevronRight :size="18" /></button>
        </nav>
      </section>
    </main>

    <main v-else class="author-workspace">
      <section class="author-head">
        <div>
          <div class="eyebrow">作者库</div>
          <h1>跟踪作者</h1>
          <p>当前名单中的研究者、机构归属与本地论文覆盖情况。</p>
        </div>
        <div class="author-count"><strong>{{ visibleAuthorCount }}</strong><span>/ {{ stats?.authors || authorTotal }} 位显示</span></div>
      </section>

      <section class="author-controls">
        <div class="search-box author-search">
          <Search :size="17" />
          <input v-model="authorQuery.q" placeholder="搜索姓名、单位或 OpenAlex ID" />
          <button v-if="authorQuery.q" class="clear-search" title="清空" @click="authorQuery.q = ''"><X :size="15" /></button>
        </div>
        <select v-model="authorQuery.institution" aria-label="筛选单位">
          <option value="">全部单位</option>
          <option v-for="institution in authorInstitutions" :key="institution" :value="institution">{{ institution }}</option>
        </select>
        <select v-model="authorQuery.sort" aria-label="作者排序">
          <option value="papers">本地论文最多</option>
          <option value="works">OpenAlex 论文最多</option>
          <option value="name">姓名 A-Z</option>
        </select>
        <div class="author-bulk-actions">
          <button @click="showFilteredAuthors">勾选当前</button>
          <button @click="hideFilteredAuthors">取消当前</button>
          <button v-if="hiddenAuthors.length" @click="showAllAuthors">恢复全部</button>
        </div>
      </section>

      <div v-if="authorLoading" class="author-loading">正在加载作者...</div>
      <div v-else-if="error" class="empty-state"><strong>{{ error }}</strong><button @click="loadAuthors">重新加载</button></div>
      <div v-else-if="!authors.length" class="empty-state"><Users :size="28" /><strong>没有匹配的作者</strong></div>
      <section v-else class="author-table" aria-label="作者列表">
        <div class="author-table-head"><span>显示</span><span>作者</span><span>单位</span><span>本地论文</span><span>OpenAlex Works</span><span>标识</span></div>
        <article v-for="author in authors" :key="`${author.id}:${author.name}:${author.institution}`" class="author-row" :class="{ muted: !isAuthorVisible(author.name) }">
          <label class="author-toggle" :title="isAuthorVisible(author.name) ? '隐藏该作者的论文' : '显示该作者的论文'">
            <input type="checkbox" :checked="isAuthorVisible(author.name)" @change="toggleAuthor(author.name)" />
            <span class="check-icon"><Check :size="13" /></span>
          </label>
          <div class="author-identity">
            <div class="author-avatar">{{ author.name.slice(0, 1).toUpperCase() }}</div>
            <div><strong>{{ author.name }}</strong><span v-if="author.openalexName !== author.name">{{ author.openalexName }}</span></div>
          </div>
          <div class="author-affiliation"><Building2 :size="15" /><span>{{ author.affiliations.join(' · ') || '单位信息缺失' }}</span></div>
          <div class="author-number"><strong>{{ author.paperCount }}</strong><span>篇收录</span></div>
          <div class="author-number"><strong>{{ author.worksCount }}</strong><span>篇记录</span></div>
          <div class="author-ids">
            <a v-for="id in author.authorIds" :key="id" :href="`https://openalex.org/${id}`" target="_blank">{{ id }}<ExternalLink :size="12" /></a>
            <span v-if="author.ambiguous" class="status-tag">待核验</span>
          </div>
        </article>
      </section>
    </main>

    <div v-if="selected" class="drawer-backdrop" @click="closePaper"></div>
    <aside v-if="selected" class="detail-drawer">
      <div class="drawer-toolbar">
        <span>论文详情</span>
        <button class="icon-button" title="关闭" @click="closePaper"><X :size="20" /></button>
      </div>
      <div class="drawer-scroll">
        <div class="detail-heading">
          <div class="detail-kicker">{{ selected.venue || 'Research paper' }} · {{ selected.year || 'N/A' }}</div>
          <h2>{{ selected.title }}</h2>
          <div class="detail-authors">{{ authorNames(selected) }}</div>
          <div class="detail-actions">
            <a v-if="selected.pdfFile" class="primary-action" :href="`/api/pdfs/${encodeURIComponent(selected.pdfFile)}`" target="_blank"><FileText :size="16" />阅读 PDF</a>
            <a v-if="arxivUrl(selected)" class="secondary-action" :href="arxivUrl(selected)" target="_blank">arXiv <ExternalLink :size="14" /></a>
            <a v-else-if="doiUrl(selected)" class="secondary-action" :href="doiUrl(selected)" target="_blank">DOI <ExternalLink :size="14" /></a>
          </div>
        </div>

        <div class="detail-tabs" role="tablist">
          <button :class="{ active: activeTab === 'overview' }" @click="activeTab = 'overview'"><BookOpen :size="16" />概览</button>
          <button :disabled="!selected.analysis?.research" :class="{ active: activeTab === 'research' }" @click="activeTab = 'research'"><FlaskConical :size="16" />研究问题</button>
          <button :disabled="!selected.analysis?.theory" :class="{ active: activeTab === 'theory' }" @click="activeTab = 'theory'"><Network :size="16" />理论模型</button>
          <button :disabled="!selected.analysis?.algorithm" :class="{ active: activeTab === 'algorithm' }" @click="activeTab = 'algorithm'"><Bot :size="16" />方法</button>
        </div>

        <div v-if="detailLoading" class="detail-loading">正在加载分析数据...</div>
        <div v-else class="detail-body">
          <template v-if="activeTab === 'overview'">
            <section><h3>摘要</h3><p>{{ selected.abstract || '暂无摘要。' }}</p></section>
            <section><h3>筛选依据</h3><p>{{ selected.filter_reason }}</p></section>
            <section class="fact-grid">
              <div><span>引用</span><strong>{{ formatNumber(selected.citationCount) }}</strong></div>
              <div><span>发表时间</span><strong>{{ selected.publicationDate || selected.year }}</strong></div>
              <div><span>分析模型</span><strong>{{ selected.filter_model || 'N/A' }}</strong></div>
              <div><span>数据来源</span><strong>{{ selected.source || 'OpenAlex' }}</strong></div>
            </section>
          </template>
          <template v-else-if="activeTab === 'research'">
            <section><h3>核心研究问题与发现</h3><p class="long-form">{{ selected.analysis.research.summary }}</p></section>
          </template>
          <template v-else-if="activeTab === 'theory'">
            <section class="analysis-label"><span>理论使用</span><strong>{{ selected.analysis.theory.has_theory ? selected.analysis.theory.theory_name || '是' : '未使用明确理论' }}</strong></section>
            <section><h3>理论是什么</h3><p>{{ selected.analysis.theory.q1_what_theory }}</p></section>
            <section><h3>如何应用</h3><p>{{ selected.analysis.theory.q2_how_applied }}</p></section>
            <section><h3>揭示的不足</h3><p>{{ selected.analysis.theory.q3_what_deficiency }}</p></section>
          </template>
          <template v-else-if="activeTab === 'algorithm'">
            <section class="method-meta"><span>{{ selected.analysis.algorithm.param_type }}</span><span>{{ selected.analysis.algorithm.agent_setup }}</span></section>
            <section><h3>方法标签</h3><div class="method-list"><span v-for="method in selected.analysis.algorithm.methods" :key="method">{{ method }}</span></div></section>
            <section><h3>算法与参数方式</h3><p>{{ selected.analysis.algorithm.q1_what_algo }}</p></section>
            <section><h3>实现过程</h3><p>{{ selected.analysis.algorithm.q2_how_implemented }}</p></section>
          </template>
        </div>
      </div>
    </aside>
  </div>
</template>
