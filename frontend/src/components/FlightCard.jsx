import React, { useState } from 'react';
import {
  Clock, Luggage, ExternalLink, Heart,
  ChevronDown, ChevronUp, Info, Tag, Layers, CheckCircle2
} from 'lucide-react';
import { useCurrency } from '../context/CurrencyContext';
import AirlineLogo from './AirlineLogo';
import SameFlightComparison from './SameFlightComparison';

export default function FlightCard({
  flight,
  serialNumber = null,
  onSelectBooking,
  onToggleSave,
  isSaved = false,
  passengers = 1,
  onVerifyPrice,
  isVerifying = false,
  verificationResult = null
}) {
  const [expanded, setExpanded] = useState(false);
  const [showComparison, setShowComparison] = useState(false);
  const { formatOfferPrice } = useCurrency();
  const offerCurrency = flight.currency || 'INR';

  const providerOffers = flight.provider_offers || [];
  const maxSavings = flight.max_savings || 0;

  const formatTime = (isoString) => {
    if (!isoString) return '--:--';
    try {
      const d = new Date(isoString);
      return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true });
    } catch { return isoString; }
  };

  const formatDate = (isoString) => {
    if (!isoString) return '';
    try {
      const d = new Date(isoString);
      return d.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' });
    } catch { return ''; }
  };

  const getBadgeStyle = (badge) => {
    switch (badge) {
      case 'cheapest': return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'fastest': return 'bg-skybrand-50 text-skybrand-700 border-skybrand-200';
      case 'best_value': return 'bg-amber-50 text-amber-800 border-amber-200';
      case 'best_direct': return 'bg-purple-50 text-purple-700 border-purple-200';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  };

  const getBadgeLabel = (badge) => {
    switch (badge) {
      case 'cheapest': return '🏆 Cheapest Flight';
      case 'fastest': return '⚡ Fastest Flight';
      case 'best_value': return '⭐ Best Overall Value';
      case 'best_direct': return '🎯 Best Direct Flight';
      default: return null;
    }
  };

  return (
    <div
      className={`bg-white rounded-2xl border transition-all duration-200 shadow-sm hover:shadow-md ${flight.recommendation_badge === 'cheapest'
          ? 'border-emerald-300 ring-1 ring-emerald-300/60'
          : flight.recommendation_badge === 'best_value'
            ? 'border-amber-300 ring-1 ring-amber-300/60'
            : flight.recommendation_badge === 'best_direct'
              ? 'border-purple-300 ring-1 ring-purple-300/60'
              : 'border-slate-200 hover:border-slate-300'
        }`}
    >
      {/* Top Banner for Recommended Flights */}
      {flight.recommendation_badge && (
        <div className={`px-5 py-2 rounded-t-2xl text-xs font-semibold flex items-center justify-between border-b ${getBadgeStyle(flight.recommendation_badge)}`}>
          <div className="flex items-center gap-2">
            <span className="font-bold">{getBadgeLabel(flight.recommendation_badge)}</span>
            <span className="text-slate-600 font-normal hidden sm:inline">
              — {flight.recommendation_reason}
            </span>
          </div>
          {flight.price_difference_from_cheapest > 0 ? (
            <span className="tabular-nums text-[11px] font-bold">
              +{formatOfferPrice(flight.price_difference_from_cheapest, offerCurrency)} vs cheapest
            </span>
          ) : (
            <span className="text-[11px] font-bold uppercase tracking-wider">
              Lowest Fare
            </span>
          )}
        </div>
      )}

      <div className="p-5 sm:p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-5 lg:gap-6">
          {/* Airline Logo & Info */}
          <div className="flex items-center gap-3.5 min-w-[205px]">
            {serialNumber !== null && (
              <div
                className={`min-w-[36px] px-2 h-7 rounded-lg border tabular-nums text-xs font-extrabold flex items-center justify-center shrink-0 ${
                  serialNumber === 1
                    ? 'bg-emerald-600 border-emerald-600 text-white'
                    : serialNumber === 2
                      ? 'bg-skybrand-600 border-skybrand-600 text-white'
                      : 'bg-slate-100 border-slate-200 text-slate-700'
                }`}
                title={`Rank #${serialNumber}`}
              >
                {serialNumber === 1 ? '1st' : serialNumber === 2 ? '2nd' : serialNumber === 3 ? '3rd' : `${serialNumber}th`}
              </div>
            )}
            <AirlineLogo code={flight.airline_code} name={flight.airline_name} size={46} />
            <div>
              <div className="flex flex-wrap items-center gap-1.5">
                <h4 className="font-bold text-slate-900 text-base leading-tight">{flight.airline_name}</h4>
                <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 tabular-nums text-[10px] font-bold">
                  {flight.airline_code}
                </span>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mt-0.5">
                <span className="font-semibold text-slate-600 tabular-nums">{flight.flight_number || 'Scheduled'}</span>
                <span>•</span>
                <span className="capitalize">{flight.cabin_class?.replace('_', ' ')}</span>
              </div>
            </div>
          </div>

          {/* Route Timeline */}
          <div className="flex-1 max-w-xl">
            <div className="flex items-center justify-between gap-4">
              <div className="text-left min-w-[82px]">
                <div className="text-xl sm:text-2xl font-extrabold text-navy-900 leading-tight tabular-nums tracking-tight">
                  {formatTime(flight.departure_time)}
                </div>
                <div className="text-sm font-bold text-slate-700 mt-0.5">{flight.origin_iata}</div>
                <div className="text-xs text-slate-500 truncate max-w-[105px]">{flight.origin_city}</div>
              </div>

              <div className="flex-1 flex flex-col items-center px-2 gap-1.5">
                <div className="text-xs font-semibold text-slate-600 flex items-center gap-1 tabular-nums">
                  <Clock className="w-3.5 h-3.5 text-slate-400" />
                  <span>{flight.duration_formatted}</span>
                </div>
                <div className="w-full flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-slate-300 shrink-0"></span>
                  <div className="flex-1 h-[1.5px] bg-slate-200"></div>
                  <span className="w-1.5 h-1.5 rounded-full bg-skybrand-500 shrink-0"></span>
                </div>
                <div className="flex flex-wrap items-center justify-center gap-1.5">
                  {flight.stops === 0 ? (
                    <span className="px-2.5 py-0.5 bg-skybrand-50 border border-skybrand-200 rounded-full text-[11px] font-bold text-skybrand-700">
                      Non-stop
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 bg-amber-50 border border-amber-300 rounded-full text-[11px] font-bold text-amber-800 whitespace-nowrap">
                      {flight.stops} {flight.stops === 1 ? 'stop' : 'stops'}
                      {flight.stop_airports?.length > 0 ? ` (${flight.stop_airports.join(', ')})` : ''}
                    </span>
                  )}
                  <span className="text-[11px] font-medium text-slate-400">{formatDate(flight.departure_time)}</span>
                </div>
              </div>

              <div className="text-right min-w-[82px]">
                <div className="text-xl sm:text-2xl font-extrabold text-navy-900 leading-tight tabular-nums tracking-tight">
                  {formatTime(flight.arrival_time)}
                </div>
                <div className="text-sm font-bold text-slate-700 mt-0.5">{flight.destination_iata}</div>
                <div className="text-xs text-slate-500 truncate max-w-[105px]">{flight.destination_city}</div>
              </div>
            </div>
          </div>

          {/* Price & Booking */}
          <div className="flex lg:flex-col items-center lg:items-end justify-between border-t lg:border-t-0 lg:border-l pt-4 lg:pt-0 lg:pl-6 border-slate-100 min-w-[190px]">
            <div className="text-left lg:text-right">
              <div className="text-2xl sm:text-[28px] font-extrabold text-navy-900 leading-none tracking-tight tabular-nums">
                {formatOfferPrice(flight.price, offerCurrency)}
              </div>
              {maxSavings > 0 && (
                <div className="text-xs font-bold text-emerald-600 mt-1 flex items-center lg:justify-end gap-1">
                  <span>Extra {formatOfferPrice(maxSavings, offerCurrency)} Off</span>
                </div>
              )}
              <div className="text-[11px] font-medium text-slate-500 mt-1">
                {passengers > 1 ? (
                  <span>
                    total for {passengers} travelers{' '}
                    <span className="text-slate-400 tabular-nums">({formatOfferPrice(Math.round(flight.price / passengers), offerCurrency)}/person)</span>
                  </span>
                ) : (
                  'per traveler'
                )}
              </div>
              {flight.exchange_rate_note && (
                <div className="text-[10px] text-skybrand-700 font-medium mt-1 max-w-[220px] lg:ml-auto">
                  {flight.exchange_rate_note}
                </div>
              )}
            </div>

            <div className="flex items-center justify-end gap-2 mt-0 lg:mt-3 shrink-0">
              <button
                type="button"
                onClick={() => onToggleSave && onToggleSave(flight)}
                className={`h-10 w-10 flex items-center justify-center rounded-xl border transition-colors ${isSaved
                    ? 'bg-rose-50 border-rose-200 text-rose-600'
                    : 'border-slate-200 text-slate-400 hover:text-rose-500 hover:bg-rose-50'
                  }`}
                title={isSaved ? 'Remove from saved' : 'Save flight'}
              >
                <Heart className={`w-4 h-4 ${isSaved ? 'fill-current' : ''}`} />
              </button>

              {flight.booking_url ? (
                <a
                  href={flight.booking_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={`h-10 px-5 active:scale-95 text-white font-bold text-sm rounded-xl shadow-md transition-all flex items-center gap-1.5 whitespace-nowrap ${flight.recommendation_badge === 'cheapest'
                      ? 'bg-emerald-600 hover:bg-emerald-700 shadow-emerald-600/25'
                      : 'bg-skybrand-600 hover:bg-skybrand-700 shadow-skybrand-600/25'
                    }`}
                  title="Book this flight"
                >
                  <span>Book Now</span>
                  <ExternalLink className="w-4 h-4" />
                </a>
              ) : (
                <span className="h-10 px-3.5 rounded-xl border border-indigo-200 bg-indigo-50 text-indigo-800 text-xs font-bold flex items-center">
                  Verified Live Fare
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Baggage, Layover & Action Strip */}
        <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between text-xs text-slate-500 gap-x-4 gap-y-2">
          <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
            <div className="flex items-center gap-1.5">
              <Luggage className={`w-4 h-4 shrink-0 ${flight.baggage_included ? 'text-emerald-600' : 'text-slate-400'}`} />
              <span className={flight.baggage_included ? 'font-medium text-slate-700' : 'text-slate-500'}>
                {(flight.baggage_details || (flight.baggage_included ? 'Baggage included' : 'Check airline baggage allowance at booking'))
                  .replace(/Baggage allowance unavailable in summary\s*[—-]\s*verify on Google Flights/gi, 'Check airline baggage allowance at booking')
                  .replace(/verify on Google Flights/gi, 'check airline rules at booking')}
              </span>
            </div>
            {flight.layover_details?.length > 0 && (
              <>
                <span className="text-slate-300">•</span>
                <span>Layover: <span className="font-semibold text-amber-700">{flight.layover_details.join(', ')}</span></span>
              </>
            )}
            {flight.last_verified_at && (
              <>
                <span className="text-slate-300">•</span>
                <span className="tabular-nums">Updated {formatTime(flight.last_verified_at)}</span>
              </>
            )}
          </div>

          <div className="flex items-center gap-2.5 ml-auto shrink-0">
            {providerOffers.length > 0 && (
              <button
                type="button"
                onClick={() => setShowComparison(!showComparison)}
                className={`px-2.5 py-1 rounded-lg text-xs font-bold flex items-center gap-1.5 border transition-all ${showComparison
                    ? 'bg-skybrand-50 border-skybrand-200 text-skybrand-700'
                    : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
                  }`}
              >
                <Layers className="w-3.5 h-3.5 text-skybrand-600" />
                <span>{providerOffers.length > 1 ? `Compare ${providerOffers.length} Providers` : 'Offer Details'}</span>
                {maxSavings > 0 && (
                  <span className="px-1.5 py-0.2 rounded text-[10px] bg-emerald-600 text-white font-extrabold">
                    Save {formatOfferPrice(maxSavings, offerCurrency)}
                  </span>
                )}
                {showComparison ? <ChevronUp className="w-3 h-3 ml-0.5" /> : <ChevronDown className="w-3 h-3 ml-0.5" />}
              </button>
            )}

            <button
              type="button"
              onClick={() => setExpanded(!expanded)}
              className="text-xs font-semibold text-skybrand-600 hover:text-skybrand-700 flex items-center gap-1"
            >
              <span>{expanded ? 'Hide itinerary' : 'Flight details'}</span>
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {/* Same-Flight Provider Comparison Drawer */}
        {showComparison && (
          <SameFlightComparison
            flight={flight}
            onSelectBooking={onSelectBooking}
            onVerifyPrice={onVerifyPrice}
            isVerifying={isVerifying}
            verificationResult={verificationResult}
          />
        )}

        {/* Itinerary Accordion */}
        {expanded && (
          <div className="mt-4 pt-4 border-t border-slate-100 bg-slate-50/80 -mx-5 -mb-5 p-5 rounded-b-2xl">
            <h5 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">Itinerary Breakdown</h5>
            {flight.segments && flight.segments.length > 0 ? (
              <div className="space-y-4">
                {flight.segments.map((seg, idx) => (
                  <div key={idx} className="bg-white p-3.5 rounded-xl border border-slate-200">
                    <div className="flex items-center justify-between text-xs text-slate-500 mb-2">
                      <span className="font-semibold text-slate-800">
                        Leg {idx + 1}: {seg.airline} ({seg.flight_number})
                      </span>
                      <span>Aircraft: {seg.aircraft || 'Commercial Jet'}</span>
                    </div>
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <div className="font-bold text-navy-900">{formatTime(seg.departure_time)}</div>
                        <div className="text-xs text-slate-600">{seg.departure_airport_name} ({seg.departure_airport})</div>
                      </div>
                      <div className="text-right">
                        <div className="font-bold text-navy-900">{formatTime(seg.arrival_time)}</div>
                        <div className="text-xs text-slate-600">{seg.arrival_airport_name} ({seg.arrival_airport})</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-600">
                Direct non-stop flight from {flight.origin_name} ({flight.origin_iata}) to {flight.destination_name} ({flight.destination_iata}).
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
