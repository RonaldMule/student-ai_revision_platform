import api from './api';

export interface Subject {
  id: string;
  name: string;
  description: string;
}

export interface Topic {
  id: string;
  name: string;
  description: string;
  subject_id: string;
}

const getSubjects = async (): Promise<Subject[]> => {
  const response = await api.get<Subject[]>('/taxonomy/subjects/');
  return response.data;
};

const getTopics = async (subjectId?: string): Promise<Topic[]> => {
  const params = subjectId ? { subject_id: subjectId } : {};
  const response = await api.get<Topic[]>('/taxonomy/topics/', { params });
  return response.data;
};

export const taxonomyApi = {
  getSubjects,
  getTopics,
};
