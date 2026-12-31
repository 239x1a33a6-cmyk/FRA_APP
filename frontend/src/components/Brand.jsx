import { Trees } from 'lucide-react'

export default function Brand({ light = false }) {
    return (
        <div className={`brand ${light ? 'brand-light' : ''}`}>
            <span className="brand-mark"><Trees size={20} aria-hidden="true" /></span>
            <span>
                <span className="brand-name">FRA Atlas</span>
                <span className="brand-tagline">Forest rights claims</span>
            </span>
        </div>
    )
}
