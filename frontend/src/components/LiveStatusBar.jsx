import React from 'react';
import {
  ShieldCheck, AlertTriangle, RefreshCw, Clock, Layers,
  ShieldAlert, KeyRound, SearchCheck, Radio
} from 'lucide-react';

export default function LiveStatusBar({
  providerName = 'No Live Flight API Configured',
  lastUpdated = 'Just now',
  totalFlights = 0,
  isDemoData = false,
  liveApiConfigured = false,
  apiStatusCode = '',
  statusMessage = '',
  onRefresh,
  isRefreshing = false
}) {
  const effectiveStatus = apiStatusCode || (
    isDemoData
      ? 'DEMO_MODE'
      : liveApiConfigured
        ? (totalFlights > 0 ? 'SEARCH_SUCCESSFUL' : 'CONNECTION_VERIFIED')
        : 'API_KEY_MISSING'
  );

  const badgeMap = {
    SEARCH_SUCCESSFUL: {
      wrapper: 'bg-white border-emerald-200',
      pill: 'text-emerald-700 bg-emerald-50 border-emerald-200',
      icon: <SearchCheck className="w-3.5 h-3.5 text-emerald-700" />,
      label: 'Search Successful (Live Data)',
      textClass: 'text-emerald-800',
      fallbackHint: `Real-time provider offers (${totalFlights} shown)`
    },
    CONNECTION_VERIFIED: {
      wrapper: 'bg-white border-emerald-200',
      pill: 'text-emerald-700 bg-emerald-50 border-emerald-200',
      icon: <Radio className="w-3.5 h-3.5 text-emerald-600" />,
      label: 'Auth Verified (Search Pending)',
      textClass: 'text-emerald-800',
      fallbackHint: 'Credentials authenticated; run a search to verify live flight offers'
    },
    AUTH_VERIFIED_SEARCH_PENDING: {
      wrapper: 'bg-white border-emerald-200',
      pill: 'text-emerald-700 bg-emerald-50 border-emerald-200',
      icon: <Radio className="w-3.5 h-3.5 text-emerald-600" />,
      label: 'Auth Verified (Search Pending)',
      textClass: 'text-emerald-800',
      fallbackHint: 'Credentials authenticated; run a search to verify live flight offers'
    },
    NO_OFFERS_RETURNED: {
      wrapper: 'bg-amber-50/70 border-amber-300',
      pill: 'text-amber-800 bg-amber-100 border-amber-300',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-700" />,
      label: 'Connected — No Offers Returned',
      textClass: 'text-amber-900',
      fallbackHint: 'Provider returned 0 offers for this route/date'
    },
    API_TEMPORARILY_UNAVAILABLE: {
      wrapper: 'bg-amber-50/70 border-amber-300',
      pill: 'text-amber-800 bg-amber-100 border-amber-300',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-700" />,
      label: 'API Temporarily Unavailable',
      textClass: 'text-amber-900',
      fallbackHint: 'Provider API is temporarily unavailable or rate-limited'
    },
    INVALID_CONFIGURATION: {
      wrapper: 'bg-rose-50/60 border-rose-200',
      pill: 'text-rose-800 bg-rose-100 border-rose-300',
      icon: <ShieldAlert className="w-3.5 h-3.5 text-rose-700" />,
      label: 'API Configuration Invalid',
      textClass: 'text-rose-800',
      fallbackHint: 'Verify SERPAPI_API_KEY in backend/.env'
    },
    API_KEY_MISSING: {
      wrapper: 'bg-rose-50/60 border-rose-200',
      pill: 'text-rose-800 bg-rose-100 border-rose-300',
      icon: <KeyRound className="w-3.5 h-3.5 text-rose-700" />,
      label: 'API Key Missing',
      textClass: 'text-rose-800',
      fallbackHint: 'Add SERPAPI_API_KEY in backend/.env for real-time Google Flights'
    },
    DEMO_MODE: {
      wrapper: 'bg-amber-50/70 border-amber-300',
      pill: 'text-amber-800 bg-amber-100 border-amber-300',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-700" />,
      label: 'Demo Mode — Sample Data Only (Not Live)',
      textClass: 'text-amber-800',
      fallbackHint: 'Simulated sample estimates only — not live airline prices'
    }
  };

  const badge = badgeMap[effectiveStatus] || badgeMap.API_KEY_MISSING;
  const isLiveOk = effectiveStatus === 'SEARCH_SUCCESSFUL' || effectiveStatus === 'CONNECTION_VERIFIED';

  return (
    <div className={`border rounded-2xl px-4 py-3 shadow-xs ${badge.wrapper}`}>
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3 flex-wrap">
          <div className={`flex items-center gap-1.5 font-bold px-2.5 py-1 rounded-full border ${badge.pill}`}>
            {badge.icon}
            <span className="uppercase tracking-wider text-[10px]">{badge.label}</span>
          </div>

          <div className="flex items-center gap-1.5 text-slate-700">
            <Layers className="w-3.5 h-3.5 text-skybrand-600" />
            <span>Source: <strong>{providerName}</strong></span>
          </div>
        </div>

        <div className="flex items-center gap-4 text-slate-600">
          <div className="hidden md:flex items-center gap-1.5">
            {isLiveOk && <ShieldCheck className="w-4 h-4 text-emerald-600" />}
            <span className={`text-[11px] font-medium ${badge.textClass}`}>
              {statusMessage || badge.fallbackHint}
            </span>
          </div>

          <div className="flex items-center gap-1 text-[11px]">
            <Clock className="w-3 h-3 text-slate-400" />
            <span>Retrieved: {lastUpdated}</span>
          </div>

          {onRefresh && (
            <button
              onClick={onRefresh}
              disabled={isRefreshing}
              className="flex items-center gap-1 text-skybrand-600 hover:text-skybrand-800 font-semibold cursor-pointer disabled:opacity-50"
              title="Refresh search"
            >
              <RefreshCw className={`w-3 h-3 ${isRefreshing ? 'animate-spin' : ''}`} />
              <span className="hidden sm:inline">Refresh</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
