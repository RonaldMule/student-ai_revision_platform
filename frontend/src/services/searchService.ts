import api from './api';

export interface SearchResultItem {
  id: string;
  title: string;
  content: string;
  source: string;
  score?: number;
  metadata?: Record<string, any>;
}

export interface SearchResponse {
  query: string;
  results: SearchResultItem[];
  total: number;
}

export const searchApi = async (query: string): Promise<SearchResponse> => {
  if (!query.trim()) {
    return { query: '', results: [], total: 0 };
  }
  try {
    const response = await api.get<SearchResponse>('/search', {
      params: { q: query },
    });
    return response.data;
  } catch (error) {
    console.error('Search API error:', error);
    throw error;
  }
};
