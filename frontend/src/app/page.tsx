'use client'
import { useState, useEffect, useRef } from 'react'

const API = 'http://127.0.0.1:8000/api'

interface Matter {
  id: number
  title: string
  practice: string
  court: string
  query: string
}

interface CitationResult {
  citation: string
  status: 'VERIFIED' | 'REMOVED' | 'UNVERIFIED'
  case_name?: string
  reason?: string
  from_cache?: boolean
}

interface AnalysisResult {
  generic_text: string
  annotated_text: string
  section_changes: { old: string; new: string; new_act?: string }[]
  citations: CitationResult[]
  summary: {
    total: number
    verified: number
    removed: number
    unverified: number
  }
}

function AnimatedCounter({ value, color }: { value: number; color: string }) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    let start = 0
    const step = Math.ceil(value / 20)
    const timer = setInterval(() => {
      start += step
      if (start >= value) { setDisplay(value); clearInterval(timer) }
      else setDisplay(start)
    }, 40)
    return () => clearInterval(timer)
  }, [value])
  return <span className={color}>{display}</span>
}

export default function Home() {
  const [matters, setMatters] = useState<Matter[]>([])
  const [selectedMatter, setSelectedMatter] = useState<Matter | null>(null)
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [loadingStep, setLoadingStep] = useState(0)
  const [particles, setParticles] = useState<{x:number;y:number;s:number;o:number}[]>([])
  const resultsRef = useRef<HTMLDivElement>(null)

  const loadingSteps = [
    '⚙️  Normalizing law sections...',
    '🔍  Extracting citations via regex...',
    '🛡️  Running hallucination pre-filter...',
    '📡  Verifying against Indian Kanoon...',
    '✍️  Annotating AI response...',
  ]

  useEffect(() => {
    const pts = Array.from({length: 60}, () => ({
      x: Math.random() * 100,
      y: Math.random() * 100,
      s: Math.random() * 2 + 0.5,
      o: Math.random() * 0.4 + 0.1
    }))
    setParticles(pts)
    fetch(`${API}/matters`).then(r => r.json()).then(data => {
      setMatters(data)
      setSelectedMatter(data[0])
      setQuery(data[0].query)
    })
  }, [])

  useEffect(() => {
    if (!loading) return
    setLoadingStep(0)
    const interval = setInterval(() => {
      setLoadingStep(s => (s + 1) % loadingSteps.length)
    }, 1800)
    return () => clearInterval(interval)
  }, [loading])

  useEffect(() => {
    if (result && resultsRef.current) {
      setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: 'smooth' }), 100)
    }
  }, [result])

  const handleMatterChange = (id: string) => {
    const matter = matters.find(m => m.id === parseInt(id))
    if (matter) { setSelectedMatter(matter); setQuery(matter.query); setResult(null) }
  }

  const analyze = async () => {
    if (!selectedMatter) return
    setLoading(true); setResult(null)
    try {
      const res = await fetch(`${API}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ matter_id: selectedMatter.id, query })
      })
      setResult(await res.json())
    } catch { alert('Error connecting to backend') }
    setLoading(false)
  }

  const renderAnnotated = (text: string) => {
    return text.split('\n').map((line, i) => {
      if (line.includes('❌')) return (
        <p key={i} className="line-through text-red-400/60 my-1 px-2 py-0.5 bg-red-950/30 rounded border-l-2 border-red-500/40 text-xs leading-relaxed">{line}</p>
      )
      if (line.includes('✅')) return (
        <p key={i} className="text-emerald-300 my-1 px-2 py-0.5 bg-emerald-950/30 rounded border-l-2 border-emerald-500/60 text-xs leading-relaxed font-medium">{line}</p>
      )
      if (line.includes('⚠️')) return (
        <p key={i} className="text-amber-300 my-1 px-2 py-0.5 bg-amber-950/20 rounded border-l-2 border-amber-500/40 text-xs leading-relaxed">{line}</p>
      )
      if (line.startsWith('**') || line.startsWith('##') || line.startsWith('###')) return (
        <p key={i} className="text-slate-200 font-semibold my-2 text-xs leading-relaxed">{line.replace(/\*\*/g,'').replace(/#{1,3}/g,'')}</p>
      )
      return <p key={i} className="text-slate-400 my-0.5 text-xs leading-relaxed">{line}</p>
    })
  }

  const practiceColor = (p: string) => {
    if (p === 'Criminal') return 'text-red-400 bg-red-950/50 border-red-800/50'
    if (p === 'Corporate') return 'text-blue-400 bg-blue-950/50 border-blue-800/50'
    if (p === 'Property') return 'text-amber-400 bg-amber-950/50 border-amber-800/50'
    return 'text-purple-400 bg-purple-950/50 border-purple-800/50'
  }

  return (
    <main className="min-h-screen bg-[#020408] text-slate-100 overflow-x-hidden" style={{fontFamily:"'Georgia', 'Times New Roman', serif"}}>

      {/* Ambient background */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-blue-900/10 rounded-full blur-3xl" />
        <div className="absolute top-1/3 right-1/4 w-80 h-80 bg-indigo-900/8 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 left-1/3 w-64 h-64 bg-slate-800/10 rounded-full blur-3xl" />
        {particles.map((p, i) => (
          <div key={i} className="absolute rounded-full bg-blue-400"
            style={{left:`${p.x}%`,top:`${p.y}%`,width:`${p.s}px`,height:`${p.s}px`,opacity:p.o}} />
        ))}
        {/* Grid lines */}
        <div className="absolute inset-0" style={{
          backgroundImage: 'linear-gradient(rgba(148,163,184,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(148,163,184,0.03) 1px, transparent 1px)',
          backgroundSize: '60px 60px'
        }} />
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 py-10">

        {/* ── HERO HEADER ── */}
        <div className="text-center mb-14">
          <div className="inline-flex items-center gap-2 bg-slate-900/80 border border-slate-700/50 rounded-full px-4 py-1.5 mb-6 backdrop-blur-sm">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs text-slate-400 tracking-widest uppercase">Live System · Indian Kanoon API</span>
          </div>

          <h1 className="text-5xl font-bold text-white mb-3 tracking-tight" style={{fontFamily:"'Georgia', serif", letterSpacing:'-0.02em'}}>
            BRAHMO
            <span className="block text-2xl font-normal text-slate-400 mt-1 tracking-wide" style={{fontFamily:"'Georgia', serif"}}>
              Citation Safety Engine
            </span>
          </h1>

          <p className="text-slate-500 text-sm max-w-lg mx-auto leading-relaxed mt-4">
            Deterministic verification pipeline — runs after AI generates legal text.
            Database lookups and regex extraction, not AI reasoning.
          </p>

          {/* Pipeline visual */}
          <div className="flex items-center justify-center gap-1 mt-8 flex-wrap">
            {['Section\nNormalizer', 'Citation\nExtractor', 'Hallucination\nFilter', 'IK\nVerifier', 'Annotator'].map((step, i) => (
              <div key={i} className="flex items-center gap-1">
                <div className="bg-slate-900 border border-slate-700/60 rounded-lg px-3 py-2 text-center min-w-[80px] hover:border-blue-700/60 transition-colors">
                  <div className="text-blue-400 text-xs font-mono mb-0.5">{String(i+1).padStart(2,'0')}</div>
                  <div className="text-slate-300 text-[10px] leading-tight whitespace-pre-line">{step}</div>
                </div>
                {i < 4 && <div className="text-slate-600 text-xs">→</div>}
              </div>
            ))}
          </div>
        </div>

        {/* ── CONTROL PANEL ── */}
        <div className="bg-slate-900/60 backdrop-blur-md border border-slate-700/40 rounded-2xl p-6 mb-6 shadow-2xl">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">

            {/* Matter selector */}
            <div>
              <label className="text-[10px] text-slate-500 tracking-widest uppercase mb-2 block">Legal Matter</label>
              <div className="relative">
                <select
                  className="w-full bg-slate-800/80 text-slate-200 rounded-xl px-4 py-3 border border-slate-600/50 text-sm appearance-none cursor-pointer focus:outline-none focus:border-blue-500/70 transition-colors"
                  onChange={e => handleMatterChange(e.target.value)}
                >
                  {matters.map(m => (
                    <option key={m.id} value={m.id}>{m.title}</option>
                  ))}
                </select>
                <div className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 pointer-events-none">▾</div>
              </div>
              {selectedMatter && (
                <div className="flex gap-2 mt-2">
                  <span className={`text-[10px] px-2 py-0.5 rounded-full border ${practiceColor(selectedMatter.practice)}`}>
                    {selectedMatter.practice}
                  </span>
                  <span className="text-[10px] text-slate-500 px-2 py-0.5 rounded-full border border-slate-700">
                    {selectedMatter.court}
                  </span>
                </div>
              )}
            </div>

            {/* Query input */}
            <div>
              <label className="text-[10px] text-slate-500 tracking-widest uppercase mb-2 block">Legal Query</label>
              <textarea
                className="w-full bg-slate-800/80 text-slate-200 rounded-xl px-4 py-3 border border-slate-600/50 text-sm resize-none focus:outline-none focus:border-blue-500/70 transition-colors h-[72px]"
                value={query}
                onChange={e => setQuery(e.target.value)}
              />
            </div>
          </div>

          <button
            onClick={analyze}
            disabled={loading}
            className="relative w-full overflow-hidden rounded-xl py-3.5 font-semibold text-sm tracking-wide transition-all duration-300 disabled:opacity-60 group"
            style={{background: loading ? '#1e293b' : 'linear-gradient(135deg, #1d4ed8 0%, #1e40af 50%, #1d4ed8 100%)'}}
          >
            <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent translate-x-[-100%] group-hover:translate-x-[100%] transition-transform duration-700" />
            {loading ? (
              <span className="flex items-center justify-center gap-3">
                <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                <span className="text-slate-300">{loadingSteps[loadingStep]}</span>
              </span>
            ) : (
              <span className="flex items-center justify-center gap-2">
                <span>⚖️</span>
                <span>Analyze with Citation Verification</span>
              </span>
            )}
          </button>
        </div>

        {/* ── SECTION NORMALIZER BANNER ── */}
        {result?.section_changes && result.section_changes.length > 0 && (
          <div className="relative overflow-hidden bg-gradient-to-r from-amber-950/40 via-yellow-950/30 to-amber-950/40 border border-amber-700/40 rounded-2xl p-5 mb-6">
            <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-amber-500/50 to-transparent" />
            <div className="flex items-start gap-3">
              <div className="text-2xl">⚡</div>
              <div className="flex-1">
                <h3 className="text-amber-300 font-bold text-sm mb-1">Section Normalizer — Repealed Laws Auto-Converted</h3>
                <p className="text-amber-600/80 text-xs mb-3">
                  India replaced IPC → BNS, CrPC → BNSS, IEA → BSA on <strong className="text-amber-500">July 1, 2024</strong>.
                  BRAHMO converts before AI generation so output uses current law.
                </p>
                <div className="flex flex-wrap gap-3">
                  {result.section_changes.map((c, i) => (
                    <div key={i} className="flex items-center gap-2 bg-slate-900/60 rounded-xl px-3 py-2 border border-amber-800/30">
                      <span className="text-red-400 line-through text-xs font-mono">{c.old}</span>
                      <span className="text-amber-500 text-xs">→</span>
                      <span className="text-emerald-400 font-bold text-xs font-mono">{c.new}</span>
                      {c.new_act && <span className="text-slate-500 text-[10px]">({c.new_act})</span>}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ── SUMMARY CARDS ── */}
        {result && (
          <div ref={resultsRef} className="grid grid-cols-4 gap-3 mb-6">
            {[
              { label: 'Citations Found', value: result.summary.total, color: 'text-white', border: 'border-slate-700/50', bg: 'bg-slate-900/60', icon: '🔍' },
              { label: 'Verified', value: result.summary.verified, color: 'text-emerald-400', border: 'border-emerald-800/50', bg: 'bg-emerald-950/20', icon: '✅' },
              { label: 'Removed', value: result.summary.removed, color: 'text-red-400', border: 'border-red-800/50', bg: 'bg-red-950/20', icon: '❌' },
              { label: 'Unverified', value: result.summary.unverified, color: 'text-amber-400', border: 'border-amber-800/50', bg: 'bg-amber-950/20', icon: '⚠️' },
            ].map((card, i) => (
              <div key={i} className={`${card.bg} backdrop-blur border ${card.border} rounded-2xl p-4 text-center relative overflow-hidden`}>
                <div className="text-lg mb-1">{card.icon}</div>
                <div className={`text-3xl font-bold mb-1 ${card.color}`}>
                  <AnimatedCounter value={card.value} color={card.color} />
                </div>
                <div className="text-[10px] text-slate-500 uppercase tracking-widest">{card.label}</div>
              </div>
            ))}
          </div>
        )}

        {/* ── SIDE BY SIDE ── */}
        {result && (
          <div className="grid grid-cols-2 gap-4 mb-6">

            {/* Generic AI */}
            <div className="bg-slate-900/40 border border-slate-700/30 rounded-2xl overflow-hidden">
              <div className="flex items-center gap-2 px-4 py-3 border-b border-slate-700/30 bg-slate-800/30">
                <div className="w-2.5 h-2.5 rounded-full bg-red-500/70" />
                <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/70" />
                <div className="w-2.5 h-2.5 rounded-full bg-green-500/70" />
                <span className="ml-2 text-xs text-slate-500 font-mono tracking-wide">GENERIC AI — Unverified Output</span>
                <div className="ml-auto flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
                  <span className="text-[10px] text-red-400">UNSAFE</span>
                </div>
              </div>
              <div className="p-4 h-[500px] overflow-y-auto scrollbar-thin">
                {result.generic_text.split('\n').map((line, i) => (
                  <p key={i} className="text-slate-400 text-xs leading-relaxed my-0.5">{line}</p>
                ))}
              </div>
            </div>

            {/* BRAHMO verified */}
            <div className="bg-slate-900/40 border border-blue-700/30 rounded-2xl overflow-hidden shadow-lg shadow-blue-950/20">
              <div className="flex items-center gap-2 px-4 py-3 border-b border-blue-700/20 bg-blue-950/20">
                <div className="w-2.5 h-2.5 rounded-full bg-red-500/70" />
                <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/70" />
                <div className="w-2.5 h-2.5 rounded-full bg-green-500/70" />
                <span className="ml-2 text-xs text-blue-400 font-mono tracking-wide">BRAHMO — Citation Verified</span>
                <div className="ml-auto flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  <span className="text-[10px] text-emerald-400">SAFE</span>
                </div>
              </div>
              <div className="p-4 h-[500px] overflow-y-auto scrollbar-thin">
                {renderAnnotated(result.annotated_text)}
              </div>
            </div>
          </div>
        )}

        {/* ── CITATION REPORT ── */}
        {result && result.citations.length > 0 && (
          <div className="bg-slate-900/40 backdrop-blur border border-slate-700/30 rounded-2xl overflow-hidden mb-6">
            <div className="px-6 py-4 border-b border-slate-700/30 bg-slate-800/20 flex items-center justify-between">
              <h3 className="font-bold text-slate-200 text-sm tracking-wide">📋 Citation Verification Report</h3>
              <span className="text-xs text-slate-500 font-mono">
                {result.citations.length} citations · Indian Kanoon API
              </span>
            </div>
            <div className="divide-y divide-slate-800/50">
              {result.citations.map((c, i) => (
                <div key={i} className={`flex items-start justify-between px-6 py-4 transition-colors hover:bg-slate-800/20 ${
                  c.status === 'VERIFIED' ? 'border-l-2 border-emerald-500/50' :
                  c.status === 'REMOVED' ? 'border-l-2 border-red-500/50' :
                  'border-l-2 border-amber-500/30'
                }`}>
                  <div className="flex items-start gap-3">
                    <span className="text-lg mt-0.5">
                      {c.status === 'VERIFIED' ? '✅' : c.status === 'REMOVED' ? '❌' : '⚠️'}
                    </span>
                    <div>
                      <span className="font-mono text-sm text-slate-200">{c.citation}</span>
                      {c.case_name && (
                        <p className="text-xs text-slate-500 mt-0.5 max-w-md" dangerouslySetInnerHTML={{__html: c.case_name}} />
                      )}
                      {c.reason && <p className="text-xs text-red-400 mt-0.5">{c.reason}</p>}
                      {c.from_cache && <span className="text-[10px] text-slate-600 font-mono">· from cache</span>}
                    </div>
                  </div>
                  <span className={`text-xs font-bold font-mono tracking-widest px-3 py-1 rounded-full border ${
                    c.status === 'VERIFIED' ? 'text-emerald-400 border-emerald-800/50 bg-emerald-950/30' :
                    c.status === 'REMOVED' ? 'text-red-400 border-red-800/50 bg-red-950/30' :
                    'text-amber-400 border-amber-800/50 bg-amber-950/30'
                  }`}>
                    {c.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="text-center text-slate-700 text-xs py-4 font-mono">
          BRAHMO · Patent Pending USPTO #74841377 · Astroum AI · Hyderabad
        </div>
      </div>
    </main>
  )
}
