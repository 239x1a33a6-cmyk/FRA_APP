import { Link, useLocation, useNavigate } from 'react-router-dom'
import {
    BookOpenCheck, Building2, ClipboardCheck, FileText, FolderOpen, Landmark, LayoutDashboard,
    LogOut, MapPin, Scale, ScrollText, Settings, UserCog, Users
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import Brand from './Brand'

const ALL_CLAIMS = '/claims?stage=all'

// "authority" links show for that committee and for admins. "admin" links show for admins only.
const GROUPS = [
    {
        title: 'Workspace',
        links: [
            { to: '/dashboard', label: 'Dashboard', Icon: LayoutDashboard },
            { to: ALL_CLAIMS, label: 'All claims', Icon: FileText },
            { to: '/beneficiaries', label: 'Beneficiaries', Icon: Users },
            { to: '/ask', label: 'Ask the Law', Icon: BookOpenCheck, isNew: true }
        ]
    },
    {
        title: 'Review queue',
        links: [
            { to: '/claims?stage=FRC_VERIFICATION', label: 'FRC verification', Icon: ClipboardCheck, authority: 'FRC' },
            { to: '/claims?stage=GRAM_SABHA_DECISION', label: 'Gram Sabha decision', Icon: Landmark, authority: 'GRAM_SABHA' },
            { to: '/claims?stage=SDLC_REVIEW', label: 'SDLC review', Icon: FolderOpen, authority: 'SDLC' },
            { to: '/claims?stage=DLC_REVIEW', label: 'DLC decision', Icon: Scale, authority: 'DLC' }
        ]
    },
    {
        title: 'Administration',
        links: [
            { to: '/users', label: 'Users', Icon: UserCog, admin: true },
            { to: '/authorities', label: 'Authorities', Icon: Building2, admin: true },
            { to: '/administrative-units', label: 'Administrative units', Icon: MapPin, admin: true },
            { to: '/audit-logs', label: 'Audit logs', Icon: ScrollText, admin: true }
        ]
    }
]

export default function Sidebar({ onNavigate }) {
    const { user, logout, isAdmin } = useAuth()
    const navigate = useNavigate()
    const location = useLocation()
    const authorityType = user?.authorityId?.type

    const canSee = ({ authority, admin }) => isAdmin() || (!admin && (!authority || authority === authorityType))
    // Links to the same page differ only in their filter, so compare that too.
    // A single claim's page belongs to "All claims".
    const current = location.pathname.startsWith('/claims/') ? ALL_CLAIMS : location.pathname + (location.pathname === '/claims' ? location.search : '')
    const isActive = (to) => current === to

    const handleLogout = async () => {
        await logout()
        navigate('/login')
    }

    const initials = user?.name?.split(' ').map(word => word[0]).join('').slice(0, 2).toUpperCase()

    return (
        // Any click on a link closes the menu on small screens.
        <aside className="sidebar" onClick={e => e.target.closest('a') && onNavigate()}>
            <div className="sidebar-brand"><Brand /></div>

            <nav className="sidebar-nav" aria-label="Main menu">
                {GROUPS.map(({ title, links }) => {
                    const visible = links.filter(canSee)
                    return visible.length > 0 && (
                        <div key={title}>
                            <div className="sidebar-section-title">{title}</div>
                            {visible.map(({ to, label, Icon, isNew }) => (
                                <Link key={to} to={to} className={`sidebar-link ${isActive(to) ? 'active' : ''}`}
                                    aria-current={isActive(to) ? 'page' : undefined}>
                                    <Icon size={18} aria-hidden="true" /> {label}
                                    {isNew && <span className="new-tag new-tag-small">New</span>}
                                </Link>
                            ))}
                        </div>
                    )
                })}
            </nav>

            <div className="sidebar-footer">
                <div className="user-info">
                    <div className="user-avatar">{initials}</div>
                    <div className="user-details">
                        <div className="user-name">{user?.name}</div>
                        <div className="user-role">{user?.role?.toLowerCase()}</div>
                    </div>
                </div>
                <Link to="/profile" className={`sidebar-link ${isActive('/profile') ? 'active' : ''}`}><Settings size={18} aria-hidden="true" /> Profile</Link>
                <button type="button" onClick={handleLogout} className="sidebar-link"><LogOut size={18} aria-hidden="true" /> Sign out</button>
            </div>
        </aside>
    )
}
