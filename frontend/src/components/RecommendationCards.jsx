import React from 'react';
import { Award, Zap, ThumbsUp, Compass, ExternalLink } from 'lucide-react';
import { useCurrency } from '../context/CurrencyContext';

export default function RecommendationCards({ cheapest, fastest, bestValue, bestDirect }) {
  const { formatOfferPrice } = useCurrency();

  if (!cheapest && !fastest && !bestValue && !bestDirect) return null;

  const CardWrapper = ({ item, className, title, children }) =>
    item.booking_url ? (
      <a
        href={item.booking_url}
        target="_blank"
        rel="noopener noreferrer"
        className={className}
        title={title}
      >
        {children}
      </a>
    ) : (
      <div className={className} title={title}>
        {children}
      </div>
    );

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* Cheapest */}
      {cheapest && (
        <CardWrapper
          item={cheapest}
          className="block bg-gradient-to-br from-emerald-50 to-white border-2 border-emerald-300 rounded-2xl p-4 shadow-sm hover:shadow-md transition-all"
          title={`Cheapest offer from ${cheapest.provider}`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-extrabold bg-emerald-600 text-white">
              <Award className="w-3.5 h-3.5" />
              Cheapest Available
            </span>
            <span className="text-xl font-black text-emerald-950 font-mono">
              {formatOfferPrice(cheapest.price, cheapest.currency)}
            </span>
          </div>
          <div className="text-sm font-bold text-slate-800">{cheapest.airline_name} ({cheapest.flight_number})</div>
          <div className="text-xs text-slate-500 flex items-center justify-between mt-1">
            <span>{cheapest.duration_formatted} • {cheapest.stops === 0 ? 'Non-stop' : `${cheapest.stops} stop`}</span>
            <span className="text-emerald-700 font-bold text-[11px] flex items-center gap-1">
              {cheapest.provider} {cheapest.booking_url && <ExternalLink className="w-3 h-3" />}
            </span>
          </div>
          <div className="mt-2 text-[11px] text-emerald-800/90 font-medium bg-emerald-100/60 p-2 rounded-lg leading-relaxed">
            {cheapest.recommendation_reason}
          </div>
        </CardWrapper>
      )}

      {/* Fastest */}
      {fastest && (
        <CardWrapper
          item={fastest}
          className="block bg-gradient-to-br from-skybrand-50 to-white border-2 border-skybrand-300 rounded-2xl p-4 shadow-sm hover:shadow-md transition-all"
          title={`Fastest offer from ${fastest.provider}`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-extrabold bg-skybrand-600 text-white">
              <Zap className="w-3.5 h-3.5" />
              Fastest Journey
            </span>
            <span className="text-xl font-black text-navy-900 font-mono">
              {formatOfferPrice(fastest.price, fastest.currency)}
            </span>
          </div>
          <div className="text-sm font-bold text-slate-800">{fastest.airline_name} ({fastest.flight_number})</div>
          <div className="text-xs text-slate-500 flex items-center justify-between mt-1">
            <span>{fastest.duration_formatted} • {fastest.stops === 0 ? 'Non-stop' : `${fastest.stops} stop`}</span>
            <span className="text-skybrand-700 font-bold text-[11px] flex items-center gap-1">
              {fastest.provider} {fastest.booking_url && <ExternalLink className="w-3 h-3" />}
            </span>
          </div>
          <div className="mt-2 text-[11px] text-skybrand-800 font-medium bg-skybrand-100/60 p-2 rounded-lg leading-relaxed">
            {fastest.recommendation_reason}
          </div>
        </CardWrapper>
      )}

      {/* Best Value */}
      {bestValue && (
        <CardWrapper
          item={bestValue}
          className="block bg-gradient-to-br from-amber-50 to-white border-2 border-amber-300 rounded-2xl p-4 shadow-sm hover:shadow-md transition-all"
          title={`Best overall offer from ${bestValue.provider}`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-extrabold bg-amber-600 text-white">
              <ThumbsUp className="w-3.5 h-3.5" />
              Best Overall
            </span>
            <span className="text-xl font-black text-amber-950 font-mono">
              {formatOfferPrice(bestValue.price, bestValue.currency)}
            </span>
          </div>
          <div className="text-sm font-bold text-slate-800">{bestValue.airline_name} ({bestValue.flight_number})</div>
          <div className="text-xs text-slate-500 flex items-center justify-between mt-1">
            <span>{bestValue.duration_formatted} • {bestValue.stops === 0 ? 'Non-stop' : `${bestValue.stops} stop`}</span>
            <span className="text-amber-800 font-bold text-[11px] flex items-center gap-1">
              {bestValue.provider} {bestValue.booking_url && <ExternalLink className="w-3 h-3" />}
            </span>
          </div>
          <div className="mt-2 text-[11px] text-amber-900 font-medium bg-amber-100/60 p-2 rounded-lg leading-relaxed">
            {bestValue.recommendation_reason}
          </div>
        </CardWrapper>
      )}

      {/* Best Direct Flight */}
      {bestDirect && (
        <CardWrapper
          item={bestDirect}
          className="block bg-gradient-to-br from-purple-50 to-white border-2 border-purple-300 rounded-2xl p-4 shadow-sm hover:shadow-md transition-all"
          title={`Best direct offer from ${bestDirect.provider}`}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-extrabold bg-purple-600 text-white">
              <Compass className="w-3.5 h-3.5" />
              Best Direct
            </span>
            <span className="text-xl font-black text-purple-950 font-mono">
              {formatOfferPrice(bestDirect.price, bestDirect.currency)}
            </span>
          </div>
          <div className="text-sm font-bold text-slate-800">{bestDirect.airline_name} ({bestDirect.flight_number})</div>
          <div className="text-xs text-slate-500 flex items-center justify-between mt-1">
            <span>{bestDirect.duration_formatted} • Non-stop</span>
            <span className="text-purple-700 font-bold text-[11px] flex items-center gap-1">
              {bestDirect.provider} {bestDirect.booking_url && <ExternalLink className="w-3 h-3" />}
            </span>
          </div>
          <div className="mt-2 text-[11px] text-purple-900 font-medium bg-purple-100/60 p-2 rounded-lg leading-relaxed">
            {bestDirect.recommendation_reason}
          </div>
        </CardWrapper>
      )}
    </div>
  );
}
