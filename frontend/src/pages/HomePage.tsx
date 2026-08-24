import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Network, BookOpen, Bot } from 'lucide-react';
import { api, Repository } from '../api/client';
import { Toast } from '../components/Toast/Toast';
import './HomePage.css';

export function HomePage() {
  const [url, setUrl] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    fetchRepositories();
  }, []);

  const fetchRepositories = async () => {
    try {
      const repos = await api.getRepositories();
      setRepositories(repos);
    } catch (error) {
      console.error('Failed to fetch repositories:', error);
    }
  };

  const handleIndex = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url) return;
    
    setIsLoading(true);
    try {
      const res = await api.indexRepository(url, 'main');
      setToast({ message: 'Repository indexed successfully!', type: 'success' });
      setTimeout(() => {
        navigate(`/repos/${res.repository_id}`);
      }, 1500);
    } catch (error: any) {
      console.error(error);
      setToast({ message: error.response?.data?.detail || 'Failed to index repository', type: 'error' });
      setIsLoading(false);
    }
  };

  return (
    <div className="home-container">
      {toast && (
        <Toast
          message={toast.message}
          type={toast.type}
          onClose={() => setToast(null)}
        />
      )}
      <div className="hero-section">
        <h1 className="gradient-text hero-title">CodeLens</h1>
        <h2 className="hero-subtitle">AI Software Engineering Assistant</h2>
        <p className="hero-desc">Understand, navigate, and query any codebase instantly.</p>
        
        <form className="quick-start-form glass-card" onSubmit={handleIndex}>
          <input 
            type="url" 
            placeholder="Enter GitHub URL (e.g., https://github.com/facebook/react)" 
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="url-input"
            required
          />
          <button type="submit" className="index-button" disabled={isLoading}>
            {isLoading ? 'Indexing...' : 'Index Repository'}
          </button>
        </form>
      </div>

      <div className="repositories-section">
        <h3>Recent Repositories</h3>
        {repositories.length > 0 ? (
          <div className="repo-list">
            {repositories.map(repo => (
              <div 
                key={repo.id} 
                className="repo-item glass-card"
                onClick={() => navigate(`/repos/${repo.id}`)}
              >
                <div className="repo-info">
                  <span className="repo-name">{repo.owner}/{repo.name}</span>
                  <span className="repo-status">{repo.status}</span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p>No repositories indexed yet.</p>
        )}
      </div>

      <div className="features-grid">
        <div className="feature-card glass-card">
          <Search className="feature-icon" size={32} />
          <h3>Semantic Search</h3>
          <p>Find exact code snippets using natural language.</p>
        </div>
        <div className="feature-card glass-card">
          <Network className="feature-icon" size={32} />
          <h3>Code Graph</h3>
          <p>Understand dependencies and symbol relationships.</p>
        </div>
        <div className="feature-card glass-card">
          <BookOpen className="feature-icon" size={32} />
          <h3>Citations</h3>
          <p>Every answer is backed by exact file references.</p>
        </div>
        <div className="feature-card glass-card">
          <Bot className="feature-icon" size={32} />
          <h3>AI Analysis</h3>
          <p>Deep code comprehension powered by LLMs.</p>
        </div>
      </div>
      
      {/* Animated background particles effect can be added here */}
      <div className="bg-glow"></div>
    </div>
  );
}
