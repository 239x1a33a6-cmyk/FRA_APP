import { BookOpenCheck, SearchCheck, Sparkles } from 'lucide-react'
import Brand from './Brand'

const NEW_FEATURES = [
    { Icon: BookOpenCheck, title: 'Ask the Law', text: 'Plain answers from the Act and Rules, each with its rule and page number.' },
    { Icon: SearchCheck, title: 'Claim Checker', text: 'Helps officers find missing documents and drafts the next step.' }
]

// Shared by the login and register pages. The left side announces what is new.
export default function AuthLayout({ title, subtitle, children }) {
    return (
        <div className="auth-page">
            <aside className="auth-intro">
                <Brand light />
                <div className="auth-intro-body">
                    <span className="new-tag"><Sparkles size={13} aria-hidden="true" /> New update</span>
                    <h1>Forest rights claims, now with an AI assistant</h1>
                    <ul className="auth-features">
                        {NEW_FEATURES.map(({ Icon, title: name, text }) => (
                            <li key={name}>
                                <span className="auth-feature-icon"><Icon size={20} aria-hidden="true" /></span>
                                <span><strong>{name}</strong><span>{text}</span></span>
                            </li>
                        ))}
                    </ul>
                </div>
                <p className="auth-note">The assistant drafts. An officer always makes the final decision.</p>
            </aside>
            <main className="auth-main">
                <div className="auth-card">
                    <h2>{title}</h2>
                    <p className="auth-subtitle">{subtitle}</p>
                    {children}
                    <p className="auth-disclaimer">Student project with sample data. Not a government website.</p>
                </div>
            </main>
        </div>
    )
}
