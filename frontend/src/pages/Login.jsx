import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import AuthLayout from '../components/AuthLayout'

// Public demo accounts with sample data. The admin account is not listed on purpose.
const DEMO_PASSWORD = 'password123'
const DEMO_ACCOUNTS = [
    ['gramsabha@fra.gov.in', 'Gram Sabha'],
    ['frc@fra.gov.in', 'FRC'],
    ['sdlc@fra.gov.in', 'SDLC'],
    ['dlc@fra.gov.in', 'DLC'],
    ['viewer@fra.gov.in', 'Viewer']
]

export default function Login() {
    const { login } = useAuth()
    const navigate = useNavigate()
    const [form, setForm] = useState({ email: '', password: '' })
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)

    const signIn = async (email, password) => {
        setError('')
        setLoading(true)
        try {
            await login(email, password)
            navigate('/dashboard')
        } catch (err) {
            setError(err.response?.data?.message || 'Could not sign in. Please try again.')
        } finally {
            setLoading(false)
        }
    }

    const handleSubmit = (e) => {
        e.preventDefault()
        signIn(form.email, form.password)
    }

    return (
        <AuthLayout title="Sign in" subtitle="Use your account, or try a demo role below.">
            {error && <div className="alert alert-danger" role="alert">{error}</div>}

            <form onSubmit={handleSubmit}>
                <div className="mb-3">
                    <label className="form-label" htmlFor="email">Email address</label>
                    <input id="email" type="email" className="form-control" autoComplete="email" value={form.email}
                        onChange={e => setForm({ ...form, email: e.target.value })} required />
                </div>
                <div className="mb-3">
                    <label className="form-label" htmlFor="password">Password</label>
                    <input id="password" type="password" className="form-control" autoComplete="current-password" value={form.password}
                        onChange={e => setForm({ ...form, password: e.target.value })} required />
                </div>
                <button type="submit" className="btn btn-primary w-100" disabled={loading}>
                    {loading ? <><span className="spinner-border spinner-border-sm me-2" />Signing in…</> : 'Sign in'}
                </button>
            </form>

            <div className="divider"><span>or explore as</span></div>
            <div className="demo-roles">
                {DEMO_ACCOUNTS.map(([email, label]) => (
                    <button key={email} type="button" className="btn btn-outline-secondary btn-sm" disabled={loading}
                        onClick={() => signIn(email, DEMO_PASSWORD)}>{label}</button>
                ))}
            </div>
            <p className="auth-switch">No account yet? <Link to="/register">Register</Link></p>
        </AuthLayout>
    )
}
