import { useState } from 'react'
import './App.css'

const API_BASE_URL = 'http://127.0.0.1:8000'
const QUESTION_ENDPOINT = `${API_BASE_URL}/sor`

function App() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [sources, setSources] = useState([])
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()

    const trimmedQuestion = question.trim()
    if (!trimmedQuestion || isLoading) return

    setIsLoading(true)
    setError('')
    setAnswer('')
    setSources([])

    try {
      const response = await fetch(QUESTION_ENDPOINT, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          soru: trimmedQuestion,
          top_k: 4,
          esik: 0.3,
        }),
      })

      const data = await response.json().catch(() => null)

      if (!response.ok) {
        const detail = data?.detail || 'Backend isteği başarısız oldu.'
        throw new Error(detail)
      }

      setAnswer(data?.yanit || 'Yanıt alınamadı.')
      setSources(Array.isArray(data?.kaynaklar) ? data.kaynaklar : [])
    } catch (requestError) {
      setError(requestError.message || 'Beklenmeyen bir hata oluştu.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="page-shell">
      <section className="qa-panel">
        <div className="header">
          <p className="eyebrow">RAG destekli güvenlik asistanı</p>
          <h1>Bitkisel Ürün ve Takviye Güvenlik Asistanı</h1>
          <p className="description">
            Bu arayüz backend&apos;deki <code>/sor</code> endpoint&apos;ine soru gönderir.
            Sistem tanı, tedavi, doz veya karışım talimatı vermeden kaynaklı bilgi sunar.
          </p>
        </div>

        <form className="question-form" onSubmit={handleSubmit}>
          <label htmlFor="question">Sorunuz</label>
          <textarea
            id="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Örn: Sarı Kantaron antidepresanlarla etkileşir mi?"
            rows={5}
          />
          <button type="submit" disabled={isLoading || !question.trim()}>
            {isLoading ? 'Soruluyor...' : 'Sor'}
          </button>
        </form>

        {isLoading && (
          <div className="status loading" role="status">
            Yanıt hazırlanıyor...
          </div>
        )}

        {error && (
          <div className="status error" role="alert">
            {error}
          </div>
        )}

        {answer && (
          <section className="answer-card" aria-live="polite">
            <h2>Cevap</h2>
            <p>{answer}</p>

            {sources.length > 0 && (
              <div className="sources">
                <span className="sources-title">Kaynaklar</span>
                <div className="source-list">
                  {sources.map((source, index) => (
                    <span className="source-chip" key={`${source.dosya}-${source.parca_no}-${index}`}>
                      {source.dosya} · parça {source.parca_no} · {source.benzerlik}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </section>
        )}
      </section>
    </main>
  )
}

export default App
