import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Sparkles, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

// Change this id for the next announcement, and everyone will see the banner again.
const ANNOUNCEMENT_ID = 'fra-assistant'
const STORAGE_KEY = 'fra_announcement_closed'

export default function WhatsNew() {
    const { isOfficer } = useAuth()
    const [closed, setClosed] = useState(() => localStorage.getItem(STORAGE_KEY) === ANNOUNCEMENT_ID)
    if (closed) return null

    const close = () => {
        localStorage.setItem(STORAGE_KEY, ANNOUNCEMENT_ID)
        setClosed(true)
    }

    return (
        <section className="whats-new" aria-label="What's new">
            <button type="button" className="whats-new-close" aria-label="Close announcement" onClick={close}><X size={18} /></button>
            <span className="new-tag"><Sparkles size={13} aria-hidden="true" /> New</span>
            <h3>Meet the FRA Assistant</h3>
            <p>
                Ask about the Forest Rights Act and get answers with the exact rule and page.
                {isOfficer() && ' You can also check a claim for missing documents in seconds.'}
            </p>
            <div className="d-flex flex-wrap gap-2">
                <Link to="/ask" className="btn btn-light btn-sm">Ask a question <ArrowRight size={15} aria-hidden="true" /></Link>
                {isOfficer() && <Link to="/claims?stage=all" className="btn btn-outline-light btn-sm">Check a claim</Link>}
            </div>
        </section>
    )
}
