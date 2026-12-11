import React from 'react';
import { SlidersHorizontal, RotateCcw, ArrowUpDown } from 'lucide-react';
import { useCurrency } from '../context/CurrencyContext';

export default function FlightFilters({
  sortBy,
  setSortBy,
  filters,
  setFilters,
  availableAirlines = [],
  minPrice = 0,
  maxPrice = 150000,
  currency = 'INR',
  onReset
}) {
  const { formatOfferPrice } = useCurrency();

  const handleAirlineToggle = (airline) => {
    if (filters.airlines.includes(airline)) {
      setFilters({ ...filters, airlines: filters.airlines.filter((a) => a !== airline) });
    } else {
      setFilters({ ...filters, airlines: [...filters.airlines, airline] });
    }
  };

  return (
    <aside className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-6">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2 font-bold text-slate-800 text-base">
          <SlidersHorizontal className="w-4 h-4 text-skybrand-600" />
          <span>Filter & Sort</span>
        </div>
        <button
          type="button"
          onClick={onReset}
          className="text-xs font-semibold text-slate-500 hover:text-skybrand-600 flex items-center gap-1 transition-colors"
        >
          <RotateCcw className="w-3 h-3" />
          Reset
        </button>
      </div>

      {/* Sort By */}
      <div>
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
          Sort Results By
        </label>
        <div className="relative">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 text-sm font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-skybrand-500 transition-all appearance-none cursor-pointer"
          >
            <option value="cheapest">Price: Lowest to Highest (Min → Max)</option>
            <option value="highest">Price: Highest to Lowest (Max → Min)</option>
            <option value="fastest">Fastest First</option>
            <option value="earliest">Earliest Departure</option>
            <option value="latest">Latest Departure</option>
          </select>
          <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none text-slate-400">
            <ArrowUpDown className="w-4 h-4" />
          </div>
        </div>
      </div>

      {/* Max Price */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <label className="text-xs font-bold uppercase tracking-wider text-slate-500">Max Price</label>
          <span className="text-sm font-bold text-navy-900 font-mono">
            {formatOfferPrice(filters.maxPrice, currency)}
          </span>
        </div>
        <input
          type="range"
          min={Math.floor(minPrice)}
          max={Math.ceil(maxPrice)}
          step={currency === 'INR' ? 500 : 10}
          value={filters.maxPrice}
          onChange={(e) => setFilters({ ...filters, maxPrice: Number(e.target.value) })}
          className="w-full accent-skybrand-500 cursor-pointer"
        />
        <div className="flex justify-between text-[11px] text-slate-400 mt-1">
          <span>{formatOfferPrice(Math.floor(minPrice), currency)}</span>
          <span>{formatOfferPrice(Math.ceil(maxPrice), currency)}</span>
        </div>
      </div>

      {/* Stops */}
      <div>
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
          Flight Stops
        </label>
        <div className="space-y-1.5">
          {[
            { id: 'all', label: 'All Flights' },
            { id: 'nonstop', label: 'Direct Non-stop Only' },
            { id: '1stop', label: 'Up to 1 Stop' }
          ].map((option) => (
            <label
              key={option.id}
              className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium cursor-pointer transition-colors ${filters.stops === option.id
                  ? 'bg-skybrand-50 text-skybrand-700 font-semibold'
                  : 'hover:bg-slate-50 text-slate-700'
                }`}
            >
              <input
                type="radio"
                name="stops"
                value={option.id}
                checked={filters.stops === option.id}
                onChange={() => setFilters({ ...filters, stops: option.id })}
                className="accent-skybrand-500"
              />
              <span>{option.label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Departure Time */}
      <div>
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
          Departure Time
        </label>
        <div className="grid grid-cols-2 gap-1.5">
          {[
            { id: 'all', label: 'Anytime' },
            { id: 'morning', label: 'Morning (06-12)' },
            { id: 'afternoon', label: 'Afternoon (12-18)' },
            { id: 'evening', label: 'Evening (18+)' }
          ].map((timeOption) => (
            <button
              key={timeOption.id}
              type="button"
              onClick={() => setFilters({ ...filters, departureTime: timeOption.id })}
              className={`p-2 rounded-xl text-xs text-left font-medium border transition-all ${filters.departureTime === timeOption.id
                  ? 'bg-navy-900 text-white border-navy-900 shadow-sm'
                  : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
                }`}
            >
              {timeOption.label}
            </button>
          ))}
        </div>
      </div>

      {/* Airlines */}
      {availableAirlines.length > 0 && (
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
            Airlines ({availableAirlines.length})
          </label>
          <div className="max-h-48 overflow-y-auto space-y-1.5 pr-1">
            {availableAirlines.map((airline) => {
              const checked = filters.airlines.length === 0 || filters.airlines.includes(airline);
              return (
                <label
                  key={airline}
                  className="flex items-center gap-2.5 text-xs text-slate-700 hover:bg-slate-50 p-1.5 rounded-lg cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => handleAirlineToggle(airline)}
                    className="accent-skybrand-500 rounded"
                  />
                  <span className="truncate">{airline}</span>
                </label>
              );
            })}
          </div>
        </div>
      )}
    </aside>
  );
}
