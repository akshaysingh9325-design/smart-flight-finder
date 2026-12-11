import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Heart, Trash2, ExternalLink, Plane, ArrowRight, ShieldAlert, Clock } from 'lucide-react';
import { flightService } from '../services/flightService';
import { useAuth } from '../context/AuthContext';
import { useCurrency } from '../context/CurrencyContext';

export default function SavedFlightsPage() {
  const { isAuthenticated } = useAuth();
  const { formatPrice } = useCurrency();
  const [savedFlights, setSavedFlights] = useState([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    if (!isAuthenticated) {
      setLoading(false);
      return;
    }

    const loadSaved = async () => {
      setLoading(true);
      try {
        const data = await flightService.getSavedFlights();
        setSavedFlights(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    loadSaved();
  }, [isAuthenticated]);

  const handleDelete = async (id) => {
    try {
      await flightService.deleteSavedFlight(id);
      setSavedFlights(savedFlights.filter((f) => f.id !== id));
      setNotice('Flight removed from your saved list.');
      setTimeout(() => setNotice(null), 3000);
    } catch (err) {
      console.error(err);
      setNotice('Failed to remove flight.');
      setTimeout(() => setNotice(null), 3000);
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-20 text-center space-y-5">
        <div className="w-16 h-16 rounded-3xl bg-rose-50 text-rose-500 flex items-center justify-center mx-auto shadow-inner">
          <Heart className="w-8 h-8" />
        </div>
        <h2 className="text-2xl font-black text-navy-900">
          Save Your Favorite Flights & Price Alerts
        </h2>
        <p className="text-sm text-slate-500 max-w-md mx-auto">
          Sign in or create an account to save flight itineraries, track fare drops, and book when the price is lowest.
        </p>
        <div className="flex items-center justify-center gap-3 pt-2">
          <Link
            to="/login"
            className="px-6 py-2.5 bg-navy-800 hover:bg-navy-900 text-white font-bold rounded-xl text-sm transition-colors shadow-xs"
          >
            Sign In
          </Link>
          <Link
            to="/register"
            className="px-6 py-2.5 border border-slate-300 hover:bg-slate-100 text-slate-700 font-bold rounded-xl text-sm transition-colors"
          >
            Create Account
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold text-navy-900 tracking-tight">
            Saved Flights Wishlist
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Review and book flights you have shortlisted for your upcoming travel.
          </p>
        </div>
        <span className="text-xs font-bold text-rose-600 bg-rose-50 px-3 py-1.5 rounded-full flex items-center gap-1.5">
          <Heart className="w-3.5 h-3.5 fill-rose-600" />
          {savedFlights.length} {savedFlights.length === 1 ? 'Flight' : 'Flights'} Saved
        </span>
      </div>

      {notice && (
        <div className="p-3 bg-slate-900 text-white text-xs font-medium rounded-xl text-center">
          {notice}
        </div>
      )}

      {loading ? (
        <div className="p-16 text-center text-slate-400 text-sm">
          Loading your saved flights...
        </div>
      ) : savedFlights.length > 0 ? (
        <div className="space-y-4">
          {savedFlights.map((item) => (
            <div
              key={item.id}
              className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-xs hover:shadow-md transition-shadow flex flex-col md:flex-row md:items-center justify-between gap-6"
            >
              {/* Airline & Route */}
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-extrabold text-base text-slate-900">
                    {item.airline}
                  </span>
                  <span className="text-xs font-mono text-slate-400">
                    {item.flight_number || 'Scheduled'}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-xl font-black text-navy-900">
                  <span>{item.origin_iata}</span>
                  <span className="text-skybrand-500">→</span>
                  <span>{item.destination_iata}</span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span className="flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" />
                    {item.duration}
                  </span>
                  <span>•</span>
                  <span>{item.stops === 0 ? 'Non-stop' : `${item.stops} Stop`}</span>
                  <span>•</span>
                  <span>Saved on {new Date(item.saved_at).toLocaleDateString()}</span>
                </div>
              </div>

              {/* Price & Actions */}
              <div className="flex items-center justify-between md:justify-end gap-6 border-t md:border-t-0 pt-3 md:pt-0 border-slate-100">
                <div className="text-left md:text-right">
                  <div className="text-2xl font-black text-navy-900 font-mono">
                    {formatPrice(item.price)}
                  </div>
                  <div className="text-[11px] text-slate-400">Total Price</div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    className="p-2.5 rounded-xl border border-slate-200 text-slate-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                    title="Remove from saved"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>

                  <a
                    href={
                      item.booking_url ||
                      `https://www.google.com/travel/flights?q=flights+from+${item.origin_iata}+to+${item.destination_iata}`
                    }
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-5 py-2.5 bg-skybrand-500 hover:bg-skybrand-600 text-white text-xs font-bold rounded-xl shadow-xs transition-colors flex items-center gap-1.5"
                  >
                    <span>Book Now</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-3xl border border-slate-200 p-16 text-center text-slate-500 space-y-4 shadow-xs">
          <Heart className="w-10 h-10 text-slate-300 mx-auto" />
          <h3 className="font-bold text-navy-900 text-lg">No saved flights yet</h3>
          <p className="text-xs text-slate-500 max-w-xs mx-auto">
            Search for flights and click the heart icon on any card to save it here for quick access.
          </p>
          <Link
            to="/"
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-skybrand-500 text-white rounded-xl text-xs font-bold shadow-xs hover:bg-skybrand-600"
          >
            <span>Search Flights</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      )}
    </div>
  );
}
