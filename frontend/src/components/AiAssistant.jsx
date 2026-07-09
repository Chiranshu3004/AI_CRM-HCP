import { useEffect, useMemo, useRef, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import {
  fetchAssistantHistory,
  sendAssistantMessage,
  clearAssistant,
  pushLocalUser,
} from '../store/slices/assistantSlice'

const SUGGESTIONS = [
  'Explain the mechanism of action of beta blockers in simple terms.',
  'Draft a polite follow-up email to a cardiologist after a product discussion.',
  'What questions do doctors commonly ask about a new statin?',
  'Give me a 5-point checklist for an effective detailing call.',
]

const dayKey = (iso) => new Date(iso).toDateString()

function dayLabel(iso) {
  const d = new Date(iso)
  const today = new Date()
  const yest = new Date()
  yest.setDate(today.getDate() - 1)
  if (d.toDateString() === today.toDateString()) return 'Today'
  if (d.toDateString() === yest.toDateString()) return 'Yesterday'
  return d.toLocaleDateString(undefined, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

const timeLabel = (iso) =>
  new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

export default function AiAssistant() {
  const dispatch = useDispatch()
  const { messages, sending, loaded } = useSelector((s) => s.assistant)
  const [text, setText] = useState('')
  const [selectedDay, setSelectedDay] = useState(null)
  const logRef = useRef(null)

  useEffect(() => {
    if (!loaded) dispatch(fetchAssistantHistory())
  }, [loaded, dispatch])

  // Group messages by calendar day.
  const groups = useMemo(() => {
    const map = new Map()
    for (const m of messages) {
      const k = dayKey(m.created_at)
      if (!map.has(k)) map.set(k, [])
      map.get(k).push(m)
    }
    return map
  }, [messages])

  // Days newest-first for the history list.
  const days = useMemo(
    () => Array.from(groups.keys()).sort((a, b) => new Date(b) - new Date(a)),
    [groups],
  )

  const activeDay = selectedDay && groups.has(selectedDay) ? selectedDay : days[0] ?? null
  const shown = activeDay ? groups.get(activeDay) : []

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight
  }, [shown, sending])

  const submit = async (e) => {
    e?.preventDefault()
    const msg = text.trim()
    if (!msg || sending) return
    setText('')
    setSelectedDay(null) // always jump back to today when sending
    dispatch(pushLocalUser(msg))
    await dispatch(sendAssistantMessage(msg))
  }

  const onClear = () => {
    if (window.confirm('Clear the entire AI Assistant history? This cannot be undone.')) {
      dispatch(clearAssistant())
      setSelectedDay(null)
    }
  }

  return (
    <div className="card assistant-card">
      <div className="card-head assistant-head">
        <div>
          <h3>🤖 AI Assistant</h3>
          <p>Ask anything — no HCP needed. Your conversations are saved day-wise.</p>
        </div>
        <button className="ghost-btn" onClick={onClear} disabled={!messages.length}>
          Clear all
        </button>
      </div>

      <div className="assistant-layout">
        <aside className="day-list">
          <div className="section-label">History</div>
          {days.length === 0 && <div className="hint">No conversations yet.</div>}
          {days.map((d) => (
            <button
              key={d}
              className={`day-item ${d === activeDay ? 'active' : ''}`}
              onClick={() => setSelectedDay(d)}
            >
              <span className="day-name">{dayLabel(groups.get(d)[0].created_at)}</span>
              <span className="day-count">{groups.get(d).length}</span>
            </button>
          ))}
        </aside>

        <div className="assistant-main">
          <div className="chat-log" ref={logRef}>
            {messages.length === 0 && (
              <div className="assistant-empty">
                <div className="ae-icon">🤖</div>
                <p>
                  Hi! I'm your AI Assistant. Ask me anything — I'm here even when no
                  doctor is available.
                </p>
              </div>
            )}

            {activeDay && shown.length > 0 && (
              <div className="day-divider">{dayLabel(shown[0].created_at)}</div>
            )}

            {shown.map((m) => (
              <div key={m.id} className={`msg ${m.role}`}>
                <div className="bubble">{m.content}</div>
                <span className="msg-time">{timeLabel(m.created_at)}</span>
              </div>
            ))}

            {sending && (
              <div className="msg assistant">
                <div className="bubble">
                  <span className="dot-typing">
                    <span />
                    <span />
                    <span />
                  </span>
                </div>
              </div>
            )}
          </div>

          <div className="suggestions">
            {SUGGESTIONS.map((s) => (
              <button key={s} className="chip" onClick={() => setText(s)} disabled={sending}>
                {s}
              </button>
            ))}
          </div>

          <form className="chat-input" onSubmit={submit}>
            <input
              placeholder="Ask the AI anything…"
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
            <button className="btn" type="submit" disabled={sending || !text.trim()}>
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
