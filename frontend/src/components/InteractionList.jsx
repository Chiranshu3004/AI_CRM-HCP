import { useEffect, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { fetchInteractions, fetchFollowUps, updateFollowUp } from '../store/slices/interactionsSlice'
import { selectSelectedHcp } from '../store/slices/hcpsSlice'

function SentimentBadge({ sentiment }) {
  const s = (sentiment || 'neutral').toLowerCase()
  return <span className={`badge ${s}`}>{s}</span>
}

function fmtDate(d) {
  if (!d) return ''
  try {
    return new Date(d).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
  } catch {
    return d
  }
}

// Convert a Date/ISO value to the yyyy-mm-dd string an <input type="date"> needs.
function toInputDate(d) {
  if (!d) return ''
  try {
    return new Date(d).toISOString().slice(0, 10)
  } catch {
    return ''
  }
}

function FollowUpRow({ f }) {
  const dispatch = useDispatch()
  const [rescheduling, setRescheduling] = useState(false)
  const [newDate, setNewDate] = useState(toInputDate(f.due_date))
  const [busy, setBusy] = useState(false)

  const status = (f.status || 'open').toLowerCase()
  const isCancelled = status === 'cancelled' || status === 'canceled'

  const saveReschedule = async () => {
    if (!newDate) return
    setBusy(true)
    await dispatch(updateFollowUp({ id: f.id, changes: { due_date: newDate, status: 'open' } }))
    setBusy(false)
    setRescheduling(false)
  }

  const cancel = async () => {
    setBusy(true)
    await dispatch(updateFollowUp({ id: f.id, changes: { status: 'cancelled' } }))
    setBusy(false)
  }

  const reopen = async () => {
    setBusy(true)
    await dispatch(updateFollowUp({ id: f.id, changes: { status: 'open' } }))
    setBusy(false)
  }

  return (
    <div className={`followup ${isCancelled ? 'cancelled' : ''}`}>
      <span className={`fu-status ${status}`}>{f.status || 'open'}</span>
      <div className="fu-body">
        <div className="fu-task">{f.task}</div>
        <div className="fu-meta">
          {f.due_date ? <>Due <strong>{fmtDate(f.due_date)}</strong></> : 'No due date'}
          {f.interaction_id && <span className="muted"> · linked to interaction #{f.interaction_id}</span>}
        </div>

        {rescheduling ? (
          <div className="fu-reschedule">
            <input
              type="date"
              value={newDate}
              onChange={(e) => setNewDate(e.target.value)}
              disabled={busy}
            />
            <button className="fu-btn primary" onClick={saveReschedule} disabled={busy || !newDate}>
              Save
            </button>
            <button className="fu-btn" onClick={() => setRescheduling(false)} disabled={busy}>
              Close
            </button>
          </div>
        ) : (
          <div className="fu-actions">
            {isCancelled ? (
              <button className="fu-btn" onClick={reopen} disabled={busy}>
                Reopen
              </button>
            ) : (
              <>
                <button className="fu-btn" onClick={() => setRescheduling(true)} disabled={busy}>
                  Reschedule
                </button>
                <button className="fu-btn danger" onClick={cancel} disabled={busy}>
                  Cancel
                </button>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default function InteractionList() {
  const dispatch = useDispatch()
  const hcp = useSelector(selectSelectedHcp)
  const { items, followUps, status } = useSelector((s) => s.interactions)

  useEffect(() => {
    if (hcp) {
      dispatch(fetchInteractions(hcp.id))
      dispatch(fetchFollowUps(hcp.id))
    }
  }, [hcp, dispatch])

  if (!hcp) return null

  return (
    <div className="card">
      <div className="card-head">
        <h3>Recent Interactions</h3>
        <p>Latest logged interactions for {hcp.name}.</p>
      </div>
      <div className="card-body">
        {(followUps?.length ?? 0) > 0 && (
          <div className="followups">
            <div className="followups-head">📅 Scheduled Follow-ups</div>
            {followUps.map((f) => (
              <FollowUpRow f={f} key={f.id} />
            ))}
          </div>
        )}

        {status === 'loading' && <div className="hint">Loading…</div>}
        {status === 'succeeded' && items.length === 0 && (
          <div className="empty">No interactions yet. Log one using the form or chat.</div>
        )}

        {items.map((it) => (
          <div className="interaction" key={it.id}>
            <div className="interaction-top">
              <div>
                <strong>{it.interaction_type}</strong>
                <span className="dot">·</span>
                <span className="muted">{it.channel}</span>
                <span className="dot">·</span>
                <span className="muted">{fmtDate(it.interaction_date)}</span>
              </div>
              <SentimentBadge sentiment={it.sentiment} />
            </div>

            {it.summary && <div className="summary">{it.summary}</div>}
            {!it.summary && it.notes && <div className="summary muted">{it.notes}</div>}

            <div className="tags">
              {(it.key_topics || []).map((t) => (
                <span className="tag" key={`k-${t}`}>#{t}</span>
              ))}
              {(it.products_discussed || []).map((p) => (
                <span className="tag prod" key={`p-${p}`}>💊 {p}</span>
              ))}
            </div>

            {it.next_steps && (
              <div className="next-step">
                <span>→ Next:</span> {it.next_steps}
                {it.follow_up_date && <em> ({fmtDate(it.follow_up_date)})</em>}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
