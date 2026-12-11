import React, { useState, useEffect, useRef } from 'react';
import { MapPin, Search, Plane, X, Loader2 } from 'lucide-react';
import { airportService } from '../services/airportService';

export default function AirportInput({
  label,
  value,
  onChange,
  placeholder = 'City, airport, or IATA code',
  icon: Icon = Plane,
  required = false
}) {
  const [query, setQuery] = useState(value ? `${value.city || ''} (${value.iata_code || ''})` : '');
  const [results, setResults] = useState([]);
  const [isOpen, setIsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [fetchError, setFetchError] = useState(false);
  const containerRef = useRef(null);

  useEffect(() => {
    if (value && value.iata_code) {
      setQuery(`${value.city} (${value.iata_code})`);
    } else if (!value) {
      setQuery('');
    }
  }, [value]);

  useEffect(() => {
    const handleOutsideClick = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  const handleSearch = async (text) => {
    // Only allow letters, spaces, commas, hyphens and parentheses (BLOCK ALL NUMBERS 0-9)
    const lettersOnly = text.replace(/[0-9]/g, '');
    setQuery(lettersOnly);
    if (!lettersOnly || lettersOnly.trim().length < 1) {
      setResults([]);
      setIsOpen(false);
      return;
    }

    setLoading(true);
    setIsOpen(true);
    setFetchError(false);
    try {
      const data = await airportService.searchAirports(lettersOnly, 8);
      setResults(data || []);
      setFetchError(false);
    } catch (err) {
      console.error(err);
      setResults([]);
      setFetchError(true);
    } finally {
      setLoading(false);
    }
  };

  const handleSelect = (airport) => {
    onChange(airport);
    setQuery(`${airport.city} (${airport.iata_code})`);
    setIsOpen(false);
  };

  const handleKeyDown = (e) => {
    // Block numbers / digits (0-9) from being typed into airport / city fields
    if (/^[0-9]$/.test(e.key)) {
      e.preventDefault();
      return;
    }
    if (e.key === 'Enter') {
      e.preventDefault();
      if (results.length > 0) {
        handleSelect(results[0]);
      }
    }
  };

  const handleBlur = () => {
    setTimeout(() => {
      setIsOpen(false);
    }, 200);
  };

  const handleClear = () => {
    setQuery('');
    onChange(null);
    setResults([]);
    setIsOpen(false);
  };

  return (
    <div className="relative flex-1" ref={containerRef}>
      <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
        {label} {required && <span className="text-red-500">*</span>}
      </label>
      
      <div className="relative">
        <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
          <Icon className="w-5 h-5 text-slate-400" />
        </div>

        <input
          type="text"
          value={query}
          onChange={(e) => handleSearch(e.target.value)}
          onKeyDown={handleKeyDown}
          onBlur={handleBlur}
          onFocus={() => {
            if (query.trim().length >= 1) setIsOpen(true);
          }}
          placeholder={placeholder}
          autoComplete="off"
          className="w-full pl-11 pr-10 py-3 bg-white border border-slate-300 rounded-xl text-slate-800 placeholder-slate-400 font-medium text-sm focus:outline-none focus:ring-2 focus:ring-skybrand-500 focus:border-skybrand-500 transition-all shadow-sm"
        />

        {query && (
          <button
            type="button"
            onClick={handleClear}
            className="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        )}

        {loading && (
          <div className="absolute inset-y-0 right-8 pr-2 flex items-center pointer-events-none">
            <Loader2 className="w-4 h-4 text-skybrand-500 animate-spin" />
          </div>
        )}
      </div>

      {/* Autocomplete Dropdown */}
      {isOpen && (
        <div className="absolute left-0 right-0 mt-1.5 max-h-72 bg-white rounded-xl shadow-xl border border-slate-200 overflow-y-auto z-50 divide-y divide-slate-100 animate-in fade-in zoom-in-95 duration-100">
          {results.length > 0 ? (
            results.map((airport) => (
              <button
                key={airport.id}
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault();
                  handleSelect(airport);
                }}
                onClick={() => handleSelect(airport)}
                className="w-full px-4 py-3 text-left hover:bg-skybrand-50/70 cursor-pointer transition-colors flex items-center justify-between group"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-8 h-8 rounded-lg bg-slate-100 group-hover:bg-skybrand-100 flex items-center justify-center shrink-0 transition-colors">
                    <Plane className="w-4 h-4 text-slate-600 group-hover:text-skybrand-600" />
                  </div>
                  <div className="truncate">
                    <div className="text-sm font-semibold text-slate-800 group-hover:text-skybrand-700 truncate">
                      {airport.city}, {airport.country}
                    </div>
                    <div className="text-xs text-slate-500 truncate">
                      {airport.name}
                    </div>
                  </div>
                </div>

                <div className="shrink-0 ml-3">
                  <span className="inline-flex items-center px-2.5 py-1 rounded-md text-xs font-mono font-bold bg-navy-900 text-white shadow-sm">
                    {airport.iata_code}
                  </span>
                </div>
              </button>
            ))
          ) : !loading ? (
            <div className="p-4 text-center text-sm">
              {fetchError ? (
                <div className="text-amber-600 font-semibold flex flex-col items-center gap-1">
                  <span>⚠️ Backend connection issue</span>
                  <span className="text-xs text-slate-500 font-normal">Please make sure the backend server is running on port 8000.</span>
                </div>
              ) : (
                <span className="text-slate-500">
                  No matching airports found. Try typing a city name like Lucknow, Delhi, Mumbai, London...
                </span>
              )}
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}
