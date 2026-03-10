import AsyncStorage from '@react-native-async-storage/async-storage';

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

async function getToken(): Promise<string | null> {
  return await AsyncStorage.getItem('auth_token');
}

async function apiCall(endpoint: string, options: RequestInit = {}): Promise<any> {
  const token = await getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };
  if (token) {
    headers['authorization'] = `Bearer ${token}`;
  }

  const url = `${BASE_URL}/api${endpoint}`;
  const response = await fetch(url, { ...options, headers });
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Errore sconosciuto' }));
    throw new Error(error.detail || `Errore ${response.status}`);
  }
  return response.json();
}

// Auth
export const authApi = {
  register: (data: { name: string; email: string; password: string; company?: string }) =>
    apiCall('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  login: (data: { email: string; password: string }) =>
    apiCall('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
};

// Clients
export const clientsApi = {
  getAll: () => apiCall('/clients'),
  create: (data: any) => apiCall('/clients', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: string, data: any) => apiCall(`/clients/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: string) => apiCall(`/clients/${id}`, { method: 'DELETE' }),
};

// Movements
export const movementsApi = {
  getAll: (params?: { client_id?: string; movement_type?: string; pallet_type?: string; search?: string }) => {
    const query = params ? '?' + new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v))
    ).toString() : '';
    return apiCall(`/movements${query}`);
  },
  create: (data: any) => apiCall('/movements', { method: 'POST', body: JSON.stringify(data) }),
  createBatch: (data: { movement_type: string; items: { pallet_type: string; quantity: number }[]; client_id: string; client_name: string; notes?: string; location?: string; movement_date?: string }) =>
    apiCall('/movements/batch', { method: 'POST', body: JSON.stringify(data) }),
  delete: (id: string) => apiCall(`/movements/${id}`, { method: 'DELETE' }),
  getBalance: (clientId?: string) => {
    const query = clientId ? `?client_id=${clientId}` : '';
    return apiCall(`/movements/balance${query}`);
  },
  getExportPdfUrl: async (month?: number, year?: number) => {
    const token = await getToken();
    const now = new Date();
    const m = month || now.getMonth() + 1;
    const y = year || now.getFullYear();
    return `${BASE_URL}/api/movements/export-pdf?token=${token}&month=${m}&year=${y}`;
  },
};

// Dashboard
export const dashboardApi = {
  getStats: () => apiCall('/dashboard/stats'),
};

// Reports
export const reportsApi = {
  get: (params?: { period?: string; client_id?: string }) => {
    const query = params ? '?' + new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v))
    ).toString() : '';
    return apiCall(`/reports${query}`);
  },
  getPdfUrl: async (period: string = 'monthly') => {
    const token = await getToken();
    return `${BASE_URL}/api/reports/pdf?token=${token}&period=${period}`;
  },
};
