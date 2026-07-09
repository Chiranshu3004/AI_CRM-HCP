import { useSelector, useDispatch } from 'react-redux'
import { selectHcp } from '../store/slices/hcpsSlice'

export default function Sidebar() {
  const dispatch = useDispatch()
  const { items, selectedId, status } = useSelector((s) => s.hcps)

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-logo">Rx</div>
        <div>
          <h1>MedConnect CRM</h1>
          <p>AI-First · HCP Module</p>
        </div>
      </div>

      <div className="section-label">Healthcare Professionals</div>

      {status === 'loading' && <div className="hint">Loading HCPs…</div>}
      {status === 'failed' && (
        <div className="hint" style={{ color: 'var(--danger)' }}>
          Backend unreachable. Start the API on :8000.
        </div>
      )}

      {items.map((hcp) => (
        <div
          key={hcp.id}
          className={`hcp-item ${hcp.id === selectedId ? 'active' : ''}`}
          onClick={() => dispatch(selectHcp(hcp.id))}
        >
          <div className="name">
            {hcp.name}
            {hcp.segment && <span className="seg">SEG {hcp.segment}</span>}
          </div>
          <div className="meta">
            {hcp.specialty} · {hcp.city}
          </div>
        </div>
      ))}

      {status === 'succeeded' && items.length === 0 && (
        <div className="hint">No HCPs yet. Run <code>python seed.py</code>.</div>
      )}
    </aside>
  )
}
