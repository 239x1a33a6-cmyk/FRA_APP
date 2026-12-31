import { ExternalLink } from 'lucide-react'

// One cited source. The text comes from our database, not from the AI,
// so the reader can compare it with the answer.
export default function SourceCard({ source }) {
    const { document, page, page_end: pageEnd, section, text, url, official_url: officialUrl } = source
    const pages = pageEnd > page ? `pages ${page}–${pageEnd}` : `page ${page}`

    return (
        <div className="source-card">
            <div className="source-title">{section}</div>
            <div className="source-meta">{document} · PDF {pages}</div>
            <details>
                <summary>Read the source text</summary>
                <p className="source-text">{text}</p>
            </details>
            <div className="d-flex flex-wrap gap-3">
                <a href={url} target="_blank" rel="noreferrer">Open the PDF at page {page} <ExternalLink size={14} aria-hidden="true" /></a>
                <a href={officialUrl} target="_blank" rel="noreferrer" className="text-muted">Official website <ExternalLink size={14} aria-hidden="true" /></a>
            </div>
        </div>
    )
}
