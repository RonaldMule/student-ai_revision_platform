import api from './api';
import { Quiz } from '../types/quiz';

export interface PaginatedQuizzes {
  data: Quiz[];
  total: number;
  page: number;
  limit: number;
}

export const getQuizzes = async (params: { page?: number; limit?: number } = {}): Promise<PaginatedQuizzes> => {
  const response = await api.get('/quizzes', { params });
  return response.data;
};

export const getQuizById = async (id: string): Promise<Quiz> => {
  const response = await api.get(`/quizzes/${id}`);
  return response.data;
};

export const submitQuiz = async (id: string, answers: Record<string, string>): Promise<any> => {
  const response = await api.post(`/quizzes/${id}/submit`, { answers });
  return response.data;
};
