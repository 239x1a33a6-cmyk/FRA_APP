import { useCallback, useEffect, useState } from 'react'
import { SearchCheck } from 'lucide-react'
import api from '../services/api'
import AiDisclaimer from './AiDisclaimer'
import SourceCard from './SourceCard'

const TOOL_LABELS = {
    get_claim: 'Read the claim',
    check_required_documents: 'Checked the document list',
    search_law: 'Searched the law',
    save_draft: 'Saved the draft'
}

const STATUS_LABELS = {
    RUNNING: 'Running', DRAFT: 'Draft – waiting for you', FAILED: 'Failed',
    ACCEPTED: 'Accepted', DISMISSED: 'Dismissed'
}

const errorText = (err) => err.response?.data?.message || 'Could not reach the server. Please try again.'

export default function ClaimChecker({ claimId }) {
    const [checks, setChecks] = useState([])
    const [loading, setLoading] = useState(true)
    const [running, setRunning] = useState(false)
    const [error, setError] = useState('')

    const load = useCallback(() => api.get(`/ai/claims/${claimId}/checks`)
        .then(res => setChecks(res.data))
        .catch(err => setError(errorText(err)))
        .finally(() => setLoading(false)), [claimId])

    useEffect(() => { load() }, [load])

    const runCheck = async () => {
        setError('')
        setRunning(true)
        try {
            await api.post(`/ai/claims/${claimId}/checks`)
        } catch (err) {
            setError(errorText(err))
        } finally {
            await load()
            setRunning(false)
        }
    }

    const decide = async (checkId, decision) => {
        setError('')
        try {
            await api.patch(`/ai/claim-checks/${checkId}`, { decision })
        } catch (err) {
            setError(errorText(err))
        }
        await load()
    }

    const [latest, ...older] = checks

    return (
        <div>
            <div className="section-card">
                <div className="d-flex justify-content-between align-items-center gap-3 flex-wrap">
                    <div>
                        <strong>Claim Checker</strong>
                        <div className="ask-hint">Looks for missing documents and drafts a next step. It cannot change the claim.</div>
                    </div>
                    <button type="button" className="btn btn-primary btn-sm" onClick={runCheck} disabled={running || loading}>
                        {running ? <><span className="spinner-border spinner-border-sm me-2" />Checking…</> : 'Check claim'}
                    </button>
                </div>
            </div>

            <div aria-live="polite">
                {error && <div className="alert alert-danger py-2">{error}</div>}
                {!loading && !running && !latest && !error && (
                    <div className="empty-state"><SearchCheck size={34} aria-hidden="true" /><p>This claim has not been checked yet</p></div>
                )}
                {!running && latest && <CheckCard key={latest._id} check={latest} onDecide={decide} />}
            </div>

            {older.length > 0 && (
                <div className="section-card">
                    <h6>Earlier checks</h6>
                    {older.map(check => (
                        <div className="info-row" key={check._id}>
                            <span className="info-label">{new Date(check.createdAt).toLocaleString('en-IN')}</span>
                            <span className="info-value">
                                {STATUS_LABELS[check.status]}{check.status !== 'FAILED' && ` · ${check.missingItems.length} missing`}
                            </span>
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}

function CheckCard({ check, onDecide }) {
    const [saving, setSaving] = useState(false)
    const failed = check.status === 'FAILED' || check.status === 'RUNNING'

    const decide = async (decision) => {
        setSaving(true)
        await onDecide(check._id, decision)
        setSaving(false)
    }

    return (
        <div className="section-card">
            <div className="d-flex justify-content-between align-items-start mb-2 gap-2">
                <strong>Latest check</strong>
                <span className={`badge-status check-${check.status}`}>{STATUS_LABELS[check.status]}</span>
            </div>

            {failed ? <p>{check.error || 'This check did not finish. Please run it again.'}</p> : (
                <>
                    <h6>Missing or needs attention ({check.missingItems.length})</h6>
                    {check.missingItems.length === 0 && <p>Nothing on the checklist is missing.</p>}
                    <ul className="missing-list">
                        {check.missingItems.map(item => (
                            <li key={item.key}><strong>{item.label}</strong> ({item.rule})<br />{item.detail}</li>
                        ))}
                    </ul>
                    <h6>Summary</h6>
                    <p>{check.summary}</p>
                    <h6>Suggested next step</h6>
                    <p>{check.nextStep}</p>
                    <h6>Sources ({check.citations.length})</h6>
                    {check.citations.map(source => <SourceCard key={source.chunk_id} source={source} />)}
                </>
            )}

            {check.steps.length > 0 && <StepList steps={check.steps} />}

            {check.status === 'DRAFT' && (
                <div className="d-flex gap-2 mt-3">
                    <button type="button" className="btn btn-primary btn-sm" disabled={saving} onClick={() => decide('ACCEPTED')}>Accept draft</button>
                    <button type="button" className="btn btn-outline-secondary btn-sm" disabled={saving} onClick={() => decide('DISMISSED')}>Dismiss</button>
                    <span className="ask-hint align-self-center">Your choice is saved. The claim does not change.</span>
                </div>
            )}
            {check.decidedAt && (
                <p className="ask-hint mt-3 mb-0">
                    {STATUS_LABELS[check.status]} by {check.decidedBy?.name} on {new Date(check.decidedAt).toLocaleString('en-IN')}
                </p>
            )}
            <AiDisclaimer />
        </div>
    )
}

function StepList({ steps }) {
    const tokens = steps.reduce((sum, step) => sum + step.tokens, 0)
    return (
        <details className="mt-2">
            <summary>What the assistant did ({steps.length} steps, {tokens} tokens)</summary>
            <ol className="step-list">
                {steps.map((step, index) => (
                    <li key={index}>
                        <strong>{TOOL_LABELS[step.tool] || step.tool}</strong> {!step.ok && <span className="text-danger">(refused)</span>}
                        <div>{step.result}</div>
                        <code>{step.input}</code>
                        <div className="ask-hint">{step.milliseconds} ms · {step.tokens} tokens</div>
                    </li>
                ))}
            </ol>
        </details>
    )
}
