import { useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { createInteraction } from '../store/slices/interactionsSlice'
import { selectSelectedHcp } from '../store/slices/hcpsSlice'

const TODAY = new Date().toISOString().slice(0, 10)

const EMPTY = {
  interaction_type: 'visit',
  interaction_date: TODAY,
  channel: 'in-person',
  notes: '',
  products_discussed: '',
  samples_dropped: '',
  next_steps: '',
  follow_up_date: '',
}

export default function LogInteractionForm() {
  const dispatch = useDispatch()
  const hcp = useSelector(selectSelectedHcp)
  const saving = useSelector((s) => s.interactions.saving)
  const [form, setForm] = useState(EMPTY)
  const [done, setDone] = useState(false)

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const toList = (s) =>
    s.split(',').map((x) => x.trim()).filter(Boolean)

  const submit = async (e) => {
    e.preventDefault()
    if (!hcp) return
    const payload = {
      hcp_id: hcp.id,
      interaction_type: form.interaction_type,
      interaction_date: form.interaction_date,
      channel: form.channel,
      notes: form.notes,
      products_discussed: toList(form.products_discussed),
      samples_dropped: toList(form.samples_dropped),
      next_steps: form.next_steps || null,
      follow_up_date: form.follow_up_date || null,
      enrich_with_ai: true,
    }
    const res = await dispatch(createInteraction(payload))
    if (createInteraction.fulfilled.match(res)) {
      setForm(EMPTY)
      setDone(true)
      setTimeout(() => setDone(false), 3500)
    }
  }

  if (!hcp) return <div className="empty">Select an HCP from the left to log an interaction.</div>

  return (
    <div className="card">
      <div className="card-head">
        <h3>Log Interaction · {hcp.name}</h3>
        <p>
          Structured form. <span className="ai-chip">✦ AI auto-summary</span> fills the
          summary, sentiment &amp; key topics on save.
        </p>
      </div>
      <form className="card-body" onSubmit={submit}>
        <div className="row-2">
          <div className="field">
            <label>Interaction type</label>
            <select value={form.interaction_type} onChange={set('interaction_type')}>
              <option value="visit">Visit</option>
              <option value="call">Call</option>
              <option value="email">Email</option>
              <option value="virtual">Virtual</option>
            </select>
          </div>
          <div className="field">
            <label>Channel</label>
            <select value={form.channel} onChange={set('channel')}>
              <option value="in-person">In-person</option>
              <option value="phone">Phone</option>
              <option value="video">Video</option>
              <option value="email">Email</option>
            </select>
          </div>
        </div>

        <div className="row-2">
          <div className="field">
            <label>Interaction date</label>
            <input type="date" value={form.interaction_date} onChange={set('interaction_date')} />
          </div>
          <div className="field">
            <label>Follow-up date (optional)</label>
            <input type="date" value={form.follow_up_date} onChange={set('follow_up_date')} />
          </div>
        </div>

        <div className="field">
          <label>Interaction notes</label>
          <textarea
            placeholder="e.g. Discussed CardioGuard efficacy data with Dr. Rao. She was positive and asked for dosing details. Left 3 sample packs."
            value={form.notes}
            onChange={set('notes')}
            required
          />
          <span className="hint">The AI summarises these notes and extracts entities on save.</span>
        </div>

        <div className="row-2">
          <div className="field">
            <label>Products discussed <span className="hint">(comma-separated)</span></label>
            <input placeholder="CardioGuard, GlucoBalance" value={form.products_discussed} onChange={set('products_discussed')} />
          </div>
          <div className="field">
            <label>Samples dropped <span className="hint">(comma-separated)</span></label>
            <input placeholder="CardioGuard 10mg" value={form.samples_dropped} onChange={set('samples_dropped')} />
          </div>
        </div>

        <div className="field">
          <label>Next steps (optional — AI suggests one if blank)</label>
          <input placeholder="Share dosing guide, schedule follow-up" value={form.next_steps} onChange={set('next_steps')} />
        </div>

        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <button className="btn" type="submit" disabled={saving}>
            {saving ? <><span className="spinner" /> &nbsp;Saving…</> : 'Log interaction'}
          </button>
          {done && <span style={{ color: 'var(--success)', fontWeight: 600, fontSize: 13 }}>✓ Logged &amp; AI-enriched</span>}
        </div>
      </form>
    </div>
  )
}
