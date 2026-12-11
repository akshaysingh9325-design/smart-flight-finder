import React, { useState, useEffect, useRef } from 'react';
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, X } from 'lucide-react';

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'
];

const MONTH_SHORT = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
];

const DAY_NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const DAY_HEADERS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

// Helper to pad two digits
const pad2 = (n) => String(n).padStart(2, '0');

// Converts Date object to 'YYYY-MM-DD'
export const toDateString = (date) => {
  if (!date) return '';
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`;
};

// Formats 'YYYY-MM-DD' to '18 Nov 2026'
export const formatDisplayDate = (dateStr) => {
  if (!dateStr || typeof dateStr !== 'string') return '';
  const parts = dateStr.split('-');
  if (parts.length !== 3) return dateStr;
  const [y, m, d] = parts.map(Number);
  if (isNaN(y) || isNaN(m) || isNaN(d)) return dateStr;
  return `${d} ${MONTH_SHORT[m - 1] || ''} ${y}`;
};

// Returns day of week string: 'Wednesday'
export const getWeekdayName = (dateStr) => {
  if (!dateStr || typeof dateStr !== 'string') return '';
  const parts = dateStr.split('-');
  if (parts.length !== 3) return '';
  const [y, m, d] = parts.map(Number);
  const date = new Date(y, m - 1, d);
  return DAY_NAMES[date.getDay()] || '';
};

export default function DatePicker({
  label,
  value,
  onChange,
  minDate,
  placeholder = 'Select travel date',
  required = false
}) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef(null);

  // Parse initial view month & year based on value or minDate or today
  const getInitialYearMonth = () => {
    if (value && typeof value === 'string' && value.includes('-')) {
      const [y, m] = value.split('-').map(Number);
      return { year: y, month: m - 1 };
    }
    if (minDate && typeof minDate === 'string' && minDate.includes('-')) {
      const [y, m] = minDate.split('-').map(Number);
      return { year: y, month: m - 1 };
    }
    const now = new Date();
    return { year: now.getFullYear(), month: now.getMonth() };
  };

  const [viewState, setViewState] = useState(getInitialYearMonth());

  // Keep view in sync when value changes externally
  useEffect(() => {
    if (value && typeof value === 'string' && value.includes('-')) {
      const [y, m] = value.split('-').map(Number);
      setViewState({ year: y, month: m - 1 });
    }
  }, [value]);

  // Click outside listener
  useEffect(() => {
    const handleOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    if (isOpen) {
      document.addEventListener('mousedown', handleOutside);
    }
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [isOpen]);

  const { year, month } = viewState;

  // Month navigation
  const handlePrevMonth = () => {
    if (month === 0) {
      setViewState({ year: year - 1, month: 11 });
    } else {
      setViewState({ year, month: month - 1 });
    }
  };

  const handleNextMonth = () => {
    if (month === 11) {
      setViewState({ year: year + 1, month: 0 });
    } else {
      setViewState({ year, month: month + 1 });
    }
  };

  // Generate calendar grid
  const firstDayOfMonth = new Date(year, month, 1).getDay(); // 0 is Sunday
  const daysInMonth = new Date(year, month + 1, 0).getDate(); // Total days in this month

  // Build array of days
  const calendarCells = [];
  // Blanks before 1st day
  for (let i = 0; i < firstDayOfMonth; i++) {
    calendarCells.push({ blank: true, key: `blank-${i}` });
  }
  // Days of month
  const todayStr = toDateString(new Date());

  for (let d = 1; d <= daysInMonth; d++) {
    const dateStr = `${year}-${pad2(month + 1)}-${pad2(d)}`;
    const isPast = minDate ? dateStr < minDate : false;
    const isSelected = value === dateStr;
    const isToday = dateStr === todayStr;

    calendarCells.push({
      blank: false,
      day: d,
      dateStr,
      isPast,
      isSelected,
      isToday,
      key: `day-${d}`
    });
  }

  // Handle select date
  const handleSelectDate = (dateStr) => {
    onChange(dateStr);
    setIsOpen(false);
  };

  // Quick shortcuts
  const handleQuickSelect = (offsetDays) => {
    const d = new Date();
    d.setDate(d.getDate() + offsetDays);
    const dateStr = toDateString(d);
    onChange(dateStr);
    setViewState({ year: d.getFullYear(), month: d.getMonth() });
    setIsOpen(false);
  };

  const handleClear = (e) => {
    e.stopPropagation();
    onChange('');
  };

  // Year choices for quick jump dropdown (e.g., current year - 1 to current year + 4)
  const currentYear = new Date().getFullYear();
  const yearOptions = [];
  for (let y = currentYear - 1; y <= currentYear + 4; y++) {
    yearOptions.push(y);
  }

  return (
    <div className="relative flex-1" ref={containerRef}>
      {label && (
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
          {label} {required && <span className="text-red-500">*</span>}
        </label>
      )}

      {/* Trigger Button / Input Card */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className={`w-full px-4 py-3 bg-white border rounded-xl text-left flex items-center justify-between transition-all shadow-xs ${
          isOpen
            ? 'border-skybrand-500 ring-2 ring-skybrand-100'
            : 'border-slate-300 hover:border-slate-400'
        }`}
      >
        <div className="flex items-center gap-3 overflow-hidden">
          <CalendarIcon className={`w-5 h-5 shrink-0 ${value ? 'text-skybrand-600' : 'text-slate-400'}`} />
          {value ? (
            <div className="truncate">
              <span className="font-bold text-navy-900 text-sm">
                {formatDisplayDate(value)}
              </span>
              <span className="ml-2 text-xs text-slate-500 font-medium hidden sm:inline">
                ({getWeekdayName(value)})
              </span>
            </div>
          ) : (
            <span className="text-slate-400 font-normal text-sm truncate">
              {placeholder}
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 ml-2">
          {value && (
            <span
              role="button"
              tabIndex={0}
              onClick={handleClear}
              className="p-1 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors cursor-pointer"
              title="Clear date"
            >
              <X className="w-4 h-4" />
            </span>
          )}
        </div>
      </button>

      {/* Dropdown Calendar Popup */}
      {isOpen && (
        <div className="absolute left-0 mt-2 z-50 bg-white rounded-2xl shadow-2xl border border-slate-200 p-4 w-76 sm:w-80 animate-in fade-in zoom-in-95 duration-100">
          {/* Header with Month/Year Navigation */}
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <button
              type="button"
              onClick={handlePrevMonth}
              className="p-1.5 text-slate-500 hover:text-navy-900 hover:bg-slate-100 rounded-xl transition-colors"
              title="Previous Month"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>

            {/* Month & Year Selectors */}
            <div className="flex items-center gap-1">
              <select
                value={month}
                onChange={(e) => setViewState({ year, month: Number(e.target.value) })}
                className="font-bold text-xs sm:text-sm text-navy-900 bg-slate-50 border border-slate-200 focus:outline-none cursor-pointer py-1 px-2 rounded-lg hover:bg-slate-100"
              >
                {MONTH_NAMES.map((name, idx) => (
                  <option key={name} value={idx}>
                    {name}
                  </option>
                ))}
              </select>

              <select
                value={year}
                onChange={(e) => setViewState({ year: Number(e.target.value), month })}
                className="font-bold text-xs sm:text-sm text-navy-900 bg-slate-50 border border-slate-200 focus:outline-none cursor-pointer py-1 px-2 rounded-lg hover:bg-slate-100"
              >
                {yearOptions.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={handleNextMonth}
              className="p-1.5 text-slate-500 hover:text-navy-900 hover:bg-slate-100 rounded-xl transition-colors"
              title="Next Month"
            >
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>

          {/* Quick Shortcuts */}
          <div className="flex items-center gap-1.5 py-2.5 border-b border-slate-100">
            <button
              type="button"
              onClick={() => handleQuickSelect(0)}
              className="flex-1 py-1.5 px-2 text-[11px] font-bold text-skybrand-700 bg-skybrand-50 hover:bg-skybrand-100 rounded-lg transition-colors text-center"
            >
              Today
            </button>
            <button
              type="button"
              onClick={() => handleQuickSelect(1)}
              className="flex-1 py-1.5 px-2 text-[11px] font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors text-center"
            >
              Tomorrow
            </button>
            <button
              type="button"
              onClick={() => handleQuickSelect(7)}
              className="flex-1 py-1.5 px-2 text-[11px] font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors text-center"
            >
              +7 Days
            </button>
          </div>

          {/* Day of Week Headers */}
          <div className="grid grid-cols-7 gap-1 text-center mt-3 mb-1">
            {DAY_HEADERS.map((dh, idx) => (
              <span
                key={dh}
                className={`text-[11px] font-bold uppercase tracking-wider ${
                  idx === 0 || idx === 6 ? 'text-rose-500' : 'text-slate-400'
                }`}
              >
                {dh}
              </span>
            ))}
          </div>

          {/* Dates Grid */}
          <div className="grid grid-cols-7 gap-1">
            {calendarCells.map((cell) => {
              if (cell.blank) {
                return <div key={cell.key} className="h-8 w-8" />;
              }

              if (cell.isPast) {
                return (
                  <div
                    key={cell.key}
                    className="h-8 w-8 flex items-center justify-center text-xs font-medium text-slate-300 cursor-not-allowed select-none"
                    title="Past date not available"
                  >
                    {cell.day}
                  </div>
                );
              }

              return (
                <button
                  key={cell.key}
                  type="button"
                  onClick={() => handleSelectDate(cell.dateStr)}
                  className={`h-8 w-8 rounded-xl flex items-center justify-center text-xs font-bold transition-all relative ${
                    cell.isSelected
                      ? 'bg-navy-900 text-white shadow-md shadow-navy-900/20 scale-105'
                      : cell.isToday
                      ? 'border border-skybrand-500 text-skybrand-600 hover:bg-skybrand-50'
                      : 'text-slate-700 hover:bg-slate-100 hover:text-navy-900'
                  }`}
                >
                  {cell.day}
                  {cell.isToday && !cell.isSelected && (
                    <span className="absolute bottom-1 w-1 h-1 bg-skybrand-500 rounded-full" />
                  )}
                </button>
              );
            })}
          </div>

          {/* Footer note / clear */}
          <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-500">
            <span>Select flight date</span>
            {value && (
              <button
                type="button"
                onClick={handleClear}
                className="text-red-500 hover:text-red-700 font-bold"
              >
                Clear
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
