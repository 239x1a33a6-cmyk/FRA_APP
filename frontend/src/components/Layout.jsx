import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Menu } from 'lucide-react'
import Brand from './Brand'
import Sidebar from './Sidebar'

export default function Layout() {
    const [menuOpen, setMenuOpen] = useState(false) // only used on small screens
    const closeMenu = () => setMenuOpen(false)

    return (
        <div className={`app-layout ${menuOpen ? 'menu-open' : ''}`}>
            <header className="mobile-bar">
                <button type="button" aria-label="Open menu" aria-expanded={menuOpen} onClick={() => setMenuOpen(true)}><Menu size={22} /></button>
                <Brand />
            </header>
            {menuOpen && <div className="menu-backdrop" onClick={closeMenu} />}
            <Sidebar onNavigate={closeMenu} />
            <main className="main-content">
                <Outlet />
            </main>
        </div>
    )
}
