import { useState, useEffect } from 'react';
import { api, JobStatus } from '../api/client';

export function usePolling(repositoryId: number, intervalMs = 2000) {
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [isPolling, setIsPolling] = useState(true);

  useEffect(() => {
    let timeoutId: ReturnType<typeof setTimeout>;

    const poll = async () => {
      if (!isPolling) return;
      try {
        const data = await api.getJobStatus(repositoryId);
        setStatus(data);
        if (data.status === 'completed' || data.status === 'failed') {
          setIsPolling(false);
        } else {
          timeoutId = setTimeout(poll, intervalMs);
        }
      } catch (err) {
        console.error('Failed to poll status', err);
        // Might want to stop on repeated failures or backoff
        timeoutId = setTimeout(poll, intervalMs * 2);
      }
    };

    poll();

    return () => {
      if (timeoutId) clearTimeout(timeoutId);
    };
  }, [repositoryId, intervalMs, isPolling]);

  return { status, isPolling };
}
