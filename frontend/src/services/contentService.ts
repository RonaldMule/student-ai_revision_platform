import api from './api';

export interface FileUploadResponse {
  content_id: string;
  filename: string;
  content_type: string;
  size: number;
  status: string;
  message: string;
}

const uploadFile = async (formData: FormData): Promise<FileUploadResponse> => {
  const response = await api.post<FileUploadResponse>('/content/upload/', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const contentApi = {
  uploadFile,
};
