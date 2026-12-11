import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Plane, ArrowLeftRight, Calendar, Users, Briefcase, Search,
  Award, TrendingDown, Globe2, ShieldCheck, Sparkles, MapPin, Layers
} from 'lucide-react';
import AirportInput from '../components/AirportInput';
import DatePicker, { toDateString } from '../components/DatePicker';
import { airportService } from '../services/airportService';
import { useCurrency } from '../context/CurrencyContext';

export default function HomePage() {
  const navigate = useNavigate();
  const { currency, setCurrency } = useCurrency();

  // Search form state
  const [tripType, setTripType] = useState('one_way');
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);

  // Departure & Return dates start clean and blank (dd/mm/yyyy format)
  // No automatic pre-filling so passenger chooses their own travel dates
  const [departureDate, setDepartureDate] = useState('');
  const [returnDate, setReturnDate] = useState('');
  const [adults, setAdults] = useState(1);
  const [children, setChildren] = useState(0);
  const [infants, setInfants] = useState(0);
  const [cabinClass, setCabinClass] = useState('economy');
  const [selectedProvider, setSelectedProvider] = useState('both');
  const [searchCurrency, setSearchCurrency] = useState(currency || 'INR');
  const [popularAirports, setPopularAirports] = useState([]);
  const [formError, setFormError] = useState('');

  useEffect(() => {
    // Load popular airports without forcing default origin/destination
    // Both boxes remain clean and blank so passenger can enter their own route
    const loadDefaults = async () => {
      try {
        const popular = await airportService.getPopularAirports();
        if (Array.isArray(popular)) {
          setPopularAirports(popular.slice(0, 8));
        } else {
          setPopularAirports([]);
        }
      } catch (e) {
        console.error(e);
      }
    };
    loadDefaults();
  }, []);

  const handleSwap = () => {
    const temp = origin;
    setOrigin(destination);
    setDestination(temp);
  };

  const handleSearch = (e) => {
    e.preventDefault();
    setFormError('');

    if (!origin) {
      setFormError('Please select a valid origin airport.');
      return;
    }
    if (!destination) {
      setFormError('Please select a valid destination airport.');
      return;
    }
    if (origin.iata_code === destination.iata_code) {
      setFormError('Origin and destination airports cannot be the same.');
      return;
    }
    if (!departureDate) {
      setFormError('Please choose your departure date.');
      return;
    }
    if (tripType === 'return' && !returnDate) {
      setFormError('Please choose your return date for the round-trip.');
      return;
    }

    const totalTravelers = adults + children + infants;
    // Build URL query parameters
    const params = new URLSearchParams({
      origin: origin.iata_code,
      destination: destination.iata_code,
      departureDate,
      passengers: totalTravelers.toString(),
      adults: adults.toString(),
      children: children.toString(),
      infants: infants.toString(),
      cabinClass,
      currency: searchCurrency,
      provider: selectedProvider
    });

    if (tripType === 'return' && returnDate) {
      params.append('returnDate', returnDate);
    }

    navigate(`/search?${params.toString()}`);
  };

  const handleSelectPopular = (airport) => {
    setDestination(airport);
    window.scrollTo({ top: 120, behavior: 'smooth' });
  };

  return (
    <div className="space-y-16 pb-16">
      {/* Hero Section */}
      <section className="relative bg-gradient-to-b from-navy-900 via-navy-800 to-navy-900 text-white pt-16 pb-28 px-4 sm:px-6 lg:px-8 overflow-hidden">
        {/* Subtle decorative background circles */}
        <div className="absolute top-0 right-1/4 w-96 h-96 bg-skybrand-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/3 w-80 h-80 bg-skybrand-400/10 rounded-full blur-2xl pointer-events-none" />

        <div className="max-w-5xl mx-auto text-center relative z-10">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/10 border border-white/15 text-skybrand-300 text-xs font-semibold uppercase tracking-wider mb-6 backdrop-blur-xs">
            <Sparkles className="w-3.5 h-3.5" />
            Next-Gen Flight Price Comparison Platform
          </div>

          <h1 className="text-3xl sm:text-5xl lg:text-6xl font-black tracking-tight text-white leading-tight">
            Compare Global Flights. <br className="hidden sm:inline" />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-skybrand-300 to-skybrand-400">
              Discover the Lowest Fare.
            </span>
          </h1>

          <p className="mt-4 text-base sm:text-lg text-slate-300 max-w-2xl mx-auto font-normal leading-relaxed">
            Search 6,000+ verified commercial airports worldwide. Instant multi-carrier price comparison, intelligent recommendations, and zero hidden markups.
          </p>
        </div>
      </section>

      {/* Main Flight Search Box (Floating overlap on Hero) */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 -mt-20 relative z-20">
        <div className="bg-white rounded-3xl shadow-xl border border-slate-200/80 p-6 sm:p-8 backdrop-blur-md">
          {/* Trip Type & Cabin Class Selector */}
          <div className="flex flex-wrap items-center justify-between gap-4 pb-6 border-b border-slate-100">
            <div className="flex items-center bg-slate-100 p-1 rounded-xl">
              <button
                type="button"
                onClick={() => setTripType('one_way')}
                className={`px-4 py-2 rounded-lg text-xs font-bold transition-all ${
                  tripType === 'one_way'
                    ? 'bg-white text-navy-900 shadow-xs'
                    : 'text-slate-600 hover:text-navy-900'
                }`}
              >
                One-Way
              </button>
              <button
                type="button"
                onClick={() => setTripType('return')}
                className={`px-4 py-2 rounded-lg text-xs font-bold transition-all ${
                  tripType === 'return'
                    ? 'bg-white text-navy-900 shadow-xs'
                    : 'text-slate-600 hover:text-navy-900'
                }`}
              >
                Round-Trip
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              {/* Adults */}
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                <Users className="w-4 h-4 text-slate-400" />
                <span className="text-xs font-semibold text-slate-700">Adults:</span>
                <select
                  value={adults}
                  onChange={(e) => {
                    const nextAdults = Number(e.target.value);
                    setAdults(nextAdults);
                    if (infants > nextAdults) setInfants(nextAdults);
                  }}
                  aria-label="Adults"
                  className="bg-transparent text-xs font-bold text-navy-900 focus:outline-none cursor-pointer"
                >
                  {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>

              {/* Children */}
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                <span className="text-xs font-semibold text-slate-700">Children (2-11):</span>
                <select
                  value={children}
                  onChange={(e) => setChildren(Number(e.target.value))}
                  aria-label="Children"
                  className="bg-transparent text-xs font-bold text-navy-900 focus:outline-none cursor-pointer"
                >
                  {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>

              {/* Infants */}
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                <span className="text-xs font-semibold text-slate-700">Infants (&lt;2):</span>
                <select
                  value={infants}
                  onChange={(e) => setInfants(Number(e.target.value))}
                  aria-label="Infants"
                  className="bg-transparent text-xs font-bold text-navy-900 focus:outline-none cursor-pointer"
                >
                  {Array.from({ length: Math.min(adults, 4) + 1 }, (_, i) => i).map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </div>

              {/* Cabin Class */}
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                <Briefcase className="w-4 h-4 text-slate-400" />
                <span className="text-xs font-semibold text-slate-700">Class:</span>
                <select
                  value={cabinClass}
                  onChange={(e) => setCabinClass(e.target.value)}
                  className="bg-transparent text-xs font-bold text-navy-900 focus:outline-none cursor-pointer capitalize"
                >
                  <option value="economy">Economy</option>
                  <option value="premium_economy">Premium Economy</option>
                  <option value="business">Business</option>
                  <option value="first">First Class</option>
                </select>
              </div>

              {/* Currency */}
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                <span className="text-xs font-semibold text-slate-700">Currency:</span>
                <select
                  value={searchCurrency}
                  onChange={(e) => {
                    const nextCur = e.target.value;
                    setSearchCurrency(nextCur);
                    if (['INR', 'USD', 'EUR', 'GBP'].includes(nextCur)) {
                      setCurrency(nextCur);
                    }
                  }}
                  aria-label="Currency"
                  className="bg-transparent text-xs font-bold text-navy-900 focus:outline-none cursor-pointer"
                >
                  <option value="INR">INR (₹)</option>
                  <option value="USD">USD ($)</option>
                  <option value="EUR">EUR (€)</option>
                  <option value="GBP">GBP (£)</option>
                </select>
              </div>

              {/* API Provider */}
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5">
                <Layers className="w-4 h-4 text-skybrand-600" />
                <span className="text-xs font-semibold text-slate-700">Provider:</span>
                <select
                  value={selectedProvider}
                  onChange={(e) => setSelectedProvider(e.target.value)}
                  aria-label="Flight API Provider"
                  className="bg-transparent text-xs font-bold text-navy-900 focus:outline-none cursor-pointer"
                >
                  <option value="both">Both (SerpApi + Amadeus)</option>
                  <option value="serpapi">SerpApi Only (Google Flights)</option>
                  <option value="amadeus">Amadeus Only</option>
                </select>
              </div>
            </div>
          </div>

          {/* Form Error Banner */}
          {formError && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 text-red-700 text-xs font-semibold rounded-xl">
              {formError}
            </div>
          )}

          {/* Search Inputs Grid */}
          <form onSubmit={handleSearch} className="mt-6 space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
              {/* Origin */}
              <div className="md:col-span-5">
                <AirportInput
                  label="Flying From"
                  value={origin}
                  onChange={setOrigin}
                  placeholder="Departure airport or city"
                  required
                />
              </div>

              {/* Swap Button */}
              <div className="md:col-span-1 flex items-center justify-center pb-1">
                <button
                  type="button"
                  onClick={handleSwap}
                  className="p-3 rounded-xl border border-slate-200 hover:border-skybrand-400 hover:bg-skybrand-50 text-slate-500 hover:text-skybrand-600 transition-colors shadow-xs"
                  title="Swap Origin and Destination"
                >
                  <ArrowLeftRight className="w-4 h-4" />
                </button>
              </div>

              {/* Destination */}
              <div className="md:col-span-6">
                <AirportInput
                  label="Flying To"
                  value={destination}
                  onChange={setDestination}
                  placeholder="Arrival airport or city"
                  required
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-12 gap-4 items-end">
              {/* Departure Date */}
              <div className={tripType === 'return' ? 'md:col-span-4' : 'md:col-span-8'}>
                <DatePicker
                  label="Departure Date"
                  value={departureDate}
                  onChange={setDepartureDate}
                  minDate={toDateString(new Date())}
                  placeholder="Select departure date"
                  required
                />
              </div>

              {/* Return Date (if return trip) */}
              {tripType === 'return' && (
                <div className="md:col-span-4">
                  <DatePicker
                    label="Return Date"
                    value={returnDate}
                    onChange={setReturnDate}
                    minDate={departureDate || toDateString(new Date())}
                    placeholder="Select return date"
                  />
                </div>
              )}

              {/* Submit Search Button */}
              <div className="md:col-span-4">
                <button
                  type="submit"
                  className="w-full py-3.5 bg-gradient-to-r from-navy-900 to-navy-800 hover:from-navy-800 hover:to-navy-700 active:scale-98 text-white font-extrabold text-base rounded-xl shadow-lg shadow-navy-900/20 transition-all flex items-center justify-center gap-2"
                >
                  <Search className="w-5 h-5" />
                  <span>Search Flights</span>
                </button>
              </div>
            </div>
          </form>
        </div>
      </section>

      {/* Popular Global Destinations */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-black text-navy-900 tracking-tight">
              Popular Global Hubs
            </h2>
            <p className="text-sm text-slate-500">
              Select any global destination to instantly pre-fill your flight search.
            </p>
          </div>
          <span className="text-xs font-bold text-skybrand-600 bg-skybrand-50 px-3 py-1.5 rounded-full">
            Commercial Airports Worldwide
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
          {Array.isArray(popularAirports) && popularAirports.map((airport) => (
            <button
              key={airport.id}
              type="button"
              onClick={() => handleSelectPopular(airport)}
              className="bg-white border border-slate-200 hover:border-skybrand-400 p-4 rounded-2xl text-left shadow-xs hover:shadow-md transition-all group flex flex-col justify-between"
            >
              <div className="flex items-start justify-between">
                <span className="w-10 h-10 rounded-xl bg-slate-100 group-hover:bg-skybrand-500 group-hover:text-white text-navy-900 flex items-center justify-center font-mono font-black text-sm transition-colors shadow-xs">
                  {airport.iata_code}
                </span>
                <span className="text-[11px] font-semibold text-slate-400 group-hover:text-skybrand-600">
                  {airport.country_code || 'INTL'}
                </span>
              </div>
              <div className="mt-4">
                <h4 className="font-bold text-slate-900 group-hover:text-skybrand-600 transition-colors text-sm truncate">
                  {airport.city}
                </h4>
                <p className="text-xs text-slate-500 truncate mt-0.5">
                  {airport.name}
                </p>
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* Feature Highlights Section */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6">
        <div className="bg-gradient-to-br from-slate-100 to-white rounded-3xl border border-slate-200 p-8 sm:p-12">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <h3 className="text-2xl sm:text-3xl font-black text-navy-900">
              Why Compare With Smart Flight Finder?
            </h3>
            <p className="text-sm text-slate-600 mt-2">
              Engineered with transparent algorithms, verified OpenFlights data, and intelligent price ranking.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs">
              <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-4">
                <TrendingDown className="w-6 h-6" />
              </div>
              <h4 className="font-bold text-slate-900 text-lg">Smart Lowest Price Guarantee</h4>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                We compare matching routes across supported carriers and identify exact price differences so you never overpay for airfare.
              </p>
            </div>

            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs">
              <div className="w-12 h-12 rounded-xl bg-skybrand-50 text-skybrand-600 flex items-center justify-center mb-4">
                <Globe2 className="w-6 h-6" />
              </div>
              <h4 className="font-bold text-slate-900 text-lg">6,000+ Verified Airports</h4>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                Imported from official global aviation datasets with 3-letter IATA codes, geographic coordinates, and time zones worldwide.
              </p>
            </div>

            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs">
              <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center mb-4">
                <Award className="w-6 h-6" />
              </div>
              <h4 className="font-bold text-slate-900 text-lg">4-Way Smart Recommendations</h4>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                Highlights Cheapest, Fastest, Best Overall Value, and Best Direct flights based on real provider results.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
