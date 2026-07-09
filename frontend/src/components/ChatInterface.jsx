import { useEffect, useRef, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { sendMessage, pushUserMessage } from '../store/slices/chatSlice'
import { fetchInteractions, fetchFollowUps } from '../store/slices/interactionsSlice'
import { selectSelectedHcp } from '../store/slices/hcpsSlice'

const SUGGESTIONS = [
  'Log a visit with this HCP: discussed CardioGuard, very positive, left 2 samples.',
  'Show me the interaction history for this doctor.',
  'Schedule a follow-up call next Tuesday to share dosing data.',
  'What is the next best action for this HCP?',
]

// Friendly label + icon for each agent tool.
const TOOL_META = {
  log_interaction: { icon: '📝', label: 'Logged interaction' },
  edit_interaction: { icon: '✏️', label: 'Edited interaction' },
  get_interaction_history: { icon: '📜', label: 'Fetched history' },
  get_hcp_details: { icon: '👤', label: 'HCP details' },
  schedule_follow_up: { icon: '📅', label: 'Scheduled follow-up' },
  suggest_next_best_action: { icon: '💡', label: 'Next best action' },
}

// Turn snake_case keys into readable labels.
const humanizeKey = (k) =>
  k.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())

const looksLikeDate = (v) => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v)

const fmtValue = (v) => {
  if (v == null || v === '') return '—'
  if (Array.isArray(v)) return v.length ? v.join(', ') : '—'
  if (looksLikeDate(v)) {
    try {
      return new Date(v).toLocaleDateString(undefined, {
        weekday: 'short', day: 'numeric', month: 'short', year: 'numeric',
      })
    } catch {
      return String(v)
    }
  }
  return String(v)
}

// Fields we hide from the detail view (noise / internal).
const HIDDEN_FIELDS = new Set(['status', 'action', 'note'])

function ToolTrace({ trace }) {
  const meta = TOOL_META[trace.tool] || { icon: '🛠', label: trace.tool }

  let result = {}
  try {
    result = typeof trace.result === 'string' ? JSON.parse(trace.result) : trace.result || {}
  } catch {
    result = {}
  }

  const isError = result.status === 'error'
  // Build the detail rows from the tool result, falling back to the args.
  const source = Object.keys(result).length ? result : trace.args || {}
  const rows = Object.entries(source).filter(
    ([k, v]) => !HIDDEN_FIELDS.has(k) && typeof v !== 'object',
  )

  return (
    <div className="tool-trace">
      <span className={`tool-name ${isError ? 'err' : ''}`}>
        {meta.icon} {meta.label}
      </span>
      {isError ? (
        <div className="tool-card err">{result.message || 'Something went wrong.'}</div>
      ) : (
        rows.length > 0 && (
          <div className="tool-card">
            {rows.map(([k, v]) => (
              <div className="tool-row" key={k}>
                <span className="tool-k">{humanizeKey(k)}</span>
                <span className="tool-v">{fmtValue(v)}</span>
              </div>
            ))}
          </div>
        )
      )}
    </div>
  )
}

export default function ChatInterface() {
  const dispatch = useDispatch()
  const hcp = useSelector(selectSelectedHcp)
  const { messages, sending } = useSelector((s) => s.chat)
  const [text, setText] = useState('')
  const logRef = useRef(null)

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight
  }, [messages, sending])

  const submit = async (e) => {
    e?.preventDefault()
    const msg = text.trim()
    if (!msg || sending) return
    setText('')
    dispatch(pushUserMessage(msg))
    const res = await dispatch(sendMessage({ message: msg, hcpId: hcp?.id ?? null }))
    // Refresh the interaction list and follow-ups — the agent may have created/edited one.
    if (sendMessage.fulfilled.match(res) && hcp) {
      dispatch(fetchInteractions(hcp.id))
      dispatch(fetchFollowUps(hcp.id))
    }
  }

  return (
    <div className="card chat-wrap">
      <div className="card-head">
        <h3>Conversational Log · LangGraph Agent</h3>
        <p>
          Natural-language logging. The agent decides which of its 6 tools to call — each
          call is traced below so you can see it working.
        </p>
      </div>

      <div className="chat-log" ref={logRef}>
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="bubble">{m.content}</div>
            {m.toolCalls?.length > 0 && (
              <div className="tool-traces">
                {m.toolCalls.map((t, j) => (
                  <ToolTrace trace={t} key={j} />
                ))}
              </div>
            )}
          </div>
        ))}
        {sending && (
          <div className="msg assistant">
            <div className="bubble">
              <span className="dot-typing"><span /><span /><span /></span>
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
          placeholder={hcp ? `Message about ${hcp.name}…` : 'Type a message…'}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <button className="btn" type="submit" disabled={sending || !text.trim()}>
          Send
        </button>
      </form>
    </div>
  )
}
