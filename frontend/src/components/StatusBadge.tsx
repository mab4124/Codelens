import './StatusBadge.css';

interface StatusBadgeProps {
  status: 'pending' | 'indexing' | 'indexed' | 'failed' | string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const getStatusInfo = () => {
    switch (status.toLowerCase()) {
      case 'indexing':
        return { color: 'violet', label: 'Indexing' };
      case 'indexed':
      case 'completed':
        return { color: 'green', label: 'Indexed' };
      case 'failed':
        return { color: 'red', label: 'Failed' };
      case 'pending':
      default:
        return { color: 'gray', label: 'Pending' };
    }
  };

  const { color, label } = getStatusInfo();

  return (
    <div className={`status-badge badge-${color}`}>
      <span className={`status-dot ${status === 'indexing' ? 'pulsing' : ''}`}></span>
      {label}
    </div>
  );
}
