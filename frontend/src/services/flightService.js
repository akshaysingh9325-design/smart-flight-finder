import api from './api';

export const flightService = {
  searchFlights: async (searchParams) => {
    const response = await api.post('/api/flights/search', searchParams);
    return response.data;
  },

  getFlightDetails: async (flightId) => {
    const response = await api.get(`/flights/${flightId}`);
    return response.data;
  },

  getSearchHistory: async (limit = 10) => {
    const response = await api.get('/search-history', { params: { limit } });
    return response.data;
  },

  getSavedFlights: async () => {
    const response = await api.get('/saved-flights');
    return response.data;
  },

  saveFlight: async (flightData) => {
    const response = await api.post('/saved-flights', flightData);
    return response.data;
  },

  deleteSavedFlight: async (savedId) => {
    await api.delete(`/saved-flights/${savedId}`);
    return true;
  },

  revalidateFlight: async (payload) => {
    const response = await api.post('/flights/revalidate', payload);
    return response.data;
  },

  getFareProviders: async () => {
    const response = await api.get('/api/flights/providers');
    return response.data;
  },

  getCheapestFlight: async (searchParams) => {
    const response = await api.get('/flights/cheapest', { params: searchParams });
    return response.data;
  },

  getApiStatus: async () => {
    const response = await api.get('/api/flights/providers');
    return response.data;
  },

  checkFlightsHealth: async () => {
    const response = await api.get('/api/flights/health');
    return response.data;
  },

  getFareHistory: async (origin, destination) => {
    const response = await api.get('/flights/fare-history', { params: { origin, destination } });
    return response.data;
  },

  createBooking: async (bookingData) => {
    const response = await api.post('/bookings', bookingData);
    return response.data;
  },

  getBookingByPnr: async (pnr) => {
    const response = await api.get(`/bookings/${pnr}`);
    return response.data;
  },

  getDashboardStats: async () => {
    const response = await api.get('/dashboard-stats');
    return response.data;
  },

  checkHealth: async () => {
    const response = await api.get('/health');
    return response.data;
  },
};
