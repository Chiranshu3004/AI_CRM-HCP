import { useEffect, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import Sidebar from './components/Sidebar'
import LogInteractionForm from './components/LogInteractionForm'
import ChatInterface from './components/ChatInterface'
import InteractionList from './components/InteractionList'
import AiAssistant from './components/AiAssistant'
import { fetchHcps, selectSelectedHcp } from './store/slices/hcpsSlice'
import { metaApi } from './api/client'

export default function App() {
  const dispatch = useDispatch()
  const hcp = useSelector(selectSelectedHcp)
  const [mode, setMode] = useState('form') // 'form' | 'chat' | 'assistant'
  const [health, setHealth] = useState(null)

  useEffect(() => {
    dispatch(fetchHcps())
    metaApi.health().then(setHealth).catch(() => setHealth({ status: 'down' }))
  }, [dispatch])

  return (
    <div className="app-shell">
      <Sidebar />

      <main className="main">
        <header className="topbar">
          <div>
            <h2>{mode === 'assistant' ? 'AI Assistant' : hcp ? hcp.name : 'Log Interaction'}</h2>
            {hcp && mode !== 'assistant' && (
              <p className="sub">
                {hcp.specialty} · {hcp.institution} · {hcp.city}
              </p>
            )}
          </div>

          <div className="topbar-right">
            <div className={`health ${health?.llm_enabled ? 'ok' : 'warn'}`}>
              <span className="dot-live" />
              {health == null
                ? 'connecting…'
                : health.status === 'down'
                ? 'backend offline'
                : health.llm_enabled
                ? `AI ready · ${health.model}`
                : 'AI key missing'}
            </div>

            <div className="mode-toggle">
              <button className={mode === 'form' ? 'on' : ''} onClick={() => setMode('form')}>
                📋 Form
              </button>
              <button className={mode === 'chat' ? 'on' : ''} onClick={() => setMode('chat')}>
                💬 Chat
              </button>
              <button
                className={mode === 'assistant' ? 'on' : ''}
                onClick={() => setMode('assistant')}
              >
                🤖 AI Assistant
              </button>
            </div>
          </div>
        </header>

        {mode === 'assistant' ? (
          <section className="content-single">
            <AiAssistant />
          </section>
        ) : (
          <section className="content-grid">
            <div className="left-col">
              {mode === 'form' ? <LogInteractionForm /> : <ChatInterface />}
            </div>
            <div className="right-col">
              <InteractionList />
            </div>
          </section>
        )}
      </main>
    </div>
  )
}
