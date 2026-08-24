import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { StatusBadge } from '../components/StatusBadge';
import { ProgressBar } from '../components/ProgressBar';
import { usePolling } from '../hooks/usePolling';
import { api, Repository, CodeFile } from '../api/client';
import { FileCode, Activity, Hash, Layers } from 'lucide-react';
import './RepositoryPage.css';

export function RepositoryPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const repoId = parseInt(id || '0', 10);
  
  const [repo, setRepo] = useState<Repository | null>(null);
  const [files, setFiles] = useState<CodeFile[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchRepoAndFiles = async () => {
      try {
        setLoading(true);
        const [repoData, filesData] = await Promise.all([
          api.getRepository(repoId),
          api.getFiles(repoId)
        ]);
        setRepo(repoData);
        setFiles(filesData);
        setError(null);
      } catch (err: any) {
        console.error(err);
        setError('Failed to load repository');
      } finally {
        setLoading(false);
      }
    };
    fetchRepoAndFiles();
  }, [repoId]);

  const { status, isPolling } = usePolling(repoId);

  if (loading) return <div className="loading">Loading...</div>;
  if (error || !repo) return <div className="error">{error || 'Repository not found'}</div>;

  const currentStatus = status?.status || repo.status;
  const progress = status?.progress || 0;

  const getLanguageColor = (lang: string) => {
    switch(lang.toLowerCase()) {
      case 'python': return 'blue';
      case 'javascript': return 'yellow';
      case 'typescript': return 'cyan';
      default: return 'gray';
    }
  };

  return (
    <div className="repo-page fade-in">
      <header className="repo-header glass-card">
        <div className="repo-title-row">
          <div>
            <h1 className="gradient-text">{repo.owner} / {repo.name}</h1>
            <p className="repo-meta">Branch: {repo.branch} • Commit: {repo.commit_sha || 'N/A'}</p>
          </div>
          <div className="repo-actions">
            <StatusBadge status={currentStatus} />
            <button 
              className="query-btn"
              disabled={currentStatus?.toLowerCase() !== 'indexed' && currentStatus?.toLowerCase() !== 'completed'}
              onClick={() => navigate(`/repos/${repoId}/query`)}
            >
              Ask Question
            </button>
          </div>
        </div>
        
        {isPolling && (
          <div className="progress-section">
            <ProgressBar progress={progress} label={`Indexing... ${status?.current_step || 'Processing'}`} />
          </div>
        )}
      </header>

      <div className="stats-grid">
        <div className="stat-card glass-card">
          <FileCode className="stat-icon" size={24} />
          <div className="stat-value">{repo.file_count.toLocaleString()}</div>
          <div className="stat-label">Files Indexed</div>
        </div>
        <div className="stat-card glass-card">
          <Hash className="stat-icon" size={24} />
          <div className="stat-value">{repo.symbol_count.toLocaleString()}</div>
          <div className="stat-label">Symbols Extracted</div>
        </div>
        <div className="stat-card glass-card">
          <Layers className="stat-icon" size={24} />
          <div className="stat-value">{repo.chunk_count.toLocaleString()}</div>
          <div className="stat-label">Code Chunks</div>
        </div>
        <div className="stat-card glass-card">
          <Activity className="stat-icon" size={24} />
          <div className="stat-value">{currentStatus}</div>
          <div className="stat-label">Index Status</div>
        </div>
      </div>
      
      <div className="files-section">
        <h3>Files ({files.length})</h3>
        <div className="file-list">
          {files.slice(0, 100).map(file => (
            <div key={file.id} className="file-item glass-card">
              <span className="file-path">{file.path}</span>
              <span className={`file-lang badge-${getLanguageColor(file.language)}`}>
                {file.language}
              </span>
            </div>
          ))}
          {files.length > 100 && <div className="file-item-more">...and {files.length - 100} more</div>}
        </div>
      </div>
    </div>
  );
}
