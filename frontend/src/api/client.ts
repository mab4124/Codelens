import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export const axiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 120000, // 2min for LLM
});

// Types
export interface Repository {
  id: number;
  github_url: string;
  owner: string;
  name: string;
  branch: string;
  commit_sha?: string;
  status: 'pending' | 'indexing' | 'indexed' | 'failed';
  file_count: number;
  symbol_count: number;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface Citation {
  file_path: string;
  symbol: string;
  start_line: number;
  end_line: number;
  score: number;
}

export interface QueryResponse {
  request_id: string;
  question: string;
  answer: string;
  citations: Citation[];
  retrieval_method: string;
  retrieved_count: number;
  reranked_count: number;
  latency_ms: number;
}

export interface JobStatus {
  job_id: string;
  repository_id: number;
  status: 'queued' | 'running' | 'completed' | 'failed';
  progress: number;
  current_step?: string;
  error?: string;
}

export interface CodeFile {
  id: number;
  path: string;
  language: string;
  size: number;
}

export interface SourceDetail {
  chunk_id: number;
  file_path: string;
  symbol: string;
  symbol_type: string;
  start_line: number;
  end_line: number;
  source_code: string;
  language: string;
  github_url?: string;
}

export const api = {
  async indexRepository(githubUrl: string, branch = 'main') {
    const res = await axiosInstance.post('/repositories/index', { github_url: githubUrl, branch });
    return res.data as { job_id: string; repository_id: number; status: string };
  },
  async getRepositories(): Promise<Repository[]> {
    const res = await axiosInstance.get('/repositories');
    return res.data;
  },
  async getRepository(id: number): Promise<Repository> {
    const res = await axiosInstance.get(`/repositories/${id}`);
    return res.data;
  },
  async getJobStatus(repositoryId: number): Promise<JobStatus> {
    const res = await axiosInstance.get(`/repositories/${repositoryId}/status`);
    return res.data;
  },
  async getFiles(repositoryId: number, language?: string): Promise<CodeFile[]> {
    const params = language ? { language } : {};
    const res = await axiosInstance.get(`/repositories/${repositoryId}/files`, { params });
    return res.data;
  },
  async query(repositoryId: number, question: string, topK = 8, useReranker = true): Promise<QueryResponse> {
    const res = await axiosInstance.post('/query', {
      repository_id: repositoryId,
      question,
      top_k: topK,
      use_reranker: useReranker,
    });
    return res.data;
  },
  async getSource(chunkId: number): Promise<SourceDetail> {
    const res = await axiosInstance.get(`/sources/${chunkId}`);
    return res.data;
  },
};
