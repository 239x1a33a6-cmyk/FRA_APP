import { useEffect, useState } from 'react'
import api from '../services/api'
import AiDisclaimer from '../components/AiDisclaimer'
import SourceCard from '../components/SourceCard'

const MIN_LENGTH = 3
const MAX_LENGTH = 500 // the server enforces the same limits
const SLOW_AFTER_MS = 6000

const EXAMPLES = [
    'Which documents can I use as evidence for my claim?',
    'Can people be evicted while their claim is being checked?',
    'How many days do I have to appeal a Gram Sabha decision?'
]

export default function AskTheLaw() {
    const [question, setQuestion] = useState('')
    const [asked, setAsked] = useState('')
    const [result, setResult] = useState(null)
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)

    const canAsk = !loading && question.trim().length >= MIN_LENGTH

    const ask = async (text) => {
        setQuestion(text)
        setAsked(text.trim())
        setResult(null)
        setError('')
        setLoading(true)
        try {
            const res = await api.post('/ai/ask', { question: text })
            setResult(res.data)
        } catch (err) {
            setError(err.response?.data?.message || 'Could not reach the server. Check your connection and try again.')
        } finally {
            setLoading(false)
        }
    }

    const handleSubmit = (e) => {
        e.preventDefault()
        if (canAsk) ask(question)
    }

    // Enter sends the question. Shift+Enter adds a new line.
    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) handleSubmit(e)
    }

    return (
        <div className="ask-page">
            <div className="page-header">
                <div>
                    <h2>Ask the Law</h2>
                    <p>Answers come only from the Forest Rights Act, its Rules and the official guidelines</p>
                </div>
            </div>

            <form className="form-card" onSubmit={handleSubmit}>
                <label className="form-label" htmlFor="question">Your question</label>
                <textarea id="question" rows={3} className="form-control" maxLength={MAX_LENGTH}
                    placeholder="For example: What is the quorum for a Gram Sabha meeting?"
                    value={question} onChange={e => setQuestion(e.target.value)} onKeyDown={handleKeyDown} />
                <div className="d-flex justify-content-between align-items-center mt-2 gap-2">
                    <span className="ask-hint">{question.length}/{MAX_LENGTH} · Do not enter names or phone numbers</span>
                    <button type="submit" className="btn btn-primary btn-sm" disabled={!canAsk}>
                        {loading ? 'Searching…' : 'Ask'}
                    </button>
                </div>
            </form>

            <div aria-live="polite">
                {loading && <LoadingCard />}
                {error && (
                    <div className="alert alert-danger d-flex justify-content-between align-items-center gap-2 py-2">
                        <span>{error}</span>
                        <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => ask(asked)}>Try again</button>
                    </div>
                )}
                {result && <AnswerCard question={asked} result={result} />}
            </div>

            {!loading && !error && !result && <Examples onPick={ask} />}
        </div>
    )
}

function LoadingCard() {
    const [slow, setSlow] = useState(false)

    useEffect(() => {
        const timer = setTimeout(() => setSlow(true), SLOW_AFTER_MS)
        return () => clearTimeout(timer)
    }, [])

    return (
        <div className="section-card d-flex align-items-center gap-3">
            <div className="spinner-border spinner-border-sm text-primary" role="status" />
            <span>
                {slow
                    ? 'Still working. The free server may be waking up, which can take a minute or two.'
                    : 'Searching the documents…'}
            </span>
        </div>
    )
}

function AnswerCard({ question, result }) {
    return (
        <div className="section-card">
            <h6>Answer</h6>
            <p className="answer-question">{question}</p>
            <p className="answer-text">{result.answer}</p>
            {!result.found && (
                <p className="ask-hint">Try different words, or name the section or rule you are interested in.</p>
            )}
            {result.citations.length > 0 && (
                <>
                    <h6 className="mt-3">Sources ({result.citations.length})</h6>
                    {result.citations.map(source => <SourceCard key={source.chunk_id} source={source} />)}
                </>
            )}
            <AiDisclaimer />
        </div>
    )
}

function Examples({ onPick }) {
    return (
        <div className="section-card">
            <h6>Try one of these</h6>
            <div className="d-flex flex-column align-items-start gap-2">
                {EXAMPLES.map(text => (
                    <button key={text} type="button" className="btn btn-outline-primary btn-sm text-start" onClick={() => onPick(text)}>
                        {text}
                    </button>
                ))}
            </div>
        </div>
    )
}
