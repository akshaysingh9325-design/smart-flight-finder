import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  BarChart3, TrendingDown, Plane, History, Search,
  ArrowRight, ShieldCheck, CheckCircle2, Globe2
} from 'lucide-react';
import { flightService } from '../services/flightService';

export default function DashboardPage() {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState([]);
  const [apiStatus, setApiStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadDashboard = async () => {
      setLoading(true);
      try {
        const [statsData, historyData, statusData] = await Promise.all([
          flightService.getDashboardStats(),
          flightService.getSearchHistory(12),
          flightService.getApiStatus().catch(() => null)
        ]);
        setStats(statsData);
        setHistory(historyData);
        setApiStatus(statusData);
      } catch (err) {
        console.error('Error loading dashboard data:', err);
      } finally {
        setLoading(false);
      }
    };
    loadDashboard();
  }, []);

  const handleRepeatSearch = (item) => {
    const params = new URLSearchParams({
      origin: item.origin_iata,
      destination: item.destination_iata,
      departureDate: item.departure_date,
      passengers: item.passengers.toString(),
      cabinClass: item.cabin_class
    });
    if (item.return_date) {
      params.append('returnDate', item.return_date);
    }
    navigate(`/search?${params.toString()}`);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold text-navy-900 tracking-tight">
          Fare Intelligence & Route Dashboard
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Historical search trends, supported airline coverage, and popular global flight corridors.
        </p>
      </div>

      {/* KPI Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Searches */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-skybrand-50 text-skybrand-600 flex items-center justify-center shrink-0">
            <Search className="w-6 h-6" />
          </div>
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Total Searches
            </div>
            <div className="text-2xl font-black text-navy-900 mt-0.5">
              {stats?.total_searches_recorded || 0}
            </div>
            <div className="text-[11px] text-slate-500 font-medium">Logged in database</div>
          </div>
        </div>

        {/* Airlines Indexed */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
            <Plane className="w-6 h-6" />
          </div>
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Major Carriers
            </div>
            <div className="text-2xl font-black text-navy-900 mt-0.5">
              {stats?.total_airlines_supported || 25}
            </div>
            <div className="text-[11px] text-slate-500 font-medium">Active airline partners</div>
          </div>
        </div>

        {/* Global Airports */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0">
            <Globe2 className="w-6 h-6" />
          </div>
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Global Airports
            </div>
            <div className="text-2xl font-black text-navy-900 mt-0.5">
              6,071
            </div>
            <div className="text-[11px] text-emerald-600 font-medium">Verified commercial hubs</div>
          </div>
        </div>

        {/* Lowest Fare Benchmark */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center shrink-0">
            <TrendingDown className="w-6 h-6" />
          </div>
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Price Engine
            </div>
            <div className="text-lg font-black text-navy-900 mt-0.5">
              {apiStatus?.is_live_ready ? 'Live API Active' : 'Awaiting API Key'}
            </div>
            <div className="text-[11px] text-slate-500 font-medium">
              Status: {apiStatus?.is_live_ready ? 'Live Fare Engine' : 'Standby'}
            </div>
          </div>
        </div>
      </div>

      {/* Popular Routes Section */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-navy-900">
              Most Searched Flight Routes
            </h3>
            <p className="text-xs text-slate-500">
              Routes frequently queried by travelers across the globe.
            </p>
          </div>
          <span className="text-xs font-bold text-skybrand-600 bg-skybrand-50 px-3 py-1 rounded-full">
            Database Statistics
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {stats?.popular_routes && stats.popular_routes.length > 0 ? (
            stats.popular_routes.map((rt, i) => (
              <div
                key={i}
                className="p-4 bg-slate-50 hover:bg-skybrand-50/50 border border-slate-200 hover:border-skybrand-300 rounded-2xl transition-all flex items-center justify-between"
              >
                <div>
                  <div className="flex items-center gap-2 font-mono font-bold text-base text-navy-900">
                    <span>{rt.origin}</span>
                    <span className="text-skybrand-500">→</span>
                    <span>{rt.destination}</span>
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {rt.origin_city} to {rt.destination_city}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    Searched {rt.searches} {rt.searches === 1 ? 'time' : 'times'}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    navigate(
                      `/search?origin=${rt.origin}&destination=${rt.destination}&departureDate=${new Date(
                        Date.now() + 7 * 86400000
                      )
                        .toISOString()
                        .split('T')[0]}`
                    )
                  }
                  className="p-2.5 bg-white border border-slate-200 hover:border-skybrand-500 hover:text-skybrand-600 rounded-xl text-slate-600 transition-colors shadow-xs"
                  title="Search this route"
                >
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            ))
          ) : (
            <div className="col-span-3 text-center py-8 text-slate-400 text-xs">
              No route search data recorded yet. Perform searches to populate statistics.
            </div>
          )}
        </div>
      </div>

      {/* Recent Searches Table */}
      <div className="bg-white rounded-3xl border border-slate-200 overflow-hidden shadow-xs">
        <div className="p-6 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <History className="w-5 h-5 text-skybrand-600" />
            <h3 className="font-bold text-navy-900 text-lg">Recent Search Activity</h3>
          </div>
          <span className="text-xs font-semibold text-slate-500">
            Latest {history.length} searches recorded
          </span>
        </div>

        {history.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50/80 text-slate-500 uppercase tracking-wider font-bold border-b border-slate-100">
                  <th className="py-3 px-5">Route</th>
                  <th className="py-3 px-5">Departure</th>
                  <th className="py-3 px-5">Return</th>
                  <th className="py-3 px-5">Travelers</th>
                  <th className="py-3 px-5">Class</th>
                  <th className="py-3 px-5">Timestamp</th>
                  <th className="py-3 px-5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
                {history.map((h) => (
                  <tr key={h.id} className="hover:bg-skybrand-50/30 transition-colors">
                    <td className="py-3 px-5 font-bold text-navy-900">
                      <span className="font-mono">{h.origin_iata}</span> →{' '}
                      <span className="font-mono">{h.destination_iata}</span>
                      <span className="block text-[10px] text-slate-400 font-normal">
                        {h.origin_city} to {h.destination_city}
                      </span>
                    </td>
                    <td className="py-3 px-5">{h.departure_date}</td>
                    <td className="py-3 px-5">{h.return_date || 'One-Way'}</td>
                    <td className="py-3 px-5">{h.passengers}</td>
                    <td className="py-3 px-5 capitalize">{h.cabin_class}</td>
                    <td className="py-3 px-5 text-slate-400">
                      {new Date(h.searched_at).toLocaleString([], {
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </td>
                    <td className="py-3 px-5 text-right">
                      <button
                        type="button"
                        onClick={() => handleRepeatSearch(h)}
                        className="px-3 py-1.5 bg-skybrand-50 hover:bg-skybrand-100 text-skybrand-700 font-bold rounded-lg transition-colors inline-flex items-center gap-1"
                      >
                        <span>Repeat</span>
                        <ArrowRight className="w-3 h-3" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-12 text-center text-slate-400 text-xs">
            No recent searches. Search a flight to see it recorded here.
          </div>
        )}
      </div>
    </div>
  );
}
