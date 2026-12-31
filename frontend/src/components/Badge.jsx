import { toLabel } from '../utils/labels'

export default function Badge({ value, className = '' }) {
    return <span className={`badge-status badge-${value} ${className}`}>{toLabel(value)}</span>
}
