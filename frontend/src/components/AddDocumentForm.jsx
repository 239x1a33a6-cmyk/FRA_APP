import { useState } from 'react'
import api from '../services/api'

const EMPTY = { documentType: '', documentName: '', documentUrl: '' }

export default function AddDocumentForm({ claimId, documentTypes, onAdded }) {
    const [form, setForm] = useState(EMPTY)
    const [error, setError] = useState('')
    const [saving, setSaving] = useState(false)

    const set = (field) => (e) => setForm({ ...form, [field]: e.target.value })

    const submit = async (e) => {
        e.preventDefault()
        setError('')
        setSaving(true)
        try {
            const res = await api.post(`/claims/${claimId}/documents`, form)
            setForm(EMPTY)
            onAdded(res.data)
        } catch (err) {
            setError(err.response?.data?.message || 'Could not add the document')
        } finally {
            setSaving(false)
        }
    }

    return (
        <form className="form-card" onSubmit={submit}>
            <div className="form-section-title">Add a document</div>
            {error && <div className="alert alert-danger py-2">{error}</div>}
            <div className="row g-3">
                <div className="col-12">
                    <label className="form-label" htmlFor="documentType">Type</label>
                    <select id="documentType" className="form-select form-select-sm" required value={form.documentType} onChange={set('documentType')}>
                        <option value="">Select a type...</option>
                        {documentTypes.map(({ key, label, rule }) => (
                            <option key={key} value={key}>{label}{rule && ` – ${rule}`}</option>
                        ))}
                    </select>
                </div>
                <div className="col-md-6">
                    <label className="form-label" htmlFor="documentName">Name</label>
                    <input id="documentName" className="form-control form-control-sm" required value={form.documentName} onChange={set('documentName')} />
                </div>
                <div className="col-md-6">
                    <label className="form-label" htmlFor="documentUrl">Link to the file</label>
                    <input id="documentUrl" type="url" className="form-control form-control-sm" placeholder="https://" required
                        value={form.documentUrl} onChange={set('documentUrl')} />
                </div>
            </div>
            <button type="submit" className="btn btn-primary btn-sm mt-3" disabled={saving}>{saving ? 'Adding…' : 'Add document'}</button>
        </form>
    )
}
