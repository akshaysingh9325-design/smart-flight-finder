import React from 'react';
import {
  ExternalLink, CheckCircle2, ShieldCheck, Tag, Info,
  ArrowRight, Clock, AlertCircle, Calendar
} from 'lucide-react';
import { useCurrency } from '../context/CurrencyContext';

export default function SameFlightComparison({
  flight,
  onSelectBooking,
  onVerifyPrice,
  isVerifying = false,
  verificationResult = null
}) {
  const { formatOfferPrice } = useCurrency();
  const providerOffers = flight.provider_offers || [];

  if (providerOffers.length === 0) {
    return (
      <div className="p-4 bg-slate-50 rounded-xl text-xs text-slate-600 border border-slate-200">
        <div className="flex items-center gap-2 font-medium">
          <Info className="w-4 h-4 text-slate-500" />
          <span>Fare available directly from <strong>{flight.airline_name}</strong>. No middleman markups.</span>
        </div>
      </div>
    );
  }

  // Filter available offers with genuine prices and sort cheapest first (1st, 2nd, 3rd...)
  const verifiedOffers = providerOffers
    .filter((p) => p.status === 'available' && p.total_price !== null && p.total_price !== undefined)
    .sort((a, b) => a.total_price - b.total_price);
  const unavailableOffers = providerOffers.filter(
    (p) => p.status === 'price_unavailable' || p.total_price === null || p.total_price === undefined
  );

  const cheapestPrice = flight.cheapest_provider_price || (verifiedOffers.length > 0 ? verifiedOffers[0].total_price : flight.price);
  const highestPrice = flight.highest_provider_price || cheapestPrice;
  const maxSavings = verifiedOffers.length > 1 ? flight.max_savings || (highestPrice - cheapestPrice) : 0;

  const formatTimestamp = (isoString) => {
    if (!isoString) return 'Unverified';
    try {
      const d = new Date(isoString);
      return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true });
    } catch {
      return isoString;
    }
  };

  const formatExpiry = (isoString) => {
    if (!isoString) return null;
    try {
      const d = new Date(isoString);
      return d.toLocaleDateString('en-IN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoString;
    }
  };

  return (
    <div className="mt-4 border-t border-slate-200 pt-4">
      {/* Header Summary */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-3 bg-gradient-to-r from-sky-50 via-slate-50 to-emerald-50 p-3.5 rounded-xl border border-sky-100">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-sky-800">
              Same-Flight Price Comparison
            </span>
            <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-sky-100 text-sky-900 border border-sky-200">
              Flight: {flight.flight_number}
            </span>
            <span className="text-[11px] text-slate-500 hidden sm:inline">
              • Verified Departure {flight.departure_time ? new Date(flight.departure_time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }) : ''}
            </span>
          </div>
          <p className="text-xs text-slate-600 mt-0.5">
            {verifiedOffers.length > 1
              ? 'Real provider-sourced fares comparing identical flight schedules'
              : `Offer retrieved from ${flight.provider || 'provider API'}`}
          </p>
        </div>

        {maxSavings > 0 && verifiedOffers.length > 1 && (
          <div className="flex items-center gap-2 bg-emerald-600 text-white px-3 py-1.5 rounded-lg shadow-sm">
            <Tag className="w-3.5 h-3.5" />
            <span className="text-xs font-extrabold">
              Save up to {formatOfferPrice(maxSavings, flight.currency)}
            </span>
          </div>
        )}
      </div>

      {/* Verification Feedback Notice if revalidated */}
      {verificationResult && (
        <div className={`mb-3 p-3 rounded-xl text-xs flex items-center justify-between gap-2 border ${verificationResult.is_valid
          ? 'bg-emerald-50 text-emerald-900 border-emerald-200'
          : 'bg-amber-50 text-amber-900 border-amber-200'
          }`}>
          <div className="flex items-center gap-2">
            {verificationResult.is_valid ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
            )}
            <span>{verificationResult.message}</span>
          </div>
          <span className="text-[11px] font-mono text-slate-500">
            Checked: {new Date(verificationResult.verified_at).toLocaleTimeString()}
          </span>
        </div>
      )}

      {/* Providers Comparison Table */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-100/90 text-slate-700 uppercase font-bold text-[11px] tracking-wider">
            <tr>
              <th className="py-2.5 px-3">Provider & API Source</th>
              <th className="py-2.5 px-3">Fare Breakdown</th>
              <th className="py-2.5 px-3">Baggage & Policy</th>
              <th className="py-2.5 px-3">Payable Price</th>
              <th className="py-2.5 px-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {/* 1. Verified Live Offers (Ranked 1st, 2nd, 3rd...) */}
            {verifiedOffers.map((provider, idx) => {
              const rank = idx + 1;
              const ordinal = rank === 1 ? '1st' : rank === 2 ? '2nd' : rank === 3 ? '3rd' : `${rank}th`;
              const isCheapest = provider.is_cheapest || rank === 1;
              const priceDiff = provider.price_difference;

              return (
                <tr
                  key={provider.provider_id}
                  className={`hover:bg-slate-50/80 transition-colors ${isCheapest && verifiedOffers.length > 1 ? 'bg-emerald-50/30' : ''
                    }`}
                >
                  {/* Provider Name, Logo & API Source */}
                  <td className="py-3 px-3">
                    <div className="flex items-center gap-2.5">
                      <span className={`px-1.5 py-0.5 rounded font-mono text-[10px] font-extrabold shrink-0 ${rank === 1
                          ? 'bg-emerald-600 text-white'
                          : rank === 2
                            ? 'bg-skybrand-600 text-white'
                            : 'bg-slate-200 text-slate-700'
                        }`}>
                        {ordinal}
                      </span>
                      <div className="w-8 h-8 rounded-md border border-slate-200 bg-white p-1 flex items-center justify-center shrink-0">
                        {provider.provider_logo ? (
                          <img
                            src={provider.provider_logo}
                            alt={provider.provider_name}
                            className="max-h-full max-w-full object-contain"
                            onError={(e) => { e.target.style.display = 'none'; }}
                          />
                        ) : (
                          <span className="text-[10px] font-bold text-slate-700">
                            {provider.provider_name.slice(0, 2).toUpperCase()}
                          </span>
                        )}
                      </div>
                      <div>
                        <div className="font-bold text-slate-900 flex items-center gap-1.5">
                          <span>{provider.provider_name}</span>
                          {isCheapest && verifiedOffers.length > 1 && (
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-extrabold bg-emerald-100 text-emerald-800 border border-emerald-200">
                              Lowest Fare
                            </span>
                          )}
                        </div>
                        <div className="text-[10px] text-sky-700 font-medium">
                          Source: {provider.api_source || 'Authorized API'}
                        </div>
                        <div className="text-[9px] text-slate-400 mt-0.5 flex items-center gap-2">
                          <span>Checked: {formatTimestamp(provider.last_verified_at)}</span>
                          {provider.offer_expiry && (
                            <span>• Expires: {formatExpiry(provider.offer_expiry)}</span>
                          )}
                        </div>
                      </div>
                    </div>
                  </td>

                  {/* Genuine Fare Breakdown */}
                  <td className="py-3 px-3">
                    {provider.base_fare !== null && provider.base_fare !== undefined && provider.taxes_and_fees !== null && provider.taxes_and_fees !== undefined ? (
                      <>
                        <div className="text-slate-800 font-medium">
                          Base Fare: {formatOfferPrice(provider.base_fare, provider.currency || flight.currency)}
                        </div>
                        <div className="text-[11px] text-slate-500">
                          Taxes & Mandatory Fees: {formatOfferPrice(provider.taxes_and_fees, provider.currency || flight.currency)}
                        </div>
                      </>
                    ) : (
                      <div className="text-[11px] text-slate-500">
                        Total fare only (tax breakdown not itemized by provider)
                      </div>
                    )}
                  </td>

                  {/* Baggage & Policy */}
                  <td className="py-3 px-3">
                    <div className="text-slate-800 font-medium truncate max-w-[200px]" title={provider.baggage_included}>
                      {provider.baggage_included || 'Not specified by provider API'}
                    </div>
                    <div className="text-[10px] text-slate-500 truncate max-w-[200px]" title={provider.refund_policy}>
                      {provider.refund_policy}
                    </div>
                  </td>

                  {/* Final Total Price */}
                  <td className="py-3 px-3">
                    <div className="text-base font-black font-mono text-slate-900">
                      {formatOfferPrice(provider.total_price, provider.currency || flight.currency)}
                    </div>
                    {priceDiff > 0 && verifiedOffers.length > 1 ? (
                      <div className="text-[10px] text-slate-400 font-medium">
                        +{formatOfferPrice(priceDiff, provider.currency || flight.currency)} vs lowest
                      </div>
                    ) : (
                      <div className="text-[10px] text-emerald-600 font-semibold flex items-center gap-0.5">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Verified Live</span>
                      </div>
                    )}
                  </td>

                  {/* Actions */}
                  <td className="py-3 px-3 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <a
                        href={provider.booking_url || flight.booking_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`px-3 py-1.5 rounded-lg text-[11px] font-bold text-white flex items-center gap-1.5 shadow-xs transition-all ${isCheapest
                          ? 'bg-emerald-600 hover:bg-emerald-700 shadow-emerald-600/20'
                          : 'bg-skybrand-600 hover:bg-skybrand-700 shadow-skybrand-600/20'
                          }`}
                        title={`View price on official ${provider.provider_name} website`}
                      >
                        <span>Visit {provider.provider_name}</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </td>
                </tr>
              );
            })}

            {/* 2. Unconnected Providers (No fabricated prices; clearly labeled as Price Unavailable) */}
            {unavailableOffers.map((provider) => (
              <tr
                key={provider.provider_id}
                className="bg-slate-50/50 hover:bg-slate-50 transition-colors"
              >
                {/* Provider Name & Logo */}
                <td className="py-3 px-3">
                  <div className="flex items-center gap-2.5 opacity-80">
                    <div className="w-8 h-8 rounded-md border border-slate-200 bg-white p-1 flex items-center justify-center shrink-0">
                      {provider.provider_logo ? (
                        <img
                          src={provider.provider_logo}
                          alt={provider.provider_name}
                          className="max-h-full max-w-full object-contain grayscale"
                          onError={(e) => { e.target.style.display = 'none'; }}
                        />
                      ) : (
                        <span className="text-[10px] font-bold text-slate-500">
                          {provider.provider_name.slice(0, 2).toUpperCase()}
                        </span>
                      )}
                    </div>
                    <div>
                      <div className="font-semibold text-slate-700 flex items-center gap-1.5">
                        <span>{provider.provider_name}</span>
                        <span className="px-1.5 py-0.2 rounded text-[9px] font-semibold bg-slate-200 text-slate-600">
                          Partner Channel
                        </span>
                      </div>
                      <div className="text-[10px] text-slate-400">
                        {provider.api_source}
                      </div>
                    </div>
                  </div>
                </td>

                {/* Fare Breakdown */}
                <td className="py-3 px-3 text-slate-400 italic text-[11px]">
                  Direct quote required
                </td>

                {/* Baggage & Policy */}
                <td className="py-3 px-3 text-slate-500 text-[11px]">
                  {provider.refund_policy}
                </td>

                {/* Status: Price Unavailable */}
                <td className="py-3 px-3">
                  <span className="inline-block px-2 py-0.5 rounded-md bg-slate-100 text-slate-500 font-medium text-[11px] border border-slate-200">
                    Price unavailable
                  </span>
                  <div className="text-[9px] text-slate-400 mt-0.5">
                    Live API not connected
                  </div>
                </td>

                {/* Action: Direct Visit Button to check live rate on partner website */}
                <td className="py-3 px-3 text-right">
                  <a
                    href={provider.booking_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-sky-300 text-sky-700 hover:bg-sky-50 text-[11px] font-bold transition-colors"
                    title={`Check live price on ${provider.provider_name}`}
                  >
                    <span>Check Live Fare</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Footer verification bar */}
      <div className="mt-3 flex flex-wrap items-center justify-between text-[11px] text-slate-500 px-1 gap-2">
        <div className="flex items-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-sky-600" />
          <span>Fares reflect genuine airline base tariffs & mandatory statutory taxes (ASF, UDF, GST). Zero synthetic markups.</span>
        </div>

        {onVerifyPrice && (
          <button
            onClick={() => onVerifyPrice(flight)}
            disabled={isVerifying}
            className="text-skybrand-700 hover:text-skybrand-900 font-semibold underline flex items-center gap-1 cursor-pointer disabled:opacity-50"
          >
            <Clock className="w-3 h-3" />
            <span>{isVerifying ? 'Checking Live Inventory...' : 'Re-verify Live Fare'}</span>
          </button>
        )}
      </div>
    </div>
  );
}
