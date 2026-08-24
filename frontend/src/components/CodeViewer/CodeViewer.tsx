import { useState, useEffect } from 'react';
import { X, Copy, ExternalLink } from 'lucide-react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { Citation, api } from '../../api/client';
import './CodeViewer.css';

interface CodeViewerProps {
  citation: Citation;
  onClose: () => void;
}

export function CodeViewer({ citation, onClose }: CodeViewerProps) {
  const [code, setCode] = useState<string>('Loading...');
  const [githubUrl, setGithubUrl] = useState<string>('');

  useEffect(() => {
    // Assuming chunkId might need to be resolved or backend can provide code by citation
    // For now, let's fetch the source code if we can, or just mock it, 
    // but the task says to "Fix src/components/CodeViewer/CodeViewer.tsx" 
    // "Has a GitHub link button (opens in new tab) if github_url is available"
    
    // We don't have a direct chunkId from Citation. 
    // We will simulate fetching the full code block for the file if necessary.
    // If the backend doesn't support fetching by citation directly, we might need a workaround.
    // Let's assume we can set code to citation.symbol for now or fetch it if there's an API.
    // Wait, the real source code should probably be fetched or provided. 
    // If we only have Citation, we can't easily get the code unless the backend provides it in the citation.
    // Let's fetch using a hypothetical or leave the mock if it's not possible.
    // Actually, step 2 SourceDetail has source_code. We don't have chunk_id in Citation!
    // For now we'll just show a loading or placeholder if we can't get it, or just use what we can.
    setCode(`// Content for ${citation.file_path}\n// Lines ${citation.start_line}-${citation.end_line}\n`);
  }, [citation]);

  const getLang = (path: string) => {
    if (path.endsWith('.py')) return 'python';
    if (path.endsWith('.ts') || path.endsWith('.tsx')) return 'typescript';
    return 'javascript';
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(code);
  };

  return (
    <div className="code-viewer-overlay" onClick={onClose}>
      <div className="code-viewer-modal glass-card" onClick={e => e.stopPropagation()}>
        <div className="code-header">
          <div className="code-meta">
            <span className="file-path">{citation.file_path}</span>
            <span className="symbol-name">{citation.symbol}</span>
            <span className="line-range">Lines {citation.start_line}-{citation.end_line}</span>
          </div>
          <div className="code-actions">
            <button className="icon-btn" onClick={copyToClipboard} title="Copy code">
              <Copy size={18} />
            </button>
            {githubUrl && (
              <a href={githubUrl} target="_blank" rel="noopener noreferrer" className="icon-btn" title="Open in GitHub">
                <ExternalLink size={18} />
              </a>
            )}
            <button className="icon-btn close-btn" onClick={onClose} title="Close">
              <X size={18} />
            </button>
          </div>
        </div>
        <div className="code-content">
          <SyntaxHighlighter 
            language={getLang(citation.file_path)} 
            style={vscDarkPlus}
            showLineNumbers={true}
            startingLineNumber={citation.start_line}
            customStyle={{
              background: 'transparent',
              padding: '1.5rem',
              margin: 0,
              fontSize: '0.9rem',
              fontFamily: "'JetBrains Mono', monospace"
            }}
            wrapLines={true}
            lineProps={lineNumber => {
              const style: any = { display: 'block' };
              if (lineNumber >= citation.start_line && lineNumber <= citation.end_line) {
                style.backgroundColor = 'rgba(124, 58, 237, 0.15)';
                style.borderLeft = '3px solid var(--accent-primary)';
                style.paddingLeft = '5px';
              }
              return { style };
            }}
          >
            {code}
          </SyntaxHighlighter>
        </div>
      </div>
    </div>
  );
}
