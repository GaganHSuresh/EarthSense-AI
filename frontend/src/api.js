import axios from 'axios';

const API_BASE_URL = '';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const performFullAnalysis = async (imageFile) => {
  const formData = new FormData();
  formData.append('file', imageFile);

  try {
    const response = await api.post('/api/analyze/full', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  } catch (error) {
    console.error('Error during full analysis:', error);
    throw error;
  }
};

export const getHealth = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;
