import { useEffect, useState } from 'react'
import './App.css'
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  sendMessage,
  getConversations,
  getConversationMessages,
  createConversation,
  getDocuments,
  getArchivedDocuments,
  uploadDocument,
  deleteDocument,
  archiveDocument,
  restoreDocument,
  deleteConversation,
  registerUser,
  loginUser,
  getCurrentUser,
  logoutUser
} from './services/api'

const EMPLOYEE_ID = 1


function App() {
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [conversations, setConversations] = useState([])
  const [conversationsLoading, setConversationsLoading] = useState(true)
  const [activeConversationId, setActiveConversationId] = useState(null)
  const [documents, setDocuments] = useState([])
  const [documentsLoading, setDocumentsLoading] = useState(true)
  const [archivedDocuments, setArchivedDocuments] = useState([])
  const [showArchivedDocuments, setShowArchivedDocuments] = useState(false)
  const [showDocuments, setShowDocuments] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadStatus, setUploadStatus] = useState('')
  const [currentUser, setCurrentUser] = useState(null)
  const [showAuthPanel, setShowAuthPanel] = useState(false)
const [authLoading, setAuthLoading] = useState(true)
const [authMode, setAuthMode] = useState('login')
const [authName, setAuthName] = useState('')
const [authEmail, setAuthEmail] = useState('')
const [authPassword, setAuthPassword] = useState('')
const [authError, setAuthError] = useState('')


