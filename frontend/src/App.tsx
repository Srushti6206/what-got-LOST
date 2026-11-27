import { useEffect, useRef, useState } from 'react'
import { ArrowRight, AudioLines, BookOpen, Check, ChevronDown, CircleHelp, Clock3, Languages, Lightbulb, Mic, MicOff, RotateCcw, Sparkles, Volume2 } from 'lucide-react'
import { createSpokenFeedback, EMPTY_RECOVERY_MESSAGE } from './speech'
import { analyzePayload, retryPayload, SUPPORTED_TOPICS, type TopicId } from './topics'

type ConceptStatus = 'preserved' | 'missing' | 'not_introduced' | 'added_in_english' | 'partially_preserved' | 'distorted'
type AnalysisConcept = { key: string; concept: string; status: ConceptStatus; explanation: string }
type RetryOutcome = 'successful' | 'partially_communicated' | 'still_missing'
type RetryResult = { outcome: RetryOutcome; copied_example: boolean; message: string }
type RetryGuide = { concept_key: string; concept: string; original_context: string; explanation: string; example_sentence: string; result: RetryResult | null }
type Analysis = { score: number; missing: string[]; shared: string[]; feedback: string; concepts?: AnalysisConcept[] }
type SpeechRecognitionResult = { results: ArrayLike<{ 0: { transcript: string }; isFinal: boolean }> }
type SpeechRecognitionLike = { lang: string; interimResults: boolean; onresult: ((event: SpeechRecognitionResult) => void) | null; onerror: (() => void) | null; onend: (() => void) | null; start: () => void; stop: () => void }
type SpeechRecognitionConstructor = new () => SpeechRecognitionLike

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const demoHinglish = 'Normalisation ka main purpose database mein duplicate data ko reduce karna hota hai. Agar same information multiple places pe store hogi toh update anomaly ho sakti hai.'
const demoEnglish = 'Normalisation is a process of organising data in a database. It helps structure tables properly.'
const acidDemoHinglish = 'Atomicity mein transaction all or nothing hota hai. Consistency mein transaction constraints follow karke valid state rakhta hai. Isolation mein concurrent transactions one at a time jaise run hote hain. Durability mein committed changes crash ke baad bhi saved rehte hain.'
const acidDemoEnglish = 'A transaction is all-or-nothing. Transactions satisfy database constraints and leave a valid state. Concurrent transactions behave as if they run one at a time. Committed transactions persist after a crash.'
const conceptStatusLabel: Record<ConceptStatus, string> = { preserved: 'Preserved', missing: 'Missing from English', not_introduced: 'Not introduced', added_in_english: 'Added in English', partially_preserved: 'Partially preserved', distorted: 'Distorted' }

function TopicSelection({ onSelect }: { onSelect: (topic: TopicId) => void }) {
  return <div className="topic-selection">
    <p className="topic-selection-intro">These are the topics currently supported. Choose one to start a focused practice session.</p>
    <div className="cards">{SUPPORTED_TOPICS.map(topic => <button type="button" className={`explain-card topic-card topic-${topic.id}`} key={topic.id} onClick={() => onSelect(topic.id)}>
      <div className="card-top"><div className="card-title"><span className="card-icon blue"><BookOpen size={17}/></span><div><h3>{topic.name}</h3><p>Supported practice topic</p></div></div><ArrowRight size={16}/></div>
      <p className="topic-description">{topic.description}</p>
    </button>)}</div>
  </div>
}

