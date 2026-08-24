import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { Send, Clock, Zap } from 'lucide-react';
import { api, QueryResponse, Citation } from '../api/client';
import { CodeViewer } from '../components/CodeViewer/CodeViewer';
import './QueryPage.css';

export function QueryPage() {
  const { id } = useParams<{ id: string }>();
  const repoId = parseInt(id || '0', 10);
  
  const [question, setQuestion] = useState('');
  const [isQuerying, setIsQuerying] = useState(false);
  const [response, setResponse] = useState<QueryResponse | null>(null);
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null);

  const handleQuery = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!question.trim() || isQuerying) return;
    
    setIsQuerying(true);
    try {
      const result = await api.query(repoId, question, 8, true);
      setResponse(result);
      setIsQuerying(false);
    } catch (err) {
      console.error(err);
      setIsQuerying(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      handleQuery();
    }
  };

  return (
    <div className="query-layout">
      <div className="query-main">
        <div className="input-section glass-card">
          <textarea
            className="query-input"
            placeholder="Ask a question about the codebase... (⌘+Enter to submit)"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={4}
          />
          <div className="input-footer">
            <span className="shortcut-hint">⌘ + Enter</span>
            <button 
              className="submit-btn" 
              onClick={() => handleQuery()} 
              disabled={isQuerying || !question.trim()}
            >
              <Send size={18} />
              <span>Ask CodeLens</span>
            </button>
          </div>
        </div>

        {isQuerying && (
          <div className="loading-skeleton glass-card">
            <div className="pulse-line width-80"></div>
            <div className="pulse-line width-100"></div>
            <div className="pulse-line width-60"></div>
          </div>
        )}

        {response && !isQuerying && (
          <div className="answer-section glass-card fade-in">
            <div className="answer-meta">
              <span className="meta-badge"><Clock size={14} /> {response.latency_ms}ms</span>
              <span className="meta-badge"><Zap size={14} /> {response.retrieval_method} search</span>
            </div>
            <div className="answer-content">
              {response.answer.split('\n').map((para, idx) => (
                <p key={idx}>{para}</p>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="sources-sidebar">
        <h3 className="sources-title">Sources</h3>
        {response?.citations.map((cite, idx) => (
          <div 
            key={idx} 
            className="source-card glass-card fade-in" 
            style={{ animationDelay: `${idx * 0.1}s` }}
            onClick={() => setActiveCitation(cite)}
          >
            <div className="source-header">
              <span className="source-file" title={cite.file_path}>{cite.file_path.split('/').pop()}</span>
              <div className="score-bar-container" title={`Relevance: ${Math.round(cite.score * 100)}%`}>
                <div className="score-bar" style={{ width: `${cite.score * 100}%`, backgroundColor: `hsl(${cite.score * 120}, 70%, 50%)` }} />
              </div>
            </div>
            <div className="source-symbol">{cite.symbol}</div>
            <div className="source-lines">Lines {cite.start_line}-{cite.end_line}</div>
          </div>
        ))}
        {!response && !isQuerying && (
          <div className="empty-sources">
            Submit a query to see relevant code sources.
          </div>
        )}
      </div>

      {activeCitation && (
        <CodeViewer 
          citation={activeCitation} 
          onClose={() => setActiveCitation(null)} 
        />
      )}
    </div>
  );
}
