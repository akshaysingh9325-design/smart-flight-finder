import React, { useState, useEffect } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import {
  Plane, ArrowLeft, Loader2, AlertCircle, BarChart3, Filter,
  CheckCircle2, ExternalLink, KeyRound, ShieldAlert, AlertTriangle, Globe, Copy
} from 'lucide-react';
import { flightService } from '../services/flightService';
import { useAuth } from '../context/AuthContext';
import { useCurrency } from '../context/CurrencyContext';
import FlightCard from '../components/FlightCard';
import FlightFilters from '../components/FlightFilters';
import RecommendationCards from '../components/RecommendationCards';
import PriceComparisonChart from '../components/PriceComparisonChart';
import LiveStatusBar from '../components/LiveStatusBar';
import { formatDisplayDate } from '../components/DatePicker';

export default function SearchResultsPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const { formatOfferPrice } = useCurrency();

  const originParam = searchParams.get('origin');
  const destinationParam = searchParams.get('destination');
  const departureDateParam = searchParams.get('departureDate');
  const returnDateParam = searchParams.get('returnDate');
  const adultsParam = Math.max(1, Number(searchParams.get('adults') || searchParams.get('passengers') || 1));
  const childrenParam = Math.max(0, Number(searchParams.get('children') || 0));
  const infantsParam = Math.max(0, Number(searchParams.get('infants') || 0));
  const passengersParam = Math.max(1, Number(searchParams.get('passengers') || (adultsParam + childrenParam + infantsParam)));
  const cabinClassParam = searchParams.get('cabinClass') || 'economy';
  const currencyParam = (searchParams.get('currency') || 'INR').toUpperCase();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchData, setSearchData] = useState(null);
  const [useDemoMode, setUseDemoMode] = useState(false);

  // Filter & Sort State
  const [sortBy, setSortBy] = useState('cheapest');
  const [showChart, setShowChart] = useState(false);
  const [savedFlightIds, setSavedFlightIds] = useState(new Set());
  const [actionNotice, setActionNotice] = useState(null);

  // Fare Revalidation State
  const [revalidatingId, setRevalidatingId] = useState(null);
  const [verificationResults, setVerificationResults] = useState({});

  // Read-only Backend API Status (never submits secrets from browser)
  const [apiStatus, setApiStatus] = useState(null);
  const [checkingApi, setCheckingApi] = useState(false);

  const [filters, setFilters] = useState({
    maxPrice: 150000,
    stops: 'all',
    airlines: [],
    departureTime: 'all'
  });

  const [priceBounds, setPriceBounds] = useState({ min: 0, max: 150000 });

  const runSearch = async (demoFlag = useDemoMode, retryCount = 0) => {
    setLoading(true);
    setError(null);
    let retrying = false;
    try {
      const data = await flightService.searchFlights({
        origin: originParam,
        destination: destinationParam,
        departure_date: departureDateParam,
        return_date: returnDateParam || null,
        passengers: passengersParam,
        adults: adultsParam,
        children: childrenParam,
        infants: infantsParam,
        cabin_class: cabinClassParam,
        currency: currencyParam,
        provider: 'both',
        use_demo: demoFlag
      });

      if (!data || typeof data !== 'object' || !Array.isArray(data.flights)) {
        setSearchData(null);
        setError(
          'Live flight backend is not connected to this hosted site yet. Deploy your FastAPI backend, set VITE_API_URL in frontend/.env, and redeploy.'
        );
        return;
      }

      setSearchData(data);

      if (data.flights && data.flights.length > 0) {
        const prices = data.flights.map((f) => f.price);
        const minP = Math.floor(Math.min(...prices));
        const maxP = Math.ceil(Math.max(...prices));
        setPriceBounds({ min: minP, max: maxP });
        setFilters((prev) => ({ ...prev, maxPrice: maxP }));
      }

      if (isAuthenticated) {
        try {
          const saved = await flightService.getSavedFlights();
          setSavedFlightIds(new Set(saved.map((s) => s.flight_id)));
        } catch (e) {
          console.error('Failed to load saved flights:', e);
        }
      }
    } catch (err) {
      const isTransient = !err.response || err.response.status >= 502;
      if (isTransient && retryCount < 1) {
        retrying = true;
        setTimeout(() => runSearch(demoFlag, retryCount + 1), 1200);
        return;
      }
      console.error(err);
      const msg =
        err.response?.data?.detail ||
        (isTransient
          ? 'Backend server on port 8000 is temporarily unavailable or restarting. Click Retry Search.'
          : 'Failed to search flights. Please try again.');
      setError(msg);
    } finally {
      if (!retrying) {
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    if (!originParam || !destinationParam || !departureDateParam) {
      navigate('/');
      return;
    }
    runSearch(useDemoMode);
    flightService.getApiStatus().then(setApiStatus).catch(() => { });
  }, [originParam, destinationParam, departureDateParam, returnDateParam, passengersParam, adultsParam, childrenParam, infantsParam, cabinClassParam, currencyParam, isAuthenticated, useDemoMode]);

  const handleCheckBackendApi = async () => {
    setCheckingApi(true);
    try {
      const statusRes = await flightService.getApiStatus();
      setApiStatus(statusRes);
      if (statusRes.is_live_ready) {
        setUseDemoMode(false);
        await runSearch(false);
      } else {
        setActionNotice(statusRes.message);
        setTimeout(() => setActionNotice(null), 4000);
      }
    } catch (err) {
      setActionNotice('Could not reach backend API status endpoint.');
      setTimeout(() => setActionNotice(null), 3000);
    } finally {
      setCheckingApi(false);
    }
  };

  const handleResetFilters = () => {
    setFilters({
      maxPrice: priceBounds.max,
      stops: 'all',
      airlines: [],
      departureTime: 'all'
    });
    setSortBy('cheapest');
  };

  const handleToggleSave = async (flight) => {
    if (!isAuthenticated) {
      setActionNotice('Please sign in to save flights to your personal wishlist.');
      setTimeout(() => setActionNotice(null), 4000);
      return;
    }

    try {
      if (savedFlightIds.has(flight.id)) {
        const savedList = await flightService.getSavedFlights();
        const match = savedList.find((s) => s.flight_id === flight.id);
        if (match) {
          await flightService.deleteSavedFlight(match.id);
          const nextSet = new Set(savedFlightIds);
          nextSet.delete(flight.id);
          setSavedFlightIds(nextSet);
          setActionNotice(`Removed ${flight.airline_name} from saved flights.`);
        }
      } else {
        await flightService.saveFlight({
          flight_id: flight.id,
          airline: flight.airline_name,
          flight_number: flight.flight_number,
          origin_iata: flight.origin_iata,
          destination_iata: flight.destination_iata,
          departure_time: flight.departure_time,
          arrival_time: flight.arrival_time,
          duration: flight.duration_formatted,
          stops: flight.stops,
          price: flight.price,
          currency: flight.currency,
          booking_provider: flight.provider,
          booking_url: flight.booking_url
        });
        setSavedFlightIds(new Set([...savedFlightIds, flight.id]));
        setActionNotice(`Saved ${flight.airline_name} flight to wishlist!`);
      }
      setTimeout(() => setActionNotice(null), 3000);
    } catch (e) {
      console.error(e);
      setActionNotice('Could not update saved flights.');
      setTimeout(() => setActionNotice(null), 3000);
    }
  };

  const handleVerifyPrice = async (flight) => {
    setRevalidatingId(flight.id);
    try {
      const res = await flightService.revalidateFlight({
        flight_id: flight.id,
        expected_price: flight.price
      });
      setVerificationResults((prev) => ({ ...prev, [flight.id]: res }));
      setActionNotice(res.message);
      setTimeout(() => setActionNotice(null), 4000);
    } catch (err) {
      console.error(err);
      setActionNotice('Could not revalidate fare.');
      setTimeout(() => setActionNotice(null), 4000);
    } finally {
      setRevalidatingId(null);
    }
  };

  const handleRefresh = async () => {
    await runSearch(useDemoMode);
    setActionNotice('Search results refreshed.');
    setTimeout(() => setActionNotice(null), 3000);
  };

  const renderApiComparisonSummary = () => {
    const summary = searchData?.comparison_summary;
    if (!summary || !summary.by_airline || summary.by_airline.length === 0) {
      return null;
    }

    return (
      <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
          <div>
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-skybrand-700">
              <Globe className="w-4 h-4" />
              <span>Airline Fare Summary</span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Non-stop flights: <strong>{summary.non_stop_count}</strong> • Connecting flights: <strong>{summary.connecting_count}</strong>
            </p>
          </div>
          <span className="text-[11px] text-slate-500 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
            {summary.disclaimer}
          </span>
        </div>

        <div className="divide-y divide-slate-100 border border-slate-200 rounded-2xl overflow-hidden max-h-64 overflow-y-auto">
          {summary.by_airline.map((al) => (
            <div key={al.airline_code} className="flex items-center justify-between px-4 py-2.5 bg-white text-xs">
              <div>
                <div className="font-bold text-navy-900">
                  {al.airline_name} <span className="tabular-nums text-slate-500">({al.airline_code})</span>
                </div>
                <div className="text-slate-500">
                  {al.offers_count} {al.offers_count === 1 ? 'flight' : 'flights'} • {al.non_stop_available ? 'Non-stop available' : 'Connecting'}
                </div>
              </div>
              <div className="text-right tabular-nums">
                <div className="text-sm font-extrabold text-navy-900">
                  {formatOfferPrice(al.lowest_price, al.currency)}
                </div>
                <div className="text-[10px] text-slate-400">from</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  // Filter & Sort Logic
  const allFlights = searchData?.flights || [];
  const availableAirlines = Array.from(new Set(allFlights.map((f) => f.airline_name)));

  const filteredFlights = allFlights.filter((flight) => {
    if (flight.price > filters.maxPrice) return false;
    if (filters.stops === 'nonstop' && flight.stops > 0) return false;
    if (filters.stops === '1stop' && flight.stops > 1) return false;
    if (filters.airlines.length > 0 && !filters.airlines.includes(flight.airline_name)) {
      return false;
    }
    if (filters.departureTime !== 'all') {
      const depHour = new Date(flight.departure_time).getHours();
      if (filters.departureTime === 'morning' && (depHour < 6 || depHour >= 12)) return false;
      if (filters.departureTime === 'afternoon' && (depHour < 12 || depHour >= 18)) return false;
      if (filters.departureTime === 'evening' && depHour < 18) return false;
    }
    return true;
  });

  const sortedFlights = [...filteredFlights].sort((a, b) => {
    if (sortBy === 'cheapest') return a.price - b.price;
    if (sortBy === 'highest') return b.price - a.price;
    if (sortBy === 'fastest') return a.duration_minutes - b.duration_minutes;
    if (sortBy === 'earliest') return new Date(a.departure_time) - new Date(b.departure_time);
    if (sortBy === 'latest') return new Date(b.departure_time) - new Date(a.departure_time);
    return 0;
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Route & Search Summary Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/')}
            className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600 transition-colors"
            title="Edit Search"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <div className="flex items-center gap-2 text-lg sm:text-xl font-extrabold text-navy-900">
              <span>{searchData?.origin?.city || originParam} ({originParam})</span>
              <span className="text-skybrand-500">→</span>
              <span>{searchData?.destination?.city || destinationParam} ({destinationParam})</span>
            </div>
            <div className="text-xs text-slate-500 font-medium flex flex-wrap items-center gap-2 mt-0.5">
              <span>{formatDisplayDate(departureDateParam)}</span>
              {returnDateParam && <span>• Return {formatDisplayDate(returnDateParam)}</span>}
              <span>•</span>
              <span>{passengersParam} {passengersParam === 1 ? 'traveler' : 'travelers'} ({adultsParam}A{childrenParam > 0 ? `/${childrenParam}C` : ''}{infantsParam > 0 ? `/${infantsParam}I` : ''})</span>
              <span>•</span>
              <span className="capitalize">{cabinClassParam.replace('_', ' ')}</span>
              <span>•</span>
              <span className="font-bold text-navy-900">{currencyParam}</span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {allFlights.length > 0 && (
            <button
              type="button"
              onClick={() => setShowChart(!showChart)}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold border transition-colors flex items-center gap-1.5 ${showChart
                ? 'bg-skybrand-50 border-skybrand-200 text-skybrand-700'
                : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
                }`}
            >
              <BarChart3 className="w-4 h-4" />
              <span>{showChart ? 'Hide Chart' : 'Price Chart'}</span>
            </button>
          )}
        </div>
      </div>

      {/* Honest Live / Status / Error Bar */}
      <LiveStatusBar
        lastUpdated={searchData?.retrieved_at ? new Date(searchData.retrieved_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }) : 'Just now'}
        totalFlights={allFlights.length}
        isDemoData={Boolean(searchData?.is_demo_data)}
        liveApiConfigured={Boolean(searchData?.live_api_configured)}
        apiStatusCode={searchData?.api_status_code || ''}
        statusMessage={
          searchData?.api_status_code === 'NO_OFFERS_RETURNED'
            ? 'No flights found for this route and date.'
            : (searchData?.status_message || '')
        }
        onRefresh={handleRefresh}
        isRefreshing={loading}
      />

      {/* Quick Same-City Airport Switcher (e.g. DXB <-> DWC, LHR <-> LGW) */}
      {!loading && !error && searchData && allFlights.length > 0 && searchData.alternate_suggestions?.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-2xl px-4 py-2.5 flex flex-wrap items-center gap-2 text-xs shadow-xs">
          <span className="font-bold text-slate-600">Other airports in same city:</span>
          {searchData.alternate_suggestions.map((alt) => (
            <button
              key={`${alt.origin_iata}-${alt.destination_iata}`}
              type="button"
              onClick={() => {
                const next = new URLSearchParams(searchParams);
                next.set('origin', alt.origin_iata);
                next.set('destination', alt.destination_iata);
                navigate(`/search?${next.toString()}`);
              }}
              className="px-3 py-1 rounded-xl bg-skybrand-50 hover:bg-skybrand-600 hover:text-white text-skybrand-800 border border-skybrand-200 font-bold transition-colors"
              title={alt.airport_name}
            >
              Search {alt.origin_iata} → {alt.destination_iata} ({alt.airport_name})
            </button>
          ))}
        </div>
      )}

      {/* Explicit Demo Mode Warning Banner (Only when user intentionally views demo mode) */}
      {!loading && searchData?.is_demo_data && (
        <div className="bg-amber-50 border-2 border-amber-300 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3 text-xs text-amber-950">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />
            <div>
              <strong className="block text-sm">DEMO MODE ACTIVE — Simulated Sample Prices</strong>
              <span>These fares are local estimates for UI preview only, NOT real airline website prices.</span>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setUseDemoMode(false)}
            className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white font-bold rounded-xl transition-colors"
          >
            Exit Demo Mode (Show Real Setup)
          </button>
        </div>
      )}

      {/* Floating Action Notice Toast */}
      {actionNotice && (
        <div className="fixed bottom-6 right-6 z-50 bg-navy-900 text-white px-5 py-3 rounded-2xl shadow-xl flex items-center gap-2 text-sm font-medium animate-in slide-in-from-bottom-3 duration-200">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{actionNotice}</span>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div className="bg-white rounded-3xl border border-slate-200 p-16 text-center shadow-xs space-y-4">
          <Loader2 className="w-10 h-10 text-skybrand-500 animate-spin mx-auto" />
          <h3 className="text-lg font-bold text-navy-900">
            Checking live flight providers...
          </h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Querying real-time offers between {originParam} and {destinationParam}.
          </p>
        </div>
      )}

      {/* Error State */}
      {error && !loading && (
        <div className="bg-red-50 border border-red-200 rounded-3xl p-8 text-center text-red-800 space-y-3">
          <AlertCircle className="w-8 h-8 text-red-500 mx-auto" />
          <h3 className="font-bold text-lg">Unable to find flights</h3>
          <p className="text-sm text-red-600 max-w-md mx-auto">{error}</p>
          <div className="flex items-center justify-center gap-3 mt-2">
            <button
              type="button"
              onClick={() => runSearch(useDemoMode)}
              className="px-5 py-2.5 bg-skybrand-600 hover:bg-skybrand-700 text-white font-bold text-xs rounded-xl shadow-xs"
            >
              Retry Search
            </button>
            <button
              type="button"
              onClick={() => navigate('/')}
              className="px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white font-bold text-xs rounded-xl shadow-xs"
            >
              Back to Search
            </button>
          </div>
        </div>
      )}

      {/* NO LIVE RESULTS / MISSING API KEYS PANEL */}
      {!loading && !error && searchData && allFlights.length === 0 && (
        <div className="space-y-6">
          {/* Same-city alternate hub airport suggestions (e.g. DWC -> DXB for Dubai) */}
          {searchData.alternate_suggestions?.length > 0 && (
            <div className="bg-skybrand-50/70 border border-skybrand-200 rounded-3xl p-5 shadow-xs space-y-3">
              <div className="text-xs font-extrabold uppercase tracking-wider text-skybrand-800">
                Alternate Major Airports Available in Same City
              </div>
              <p className="text-xs text-slate-600">
                Direct scheduled service may operate primarily through another airport in this city. Switch with one click:
              </p>
              <div className="flex flex-wrap gap-2.5">
                {searchData.alternate_suggestions.map((alt) => (
                  <button
                    key={`${alt.origin_iata}-${alt.destination_iata}`}
                    type="button"
                    onClick={() => {
                      const next = new URLSearchParams(searchParams);
                      next.set('origin', alt.origin_iata);
                      next.set('destination', alt.destination_iata);
                      navigate(`/search?${next.toString()}`);
                    }}
                    className="px-4 py-2.5 bg-white hover:bg-skybrand-600 hover:text-white text-navy-900 border border-skybrand-300 rounded-xl text-xs font-bold shadow-xs transition-colors flex flex-col items-start text-left"
                  >
                    <span>Search {alt.label}</span>
                    <span className="text-[10px] opacity-75 font-medium">{alt.airport_name}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="bg-white border border-slate-200 rounded-3xl p-6 sm:p-8 shadow-sm flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="p-2.5 rounded-xl bg-rose-100 text-rose-700 shrink-0">
                <ShieldAlert className="w-5 h-5" />
              </div>
              <div className="space-y-1">
                <h3 className="text-base font-extrabold text-navy-900">
                  {searchData.api_status_code === 'API_QUOTA_EXCEEDED'
                    ? 'Search Limit Reached'
                    : searchData.api_status_code === 'API_TEMPORARILY_UNAVAILABLE'
                      ? 'Flight Search Temporarily Unavailable'
                      : searchData.api_status_code === 'INVALID_CONFIGURATION'
                        ? 'Flight Service Configuration Error'
                        : searchData.live_api_configured
                          ? 'No Flights Found for This Route & Date'
                          : 'Flight Data Service Not Configured'}
                </h3>
                <p className="text-xs text-slate-600 leading-relaxed max-w-2xl">
                  {searchData.api_status_code === 'NO_OFFERS_RETURNED'
                    ? `No scheduled flights were returned between ${originParam} and ${destinationParam} on ${formatDisplayDate(departureDateParam)}. Try selecting another date or alternate airport.`
                    : searchData.api_status_code === 'API_KEY_MISSING'
                      ? 'Live flight service credentials are not configured on the backend server.'
                      : 'Unable to retrieve live flight results right now. Please try again in a moment.'}
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={handleCheckBackendApi}
              disabled={checkingApi}
              className="px-4 py-2.5 bg-skybrand-600 hover:bg-skybrand-700 text-white font-bold text-xs rounded-xl shadow-xs transition-colors disabled:opacity-60"
            >
              {checkingApi ? 'Checking...' : 'Retry Connection'}
            </button>
          </div>
        </div>
      )}

      {/* Main Results Layout (Only shown when real API returned offers or user explicitly enabled Demo Mode) */}
      {!loading && !error && searchData && allFlights.length > 0 && (
        <>
          {searchData.cheapest_flight && (
            <div className="bg-gradient-to-r from-emerald-50 via-white to-emerald-50 border-2 border-emerald-400 rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
              <div>
                <span className="inline-block px-2.5 py-0.5 rounded-full text-[11px] font-extrabold bg-emerald-600 text-white uppercase tracking-wider">
                  Best Price Found
                </span>
                <div className="text-lg sm:text-xl font-black text-navy-900 mt-1">
                  {searchData.cheapest_flight.airline_name} ({searchData.cheapest_flight.flight_number}) —{' '}
                  <span className="tabular-nums text-emerald-700">
                    {formatOfferPrice(searchData.cheapest_flight.price, searchData.cheapest_flight.currency)}
                  </span>
                </div>
                <div className="text-xs text-slate-600 mt-0.5">
                  {searchData.cheapest_flight.duration_formatted} • {searchData.cheapest_flight.stops === 0 ? 'Non-stop' : `${searchData.cheapest_flight.stops} stop`} • Verified live fare
                </div>
              </div>
              {searchData.cheapest_flight.booking_url && (
                <a
                  href={searchData.cheapest_flight.booking_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  title="Book lowest fare flight"
                  className="px-5 py-3 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-sm rounded-xl shadow-md shadow-emerald-600/20 flex items-center justify-center gap-2 shrink-0 transition-all"
                >
                  <span>Book Now</span>
                  <ExternalLink className="w-4 h-4" />
                </a>
              )}
            </div>
          )}

          <RecommendationCards
            cheapest={searchData.cheapest_flight}
            fastest={searchData.fastest_flight}
            bestValue={searchData.best_value_flight}
            bestDirect={searchData.best_direct_flight}
          />

          {showChart && <PriceComparisonChart flights={searchData.flights} />}

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
            <div className="lg:col-span-1">
              <FlightFilters
                sortBy={sortBy}
                setSortBy={setSortBy}
                filters={filters}
                setFilters={setFilters}
                availableAirlines={availableAirlines}
                minPrice={priceBounds.min}
                maxPrice={priceBounds.max}
                currency={searchData?.currency || currencyParam}
                onReset={handleResetFilters}
              />
            </div>

            <div className="lg:col-span-3 space-y-4">
              <div className="bg-white rounded-2xl border border-slate-200 p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="text-slate-600 font-semibold">
                  Showing <strong className="text-navy-900">{sortedFlights.length}</strong> of{' '}
                  <strong className="text-navy-900">{allFlights.length}</strong> flights
                  {sortedFlights.length > 0 && (
                    <span className="ml-2 text-[11px] text-slate-500">
                      (Range: <strong className="tabular-nums text-emerald-700">{formatOfferPrice(Math.min(...sortedFlights.map((f) => f.price)), sortedFlights[0]?.currency)}</strong> – <strong className="tabular-nums text-navy-900">{formatOfferPrice(Math.max(...sortedFlights.map((f) => f.price)), sortedFlights[0]?.currency)}</strong>)
                    </span>
                  )}
                </div>

                {/* Quick Serial Price Sort Pills */}
                <div className="flex flex-wrap items-center gap-1.5">
                  {[
                    { id: 'cheapest', label: 'Min → Max Price' },
                    { id: 'highest', label: 'Max → Min Price' },
                    { id: 'fastest', label: 'Fastest' },
                    { id: 'earliest', label: 'Earliest' }
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setSortBy(opt.id)}
                      className={`px-3 py-1.5 rounded-xl font-bold text-[11px] border transition-colors ${sortBy === opt.id
                        ? 'bg-navy-900 text-white border-navy-900'
                        : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                        }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {sortedFlights.length > 0 ? (
                sortedFlights.map((flight, index) => (
                  <FlightCard
                    key={flight.id}
                    flight={flight}
                    serialNumber={index + 1}
                    passengers={passengersParam}
                    onSelectBooking={(f) => {
                      if (f?.booking_url) {
                        window.open(f.booking_url, '_blank', 'noopener,noreferrer');
                      }
                    }}
                    onToggleSave={(f) => handleToggleSave(f)}
                    isSaved={savedFlightIds.has(flight.id)}
                    onVerifyPrice={handleVerifyPrice}
                    isVerifying={revalidatingId === flight.id}
                    verificationResult={verificationResults[flight.id]}
                  />
                ))
              ) : (
                <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500 space-y-3">
                  <Filter className="w-8 h-8 text-slate-400 mx-auto" />
                  <h4 className="font-bold text-slate-800 text-base">No flights match your filters</h4>
                  <p className="text-xs text-slate-500 max-w-xs mx-auto">
                    Try broadening your price slider or enabling multiple airlines.
                  </p>
                  <button
                    onClick={handleResetFilters}
                    className="px-4 py-2 bg-skybrand-500 text-white rounded-xl text-xs font-bold"
                  >
                    Reset Filters
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Airline & Provider Comparison Summary below main flight list */}
          {renderApiComparisonSummary()}
        </>
      )}

    </div>
  );
}