function RetryPanel({ concepts, originalHinglish, topic }: { concepts: AnalysisConcept[]; originalHinglish: string; topic: TopicId }) {
  const [guide, setGuide] = useState<RetryGuide | null>(null)
  const [answer, setAnswer] = useState('')
  const [busy, setBusy] = useState(false)
  const [listening, setListening] = useState(false)
  const [notice, setNotice] = useState('')
  const recognizer = useRef<SpeechRecognitionLike | null>(null)
  const choices = concepts.filter(item => item.status === 'missing' || item.status === 'not_introduced' || item.status === 'partially_preserved')

  useEffect(() => () => recognizer.current?.stop(), [])

  const selectConcept = async (concept: AnalysisConcept) => {
    setBusy(true); setNotice(''); setAnswer(''); setGuide(null)
    try {
      const response = await fetch(`${API_URL}/retry`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(retryPayload(topic, concept.key, originalHinglish)) })
      if (!response.ok) throw Error('Could not load the concept refresher')
      setGuide(await response.json())
    } catch { setNotice('The concept refresher is unavailable right now. Try selecting the idea again.') }
    finally { setBusy(false) }
  }

  const startRetryListening = () => {
    const SpeechRecognition = (window as unknown as { SpeechRecognition?: SpeechRecognitionConstructor; webkitSpeechRecognition?: SpeechRecognitionConstructor }).SpeechRecognition ?? (window as unknown as { webkitSpeechRecognition?: SpeechRecognitionConstructor }).webkitSpeechRecognition
    if (!SpeechRecognition) { setNotice('Speech recognition is not supported in this browser. You can type your retry instead.'); return }
    recognizer.current?.stop()
    const instance = new SpeechRecognition()
    instance.lang = 'en-IN'
    instance.interimResults = true
    instance.onresult = event => { setAnswer(Array.from(event.results).map(result => result[0].transcript).join('')); setNotice('') }
    instance.onerror = () => { setListening(false); setNotice('Could not access speech input. Check microphone permission or type your retry.') }
    instance.onend = () => setListening(false)
    recognizer.current = instance
    setNotice(''); setListening(true); instance.start()
  }

  const checkRetry = async () => {
    if (!guide || !answer.trim()) return
    setBusy(true); setNotice('')
    try {
      const response = await fetch(`${API_URL}/retry`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(retryPayload(topic, guide.concept_key, originalHinglish, answer)) })
      if (!response.ok) throw Error('Could not check the retry')
      const data: RetryGuide = await response.json()
      setGuide(data)
    } catch { setNotice('The retry checker is unavailable right now. Please try again.') }
    finally { setBusy(false) }
  }

  if (!choices.length) return null

  return <section className="retry-panel" aria-label="Recovery and retry">
    <div className="retry-heading"><div><span className="section-kicker">ONE MORE TRY</span><h3>Bring an idea across</h3></div><span className="retry-hint">Choose an idea to revisit</span></div>
    <div className="retry-choices">{choices.map(item => <button className={`retry-choice recovery-${item.status} ${guide?.concept_key === item.key ? 'selected' : ''}`} key={item.key} onClick={() => selectConcept(item)} disabled={busy}>{item.concept}<span>{item.status === 'partially_preserved' ? 'Partial' : item.status === 'not_introduced' ? 'Not introduced' : 'Missing'}</span></button>)}</div>
    {guide && <div className="retry-workspace">
      <div className="retry-context"><span className="retry-label">From your first explanation</span><p>“{guide.original_context}”</p></div>
      <div className="retry-guide"><span className="retry-label">A quick refresher · {guide.concept}</span><p>{guide.explanation}</p><div className="retry-example"><span className="retry-label">Example in English</span><p>{guide.example_sentence}</p></div></div>
      <label className="retry-label" htmlFor="retry-answer">Now explain it in your own words</label>
      <textarea id="retry-answer" className="retry-textarea" value={answer} onChange={event => { setAnswer(event.target.value); setGuide(current => current ? { ...current, result: null } : current) }} placeholder="Try the idea again. You can type in English, Roman Hinglish or Hindi script…"/>
      <div className="retry-actions"><button className={`mic-button ${listening ? 'recording' : ''}`} onClick={() => listening ? recognizer.current?.stop() : startRetryListening()}>{listening ? <MicOff size={15}/> : <Mic size={15}/>}<span>{listening ? 'Stop' : 'Speak'}</span></button><button className="compare-button" onClick={checkRetry} disabled={busy || !answer.trim()}>{busy ? 'Checking…' : 'Check My Retry'}{!busy && <ArrowRight size={16}/>}</button></div>
      {notice && <div className="notice" role="status">{notice}</div>}
      {guide.result && <div className={`retry-result ${guide.result.outcome}`} role="status"><span className="retry-outcome">{guide.result.outcome === 'successful' ? 'Successfully communicated' : guide.result.outcome === 'partially_communicated' ? 'Partially communicated' : 'Still missing'}</span><p>{guide.result.message}</p></div>}
    </div>}
  </section>
}

