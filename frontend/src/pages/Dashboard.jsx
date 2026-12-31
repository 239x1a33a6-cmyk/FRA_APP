import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { CircleCheck, Clock, Files, Plus, Undo2 } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import Badge from '../components/Badge'
import WhatsNew from '../components/WhatsNew'
import { STAGE_LABELS } from '../utils/labels'

const OPEN_STAGES = ['GRAM_SABHA', 'FRC_VERIFICATION', 'GRAM_SABHA_DECISION', 'SDLC_REVIEW', 'DLC_REVIEW']
const CLAIM_TYPES = [
    ['IFR', 'Individual forest rights'],
    ['CR', 'Community rights'],
    ['CFR', 'Community forest resource']
]

export default function Dashboard() {
    const { user, isOfficer } = useAuth()
    const [stats, setStats] = useState(null)
    const [recent, setRecent] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState('')

    useEffect(() => {
        Promise.all([api.get('/claims/stats'), api.get('/claims?limit=6')])
            .then(([statsRes, claimsRes]) => {
                setStats(statsRes.data)
                setRecent(claimsRes.data.claims)
            })
            .catch(() => setError('Could not load the claims. Please refresh the page.'))
            .finally(() => setLoading(false))
    }, [])

    return (
        <div>
            <div className="page-header">
                <div>
                    <h2>Dashboard</h2>
                    <p>Welcome back, {user?.name}</p>
                </div>
                {isOfficer() && <Link to="/claims/new" className="btn btn-primary"><Plus size={17} aria-hidden="true" /> New claim</Link>}
            </div>

            <WhatsNew />

            {loading && <div className="d-flex justify-content-center mt-5"><div className="spinner-border text-primary" role="status" /></div>}
            {error && <div className="alert alert-danger">{error}</div>}
            {stats && (
                <>
                    <SummaryCards total={stats.total} byStatus={stats.byStatus} />
                    <div className="row g-3 mb-3">
                        <div className="col-12 col-lg-7"><StageCard byStage={stats.byStage} /></div>
                        <div className="col-12 col-lg-5"><TypeCard byType={stats.byType} total={stats.total} /></div>
                    </div>
                    <RecentClaims claims={recent} />
                </>
            )}
        </div>
    )
}

function SummaryCards({ total, byStatus }) {
    const count = (...names) => names.reduce((sum, name) => sum + (byStatus[name] || 0), 0)
    const cards = [
        { label: 'Total claims', value: total, Icon: Files, tone: 'neutral' },
        { label: 'In progress', value: count('SUBMITTED', 'IN_PROCESS'), Icon: Clock, tone: 'amber' },
        { label: 'Approved', value: count('APPROVED'), Icon: CircleCheck, tone: 'green' },
        { label: 'Returned or rejected', value: count('RETURNED', 'REJECTED'), Icon: Undo2, tone: 'red' }
    ]
    return (
        <div className="row g-3 mb-3">
            {cards.map(({ label, value, Icon, tone }) => (
                <div className="col-6 col-lg-3" key={label}>
                    <div className="stat-card">
                        <span className={`stat-card-icon tone-${tone}`}><Icon size={20} aria-hidden="true" /></span>
                        <div className="stat-card-value">{value.toLocaleString('en-IN')}</div>
                        <div className="stat-card-label">{label}</div>
                    </div>
                </div>
            ))}
        </div>
    )
}

function StageCard({ byStage }) {
    const largest = Math.max(1, ...OPEN_STAGES.map(stage => byStage[stage] || 0))
    return (
        <div className="section-card h-100">
            <h3 className="card-title">Where open claims are now</h3>
            {OPEN_STAGES.map(stage => (
                <Link key={stage} to={`/claims?stage=${stage}`} className="bar-row">
                    <span className="bar-label">{STAGE_LABELS[stage]}</span>
                    <Bar share={(byStage[stage] || 0) / largest} />
                    <span className="bar-value">{byStage[stage] || 0}</span>
                </Link>
            ))}
        </div>
    )
}

function TypeCard({ byType, total }) {
    return (
        <div className="section-card h-100">
            <h3 className="card-title">Claims by type</h3>
            {CLAIM_TYPES.map(([type, label]) => (
                <div key={type} className="type-row">
                    <div className="d-flex justify-content-between"><span>{label}</span><strong>{byType[type] || 0}</strong></div>
                    <Bar share={(byType[type] || 0) / Math.max(1, total)} />
                </div>
            ))}
        </div>
    )
}

function Bar({ share }) {
    return <span className="bar" aria-hidden="true"><span style={{ width: `${share * 100}%` }} /></span>
}

function RecentClaims({ claims }) {
    return (
        <div className="table-wrapper">
            <div className="table-heading">
                <h3 className="card-title">Recent claims</h3>
                <Link to="/claims?stage=all">View all</Link>
            </div>
            <div className="table-responsive">
                <table className="table">
                    <thead><tr><th>Claim</th><th>Beneficiary</th><th>Type</th><th>Village</th><th>Stage</th><th>Status</th></tr></thead>
                    <tbody>
                        {claims.length === 0 ? (
                            <tr><td colSpan={6} className="text-center text-muted py-4">No claims yet</td></tr>
                        ) : claims.map(claim => (
                            <tr key={claim._id}>
                                <td><Link to={`/claims/${claim._id}`} className="claim-link">{claim.claimNumber}</Link></td>
                                <td>{claim.beneficiaryId?.name || '—'}</td>
                                <td><Badge value={claim.claimType} /></td>
                                <td>{claim.administrativeUnitId?.name || '—'}</td>
                                <td><Badge value={claim.currentStage} /></td>
                                <td><Badge value={claim.overallStatus} /></td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    )
}