useEffect(() => {

   async function checkLogin() {
    const token = localStorage.getItem('access_token')

    if (token) {
      try {
        const user = await getCurrentUser()
        setCurrentUser(user)
      } catch (error) {
        logoutUser()
        setCurrentUser(null)
      }
    }

    setAuthLoading(false)
  }

  checkLogin()

  async function loadConversations() {
    try {
      const data = await getConversations(EMPLOYEE_ID)
      setConversations(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setConversationsLoading(false)
    }
  }

  async function loadDocuments() {
    try {
      const data = await getDocuments()
      setDocuments(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setDocumentsLoading(false)
    }
  }

  loadConversations()
  loadDocuments()

}, [])

async function handleNewChat() {
  setError('')

  try {
    const newConversation = await createConversation(
      'New Chat',
      EMPLOYEE_ID
    )

    console.log("Created conversation:", newConversation)

    setConversations(previous => [
      newConversation,
      ...previous
    ])

    setActiveConversationId(newConversation.id)
    setMessages([])
    setMessage('')

  } catch (err) {
    console.error("New chat error:", err)
    setError(err.message)
  }
}

async function handleUpload() {
  if (!selectedFile) {
    setUploadStatus('Please select a file first.')
    return
  }

  try {
    setIsUploading(true)
    setUploadStatus('')

    const result = await uploadDocument(selectedFile)

    setUploadStatus(`${result.filename} uploaded successfully.`)
    setSelectedFile(null)

    const updatedDocuments = await getDocuments()
    setDocuments(updatedDocuments)

  } catch (error) {
    setUploadStatus(error.message)
  } finally {
    setIsUploading(false)
  }
}

async function handleLoadArchivedDocuments() {
  try {
    const data = await getArchivedDocuments()
    setArchivedDocuments(data)
    setShowArchivedDocuments(true)
  } catch (error) {
    setUploadStatus(error.message)
  }
}

async function handleRestoreDocument(documentId, filename) {
  try {
    setUploadStatus('')

    await restoreDocument(documentId)

    const updatedArchivedDocuments = await getArchivedDocuments()
    setArchivedDocuments(updatedArchivedDocuments)

    const updatedDocuments = await getDocuments()
    setDocuments(updatedDocuments)

    setUploadStatus(`${filename} restored successfully.`)

  } catch (error) {
    setUploadStatus(error.message)
  }
}
async function handleDeleteDocument(documentId, filename) {
  const confirmed = window.confirm(
    `Are you sure you want to delete "${filename}"?`
  )

  if (!confirmed) {
    return
  }

  try {
    setUploadStatus('')

    await deleteDocument(documentId)

    const updatedDocuments = await getDocuments()
    setDocuments(updatedDocuments)

    setUploadStatus(`${filename} deleted successfully.`)

  } catch (error) {
    setUploadStatus(error.message)
  }
}
async function handleArchiveDocument(documentId, filename) {
  const confirmed = window.confirm(
    `Are you sure you want to archive "${filename}"?`
  )

  if (!confirmed) return

  try {
    setUploadStatus('')

    await archiveDocument(documentId)

    const updatedDocuments = await getDocuments()
    setDocuments(updatedDocuments)

    setUploadStatus(`${filename} archived successfully.`)

  } catch (error) {
    setUploadStatus(error.message)
  }
}
async function handleDeleteConversation(conversationId) {
  const confirmed = window.confirm(
    "Are you sure you want to delete this conversation?"
  )

  if (!confirmed) return

  try {
    await deleteConversation(conversationId, EMPLOYEE_ID)

    setConversations(prev =>
      prev.filter(conversation => conversation.id !== conversationId)
    )

    if (activeConversationId === conversationId) {
      setActiveConversationId(null)
      setMessages([])
    }

  } catch (err) {
    setError(err.message)
  }
}

  async function handleSubmit(event) {
  event.preventDefault()

  const userMessage = message.trim()

  if (!userMessage || loading) return

  setMessages(previous => [
    ...previous,
    { role: 'user', content: userMessage }
  ])

  setMessage('')
  setLoading(true)
  setError('')

  try {
    let conversationId = activeConversationId

    // Create a conversation if none is selected
    if (!conversationId) {
      const newConversation = await createConversation(
        'New Chat',
        EMPLOYEE_ID
      )

      conversationId = newConversation.id

      setActiveConversationId(conversationId)

      setConversations(previous => [
        newConversation,
        ...previous
      ])
    }

    const response = await sendMessage(
      conversationId,
      userMessage
    )

    const aiResponse = response.ai_response

    setMessages(previous => [
      ...previous,
      {
        role: 'assistant',
        content: aiResponse.content,
        sources: aiResponse.sources || []
      }
    ])

    // Refresh conversation titles
    const updatedConversations = await getConversations(EMPLOYEE_ID)
    setConversations(updatedConversations)

  } catch (err) {
    setError(err.message)
  } finally {
    setLoading(false)
  }
}
    // Refresh conversation titles in the sidebar
// const updatedConversations = await getConversations(EMPLOYEE_ID)
// setConversations(updatedConversations)

//     try {
//       const response = await sendMessage(
//         activeConversationId,
//         userMessage
//       )

//       const aiResponse = response.ai_response

//       setMessages(previous => [
//         ...previous,
//         {
//           role: 'assistant',
//           content: aiResponse.content,
//           sources: aiResponse.sources || []
//         }
//       ])
//     } catch (err) {
//       setError(err.message)
//     } finally {
//       setLoading(false)
//     }
//   }
async function handleAuthSubmit(event) {
  event.preventDefault()
  setAuthError('')

  try {
    if (authMode === 'register') {
      await registerUser(authName, authEmail, authPassword)
    }

    await loginUser(authEmail, authPassword)

    const user = await getCurrentUser()
    setCurrentUser(user)
    const updatedConversations = await getConversations(EMPLOYEE_ID)
setConversations(updatedConversations)

const updatedDocuments = await getDocuments()
setDocuments(updatedDocuments)

setShowAuthPanel(false)

    setAuthName('')
    setAuthEmail('')
    setAuthPassword('')
  } catch (error) {
    setAuthError(error.message)
  }
}

function handleLogout() {
  logoutUser()
  setCurrentUser(null)
  setMessages([])
  setConversations([])
  setActiveConversationId(null)
  setDocuments([])
  setArchivedDocuments([])
}
  async function handleSelectConversation(conversationId) {
     console.log("Conversation clicked:", conversationId)

  setActiveConversationId(conversationId)
  setMessages([])
  setError('')

  try {
    const data = await getConversationMessages(conversationId)

    console.log("Messages API response:", data)
    console.log("First message:", data[0])

    const loadedMessages = data.map(item => ({
      role: item.sender === 'user' ? 'user' : 'assistant',
      content: item.content,
      sources: item.sources || []
    }))
    console.log("Mapped messages count:", loadedMessages.length)

    setMessages(loadedMessages)
  } catch (err) {
    setError(err.message)
  }
}



  return (
    <div className="app-shell">

      {/* Sidebar */}
      <aside className="sidebar">

        <div className="brand">
          <span className="brand-icon">AI</span>
          <span>Enterprise Assistant</span>
        </div>

        <button
  className="new-chat-btn"
  type="button"
  onClick={handleNewChat}
>
  + New Chat
</button>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>


        </div>
        <div className="conversation-list">
  {conversationsLoading ? (
    <p>Loading chats...</p>
  ) : (
    conversations.map(conversation => (
      <div
        className={`conversation-item ${
          activeConversationId === conversation.id ? 'active' : ''
        }`}
        key={conversation.id}
      >
        <span
          className="conversation-title"
          onClick={() => handleSelectConversation(conversation.id)}
        >
          {conversation.title}
        </span>

        <button
          className="delete-conversation-btn"
          onClick={() => handleDeleteConversation(conversation.id)}
          title="Delete conversation"
        >
          <svg
  xmlns="http://www.w3.org/2000/svg"
  width="17"
  height="17"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  strokeWidth="2"
  strokeLinecap="round"
  strokeLinejoin="round"
>
  <path d="M3 6h18" />
  <path d="M8 6V4h8v2" />
  <path d="M19 6l-1 14H6L5 6" />
  <path d="M10 11v6" />
  <path d="M14 11v6" />
</svg>
        </button>
      </div>
    ))
  )}
</div>

<button
  type="button"
  className="nav-item"
  onClick={() => setShowDocuments(previous => !previous)}
>
  📄 Documents {showDocuments ? '▲' : '▼'}
</button>
<button
  type="button"
  className="nav-item"
  onClick={handleLoadArchivedDocuments}
>
  📦 Archived Documents
</button>

{showDocuments && (
  <div className="conversation-list">

    <input
      type="file"
      accept=".pdf,.docx,.txt"
      onChange={(event) => {
        setSelectedFile(event.target.files[0] || null)
        setUploadStatus('')
      }}
    />

    <button
      type="button"
      onClick={handleUpload}
      disabled={!selectedFile || isUploading}
    >
      {isUploading ? 'Uploading...' : 'Upload Document'}
    </button>

    {uploadStatus && <p>{uploadStatus}</p>}

    {documentsLoading ? (
      <p>Loading documents...</p>
    ) : documents.length === 0 ? (
      <p>No documents uploaded.</p>
    ) : (
      documents.map(document => (
        <div
          key={document.id}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '10px',
            marginBottom: '8px'
          }}
        >
          <a
            className="conversation-item"
            style={{
              flex: 1,
              display: 'block',
              textDecoration: 'none'
            }}
            href={`https://ai-enterprise-assistant-1.onrender.com/api/documents/${document.id}/view`}
            target="_blank"
            rel="noreferrer"
          >
            📄 {document.filename}
          </a>

          <button
  type="button"
  title="Archive document"
  onClick={() =>
    handleArchiveDocument(
      document.id,
      document.filename
    )
  }
>
  📦
</button>

<button
  type="button"
  title="Delete document"
  aria-label={`Delete ${document.filename}`}
  onClick={() =>
    handleDeleteDocument(
      document.id,
      document.filename
    )
  }
>
  🗑️
</button>
        </div>
      ))
    )}

  </div>
)}
{showArchivedDocuments && (
  <div className="conversation-list">
    <p className="sidebar-label">ARCHIVED DOCUMENTS</p>

    {archivedDocuments.length === 0 ? (
      <p>No archived documents.</p>
    ) : (
      archivedDocuments.map(document => (
        <div
          key={document.id}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            marginBottom: '8px'
          }}
        >
          <span style={{ flex: 1 }}>
            📦 {document.filename}
          </span>
          <button
  type="button"
  title="Restore document"
  onClick={() =>
    handleRestoreDocument(
      document.id,
      document.filename
    )
  }
>
  ↩️ Restore
</button>
        </div>
      ))
    )}
  </div>
)}

        <div className="sidebar-footer">
  <div className="profile-avatar">
    {currentUser?.name?.charAt(0).toUpperCase() || 'G'}
  </div>
  <div>
    <strong>{currentUser ? currentUser.name : 'Guest'}</strong>
    <span>
      {currentUser
        ? currentUser.role.charAt(0).toUpperCase() + currentUser.role.slice(1)
        : 'Public Demo'}
    </span>
  </div>