function App() {
  const [topic, setTopic] = useState<TopicId | null>(null)
  const [hinglish, setHinglish] = useState('')
  const [english, setEnglish] = useState('')
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [busy, setBusy] = useState(false)
  const [listening, setListening] = useState<'hinglish' | 'english' | null>(null)
  const [apiStatus, setApiStatus] = useState<'checking' | 'ready' | 'offline'>('checking')
  const [notice, setNotice] = useState('')
  const recognizer = useRef<SpeechRecognitionLike | null>(null)
  const spokenResults = useRef<SpeechSynthesisUtterance | null>(null)
  const analysisRun = useRef(0)

  useEffect(() => { fetch(`${API_URL}/health`).then(r => { if (!r.ok) throw Error(); return r.json() }).then(() => setApiStatus('ready')).catch(() => setApiStatus('offline')) }, [])
  useEffect(() => () => recognizer.current?.stop(), [])
  useEffect(() => () => {
    window.speechSynthesis?.cancel()
    spokenResults.current = null
  }, [])

  const startListening = (field: 'hinglish' | 'english') => {
    const SpeechRecognition = (window as unknown as { SpeechRecognition?: SpeechRecognitionConstructor; webkitSpeechRecognition?: SpeechRecognitionConstructor }).SpeechRecognition ?? (window as unknown as { webkitSpeechRecognition?: SpeechRecognitionConstructor }).webkitSpeechRecognition
    if (!SpeechRecognition) { setNotice('Speech recognition is not supported in this browser. You can type or edit your explanation instead.'); return }
    recognizer.current?.stop()
    const instance = new SpeechRecognition()
    instance.lang = field === 'hinglish' ? 'hi-IN' : 'en-IN'
    instance.interimResults = true
    instance.onresult = event => {
      const text = Array.from(event.results).map(result => result[0].transcript).join('')
      field === 'hinglish' ? setHinglish(text) : setEnglish(text)
    }
    instance.onerror = () => { setListening(null); setNotice('Could not access speech input. Check microphone permission or type your explanation.') }
    instance.onend = () => setListening(null)
    recognizer.current = instance
    setNotice(''); setListening(field); instance.start()
  }

  const analyze = async () => {
    if (!topic) return
    const run = ++analysisRun.current
    setBusy(true); setNotice('')
    try {
      const response = await fetch(`${API_URL}/analyze`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(analyzePayload(topic, hinglish, english)) })
      if (!response.ok) throw Error('Analysis request failed')
      const result: Analysis = await response.json()
      if (run === analysisRun.current) setAnalysis(result)
    } catch { if (run === analysisRun.current) setNotice('The learning coach is unavailable right now. Start the backend and try again.') }
    finally { if (run === analysisRun.current) setBusy(false) }
  }

  const tryDemo = () => {
    setHinglish(topic === 'acid_properties' ? acidDemoHinglish : demoHinglish)
    setEnglish(topic === 'acid_properties' ? acidDemoEnglish : demoEnglish)
    setAnalysis(null)
    setNotice('Demo explanations loaded. Press Compare explanations to see the feedback.')
  }
  const reset = () => { setHinglish(''); setEnglish(''); setAnalysis(null); setNotice('') }
  const changeTopic = () => {
    analysisRun.current += 1
    recognizer.current?.stop()
    setListening(null)
    window.speechSynthesis?.cancel()
    spokenResults.current = null
    setTopic(null)
    setBusy(false)
    setHinglish(''); setEnglish(''); setAnalysis(null); setNotice('')
  }
  const speak = () => {
    if (!analysis) return
    if (!('speechSynthesis' in window)) { setNotice('Spoken responses are not supported in this browser.'); return }
    if (spokenResults.current) {
      window.speechSynthesis.cancel()
      spokenResults.current = null
      return
    }
    const utterance = new SpeechSynthesisUtterance(createSpokenFeedback(analysis))
    utterance.onend = () => { if (spokenResults.current === utterance) spokenResults.current = null }
    utterance.onerror = () => { if (spokenResults.current === utterance) spokenResults.current = null }
    spokenResults.current = utterance
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(utterance)
  }

  return <div className="app-shell">
    <header className="topbar"><a className="brand" href="#top" aria-label="What Got Lost home"><span className="brand-mark"><AudioLines size={19}/></span><span>What Got Lost<span className="brand-dot">?</span></span></a><div className="top-right"><span className="beta-pill">BETA</span><button className="icon-button help-button" aria-label="About this demo" title="A friendly coach for the ideas that got lost in translation"><CircleHelp size={19}/></button><div className="avatar">S</div></div></header>
    <main id="top">
      <section className="hero"><div className="hero-waveform" aria-hidden="true">{Array.from({ length: 25 }, (_, index) => <i key={index}/>)}</div><div className="eyebrow"><span className="eyebrow-dot"/> YOUR PERSONAL LEARNING COACH</div><h1>Know what you know.<br/><span>Find what got lost.</span></h1><p className="hero-copy">Explain a concept in Hinglish, then in English. We’ll help you spot the ideas that didn’t quite make the journey.</p><div className="how-it-works"><span><span className="step-number">1</span> Explain in Hinglish</span><ArrowRight size={14}/><span><span className="step-number">2</span> Try it in English</span><ArrowRight size={14}/><span><Sparkles size={14}/> See what got lost</span></div></section>
      <section className="workspace" aria-label="Explanation workspace">
        <div className="section-heading"><div><span className="section-kicker">YOUR PRACTICE SESSION</span><h2>{topic ? 'Let’s untangle a concept' : 'Choose a practice topic'}</h2></div><div className="section-tools">{topic && <button className="topic-back" onClick={changeTopic}>Change topic</button>}<span className={`connection ${apiStatus}`}><span className="status-dot"/>{apiStatus === 'ready' ? 'Coach is ready' : apiStatus === 'offline' ? 'Coach is offline' : 'Connecting'}</span></div></div>
        {!topic ? <TopicSelection onSelect={selected => { setTopic(selected); setHinglish(''); setEnglish(''); setAnalysis(null); setNotice('') }}/> : <>
          <div className="topic-prompt"><div><span className="section-kicker">SUPPORTED TOPIC · {SUPPORTED_TOPICS.find(item => item.id === topic)?.name.toUpperCase()}</span><p>{SUPPORTED_TOPICS.find(item => item.id === topic)?.question}</p></div></div>
          <div className="cards"><article className="explain-card hinglish-card"><div className="card-top"><div className="card-title"><span className="card-icon orange"><Languages size={17}/></span><div><h3>First, your way</h3><p>Explain it in Hinglish</p></div></div><span className="language-tag">Hinglish <ChevronDown size={12}/></span></div><label className="sr-only" htmlFor="hinglish">Explain in Hinglish</label><textarea id="hinglish" value={hinglish} onChange={e => setHinglish(e.target.value)} placeholder="Explain the selected topic in Hindi or Hinglish…"/><div className="card-footer"><span className="edit-hint">Your words, your pace</span><button className={`mic-button ${listening === 'hinglish' ? 'recording' : ''}`} onClick={() => listening === 'hinglish' ? recognizer.current?.stop() : startListening('hinglish')} aria-label={listening === 'hinglish' ? 'Stop recording Hinglish' : 'Record Hinglish explanation'}>{listening === 'hinglish' ? <MicOff size={15}/> : <Mic size={15}/>}<span>{listening === 'hinglish' ? 'Stop' : 'Speak'}</span></button></div></article>
          <article className="explain-card english-card"><div className="card-top"><div className="card-title"><span className="card-icon blue"><BookOpen size={17}/></span><div><h3>Now, in English</h3><p>Same idea, different language</p></div></div><span className="language-tag">English <ChevronDown size={12}/></span></div><label className="sr-only" htmlFor="english">Explain in English</label><textarea id="english" value={english} onChange={e => setEnglish(e.target.value)} placeholder="Now explain the same topic in English…"/><div className="card-footer"><span className="edit-hint">It’s okay to pause and think</span><button className={`mic-button ${listening === 'english' ? 'recording' : ''}`} onClick={() => listening === 'english' ? recognizer.current?.stop() : startListening('english')} aria-label={listening === 'english' ? 'Stop recording English' : 'Record English explanation'}>{listening === 'english' ? <MicOff size={15}/> : <Mic size={15}/>}<span>{listening === 'english' ? 'Stop' : 'Speak'}</span></button></div></article></div>
          {notice && <div className="notice" role="status">{notice}</div>}
          <div className="actions"><button className="demo-button" onClick={tryDemo}><Sparkles size={15}/> Try a demo</button><div className="action-right"><button className="reset-button" onClick={reset}><RotateCcw size={14}/> Clear</button><button className="compare-button" onClick={analyze} disabled={busy || !hinglish.trim() || !english.trim()}>{busy ? 'Thinking…' : 'Compare explanations'}{!busy && <ArrowRight size={16}/>}</button></div></div>
          {analysis && <section className="result-card" aria-live="polite"><div className="result-head"><div><span className="section-kicker">A LITTLE REFLECTION</span><h2>You’ve got the core idea <span className="warm">in place.</span></h2></div><button className="speak-button" onClick={speak}><Volume2 size={16}/> Listen</button></div><div className="score-row"><span><Clock3 size={14}/> A practice snapshot</span><span className="score-value">{analysis.score}% idea coverage</span></div><p className="feedback">{analysis.feedback}</p><div className="result-grid"><div className="result-stat"><div className="stat-heading"><Check size={15}/> Ideas that came through</div>{analysis.concepts ? <div className="concept-results">{analysis.concepts.filter(item => item.status === 'preserved' || item.status === 'added_in_english').map(item => <div className="concept-result" key={item.key}><span className={`concept-status ${item.status}`}>{conceptStatusLabel[item.status]}</span><span className="concept-name">{item.concept}</span><span className="concept-explanation">{item.explanation}</span></div>)}</div> : <p>{analysis.shared.length ? analysis.shared.join(' · ') : 'Your central idea is taking shape.'}</p>}</div><div className="result-stat missing-stat"><div className="stat-heading"><Lightbulb size={15}/> Ideas to bring across</div>{analysis.concepts ? (analysis.concepts.length === 0 ? <p>{analysis.feedback}</p> : analysis.concepts.some(item => item.status !== 'preserved' && item.status !== 'added_in_english') ? <div className="concept-results">{analysis.concepts.filter(item => item.status !== 'preserved' && item.status !== 'added_in_english').map(item => <div className="concept-result" key={item.key}><span className={`concept-status ${item.status}`}>{conceptStatusLabel[item.status]}</span><span className="concept-name">{item.concept}</span><span className="concept-explanation">{item.explanation}</span></div>)}</div> : <p>{EMPTY_RECOVERY_MESSAGE}</p>) : <p>{analysis.missing.length ? analysis.missing.join(' · ') : EMPTY_RECOVERY_MESSAGE}</p>}</div></div><RetryPanel concepts={analysis.concepts ?? []} originalHinglish={hinglish} topic={topic}/></section>}
        </>}
      </section><div className="privacy-note"><span className="privacy-sparkle">✳</span> Just practice, no pressure. Your explanations stay in this session.</div>
    </main><footer><span>Made for curious minds, everywhere.</span><span>Small steps make strong understanding <span className="footer-heart">✳</span></span></footer>
  </div>
}

export default App
