import { useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import AuthLayout from '../components/AuthLayout'

export default function Register() {
    const [form, setForm] = useState({ name: '', email: '', password: '' })
    const [error, setError] = useState('')
    const [success, setSuccess] = useState('')
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e) => {
        e.preventDefault()
        setError('')
        if (form.password.length < 6) return setError('Password must be at least 6 characters')
        setLoading(true)
        try {
            const res = await api.post('/auth/register', form)
            if (res.data.pending) {
                setSuccess(res.data.message)
            }
        } catch (err) {
            setError(err.response?.data?.message || 'Registration failed')
        } finally {
            setLoading(false)
        }
    }

    return (
        <AuthLayout title="Create an account" subtitle="An administrator approves every new account.">
                {success ? (
                    <div>
                        <div className="alert alert-success py-3" style={{ fontSize: '0.84rem' }}>
                            <strong>Account submitted for approval</strong>
                            <div className="mt-1">{success}</div>
                        </div>
                        <div className="section-card mt-3" style={{ background: 'var(--bg)' }}>
                            <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                                <strong>What happens next?</strong>
                                <ol className="mt-2 mb-0" style={{ paddingLeft: '1.2rem' }}>
                                    <li>A system administrator will review your registration</li>
                                    <li>They will assign you a role (Viewer / Officer) and authority</li>
                                    <li>You will then be able to log in with your credentials</li>
                                </ol>
                            </div>
                        </div>
                        <p className="auth-switch">
                            <Link to="/login">Back to Login</Link>
                        </p>
                    </div>
                ) : (
                    <>
                        {error && <div className="alert alert-danger py-2 mb-3" style={{ fontSize: '0.82rem' }}>{error}</div>}
                        <form onSubmit={handleSubmit}>
                            <div className="mb-3">
                                <label className="form-label" htmlFor="name">Full name</label>
                                <input type="text" id="name" className="form-control" value={form.name}
                                    onChange={e => setForm({ ...form, name: e.target.value })} required />
                            </div>
                            <div className="mb-3">
                                <label className="form-label" htmlFor="email">Email address</label>
                                <input type="email" id="email" className="form-control" value={form.email}
                                    onChange={e => setForm({ ...form, email: e.target.value })} required />
                            </div>
                            <div className="mb-3">
                                <label className="form-label" htmlFor="password">Password</label>
                                <input type="password" id="password" className="form-control" value={form.password}
                                    onChange={e => setForm({ ...form, password: e.target.value })} required />
                                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>Minimum 6 characters</div>
                            </div>
                            <div className="alert alert-info py-2 mb-3" style={{ fontSize: '0.78rem' }}>
                                New accounts require administrator approval before login. You will be assigned an appropriate role.
                            </div>
                            <button type="submit" className="btn btn-primary w-100" disabled={loading}>
                                {loading ? <><span className="spinner-border spinner-border-sm me-2" />Submitting…</> : 'Submit Registration'}
                            </button>
                        </form>
                        <p className="auth-switch">
                            Already have an account? <Link to="/login">Sign In</Link>
                        </p>
                    </>
                )}
        </AuthLayout>
    )
}
