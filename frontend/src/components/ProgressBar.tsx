import './ProgressBar.css';

interface ProgressBarProps {
  progress: number;
  label?: string;
}

export function ProgressBar({ progress, label }: ProgressBarProps) {
  const clampedProgress = Math.min(100, Math.max(0, progress));
  
  return (
    <div className="progress-container">
      <div className="progress-header">
        {label && <span className="progress-label">{label}</span>}
        <span className="progress-percent">{Math.round(clampedProgress)}%</span>
      </div>
      <div className="progress-track">
        <div 
          className="progress-fill" 
          style={{ width: `${clampedProgress}%` }}
        />
      </div>
    </div>
  );
}