</div>

      </aside>

      {/* Main Chat Area */}
      <main className="chat-main">

        <header className="topbar">
          <div>
            <p className="eyebrow">WORKSPACE</p>
            <h1>AI Assistant</h1>
          </div>

          <div className="topbar-actions">
  <div className="status-pill">
    <span></span>
    Local AI
  </div>

  {currentUser ? (
    <>
      <span>{currentUser.name}</span>
      <button type="button" onClick={handleLogout}>
        Logout
      </button>
    </>
  ) : (
    <button
      type="button"
      onClick={() => {
        setShowAuthPanel(true)
        setAuthMode('login')
        setAuthError('')
      }}
    >
      Login / Register
    </button>
  )}
</div>
        </header>
        {showAuthPanel && (
  <div className="auth-panel">
    <div className="auth-card">
      <button
        type="button"
        onClick={() => setShowAuthPanel(false)}
      >
        Close
      </button>

      <h2>
        {authMode === 'login' ? 'Welcome Back' : 'Create Account'}
      </h2>

      <form onSubmit={handleAuthSubmit}>
        {authMode === 'register' && (
          <input
            type="text"
            placeholder="Full name"
            value={authName}
            onChange={event => setAuthName(event.target.value)}
            required
          />
        )}

        <input
          type="email"
          placeholder="Email address"
          value={authEmail}
          onChange={event => setAuthEmail(event.target.value)}
          required
        />

        <input
          type="password"
          placeholder="Password"
          value={authPassword}
          onChange={event => setAuthPassword(event.target.value)}
          required
        />

        {authError && <p className="error-message">{authError}</p>}

        <button type="submit">
          {authMode === 'login' ? 'Login' : 'Register'}
        </button>
      </form>

      <button
        type="button"
        onClick={() => {
          setAuthMode(authMode === 'login' ? 'register' : 'login')
          setAuthError('')
        }}
      >
        {authMode === 'login'
          ? 'Create an account'
          : 'Already registered? Login'}
      </button>
    </div>
  </div>
)}

        <section className="chat-content">

          {messages.length === 0 ? (

            <div className="welcome-panel">

              <div className="welcome-icon">✦</div>

              <p className="eyebrow">
                YOUR WORKPLACE KNOWLEDGE, CONNECTED
              </p>

              <h2>How can I help you today?</h2>

              <p>
                Ask questions about your company documents,
                policies, and processes.
              </p>

              <div className="suggestion-grid">
                <div className="suggestion-card">
                  What is our leave policy?
                  <span>Explore employee benefits</span>
                </div>

                <div className="suggestion-card">
                  Is work from home available?
                  <span>Understand remote work policies</span>
                </div>

                <div className="suggestion-card">
                  What are the company holidays?
                  <span>Check the holiday policy</span>
                </div>

                <div className="suggestion-card">
                  Explain our working hours
                  <span>Learn about work schedules</span>
                </div>
              </div>

            </div>

          ) : (

            <div className="message-list">

              {messages.map((item, index) => (
                <div
                  key={index}
                  className={`message-bubble ${item.role}`}
                >
                  <strong>
                    {item.role === 'user' ? 'You' : 'AI Assistant'}
                  </strong>

                  <div className="ai-response-content">
  {item.role === 'user' ? (
    <p>{item.content}</p>
  ) : (
    <ReactMarkdown remarkPlugins={[remarkGfm]}>
      {item.content || ''}
    </ReactMarkdown>
  )}
</div>

                  {item.sources?.length > 0 && (
                    <div className="message-sources">
                      <strong>Sources</strong>

                      {item.sources.map((source, index) => (
  <div key={`${source.document_id}-${index}`}>
                          <span>{source.filename}</span>
                          <span>
                            Page: {source.page_numbers?.join(', ')}
                          </span>

                          {source.view_url && (
                            <a
                              href={`https://ai-enterprise-assistant-1.onrender.com${source.view_url}`}
                              target="_blank"
                              rel="noreferrer"
                            >
                              View document
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}

              {loading && <p>AI Assistant is thinking...</p>}

            </div>

          )}

        </section>

        {/* Message Input */}
        <form className="message-composer" onSubmit={handleSubmit}>

          <textarea
            placeholder="Ask anything about your company..."
            rows="1"
            value={message}
            onChange={event => setMessage(event.target.value)}
          />

          <button
            type="submit"
            disabled={loading || !message.trim()}
          >
            ↑
          </button>

        </form>

        {error && <p className="error-message">{error}</p>}

        <p className="disclaimer">
          Answers are generated from your uploaded company documents.
        </p>

      </main>

    </div>
  )
}

export default App
