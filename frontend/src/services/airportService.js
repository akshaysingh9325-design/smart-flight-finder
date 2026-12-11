import api from './api';

const FALLBACK_AIRPORTS = [
  { id: 2314, name: 'Indira Gandhi International Airport', iata_code: 'DEL', city: 'Delhi', country: 'India' },
  { id: 2318, name: 'Chhatrapati Shivaji Maharaj International Airport', iata_code: 'BOM', city: 'Mumbai', country: 'India' },
  { id: 2311, name: 'Pune Airport', iata_code: 'PNQ', city: 'Pune', country: 'India' },
  { id: 2310, name: 'Kempegowda International Airport', iata_code: 'BLR', city: 'Bengaluru', country: 'India' },
  { id: 2315, name: 'Rajiv Gandhi International Airport', iata_code: 'HYD', city: 'Hyderabad', country: 'India' },
  { id: 2312, name: 'Chennai International Airport', iata_code: 'MAA', city: 'Chennai', country: 'India' },
  { id: 2313, name: 'Netaji Subhash Chandra Bose International Airport', iata_code: 'CCU', city: 'Kolkata', country: 'India' },
  { id: 2316, name: 'Chaudhary Charan Singh International Airport', iata_code: 'LKO', city: 'Lucknow', country: 'India' },
  { id: 2317, name: 'Jay Prakash Narayan Airport', iata_code: 'PAT', city: 'Patna', country: 'India' },
  { id: 2329, name: 'Sardar Vallabhbhai Patel International Airport', iata_code: 'AMD', city: 'Ahmedabad', country: 'India' },
  { id: 2330, name: 'Jaipur International Airport', iata_code: 'JAI', city: 'Jaipur', country: 'India' },
  { id: 2319, name: 'Dabolim Airport', iata_code: 'GOI', city: 'Goa', country: 'India' },
  { id: 2320, name: 'Manohar International Airport', iata_code: 'GOX', city: 'Goa (Mopa)', country: 'India' },
  { id: 2321, name: 'Dehradun Airport', iata_code: 'DED', city: 'Dehradun', country: 'India' },
  { id: 2322, name: 'Dubai International Airport', iata_code: 'DXB', city: 'Dubai', country: 'United Arab Emirates' },
  { id: 2323, name: 'London Heathrow Airport', iata_code: 'LHR', city: 'London', country: 'United Kingdom' },
  { id: 2324, name: 'John F. Kennedy International Airport', iata_code: 'JFK', city: 'New York', country: 'United States' },
  { id: 2325, name: 'Singapore Changi Airport', iata_code: 'SIN', city: 'Singapore', country: 'Singapore' },
  { id: 2326, name: 'Suvarnabhumi Airport', iata_code: 'BKK', city: 'Bangkok', country: 'Thailand' },
  { id: 2327, name: 'Hamad International Airport', iata_code: 'DOH', city: 'Doha', country: 'Qatar' },
  { id: 2328, name: 'Abu Dhabi International Airport', iata_code: 'AUH', city: 'Abu Dhabi', country: 'United Arab Emirates' }
];

export const airportService = {
  searchAirports: async (query, limit = 10) => {
    if (!query || query.trim().length === 0) return [];
    const cleanQ = query.trim().toLowerCase();
    try {
      const response = await api.get('/airports/search', {
        params: { q: query.trim(), limit },
      });
      if (Array.isArray(response.data) && response.data.length > 0) {
        return response.data;
      }
    } catch (err) {
      console.warn('Backend search unreachable, using fallback airports list:', err.message);
    }

    // Fallback search across popular airports
    return FALLBACK_AIRPORTS.filter(
      (a) =>
        a.iata_code.toLowerCase().includes(cleanQ) ||
        a.city.toLowerCase().includes(cleanQ) ||
        a.name.toLowerCase().includes(cleanQ)
    ).slice(0, limit);
  },

  getPopularAirports: async () => {
    try {
      const response = await api.get('/airports/popular');
      if (Array.isArray(response.data) && response.data.length > 0) {
        return response.data;
      }
    } catch (err) {
      console.warn('Popular airports API unreachable, using fallback list');
    }
    return FALLBACK_AIRPORTS.slice(0, 8);
  },

  getAirportByIata: async (iataCode) => {
    if (!iataCode) return null;
    try {
      const response = await api.get(`/airports/${iataCode}`);
      if (response.data) return response.data;
    } catch (err) {
      console.warn(`Error fetching airport ${iataCode}:`, err);
    }
    return FALLBACK_AIRPORTS.find((a) => a.iata_code.toUpperCase() === iataCode.toUpperCase()) || null;
  },
};
