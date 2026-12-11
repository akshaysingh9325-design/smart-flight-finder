import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid
} from 'recharts';
import { BarChart3 } from 'lucide-react';
import { useCurrency } from '../context/CurrencyContext';

export default function PriceComparisonChart({ flights = [] }) {
  const { formatPrice } = useCurrency();
  if (!flights || flights.length === 0) return null;

  // Prepare chart data: aggregate lowest price per airline
  const airlineMap = {};
  flights.forEach((f) => {
    if (!airlineMap[f.airline_name] || f.price < airlineMap[f.airline_name].price) {
      airlineMap[f.airline_name] = {
        name: f.airline_name.replace('Air Lines', 'Air').replace('Airways', 'Air'),
        fullName: f.airline_name,
        price: f.price,
        duration: f.duration_formatted,
        stops: f.stops === 0 ? 'Non-stop' : `${f.stops} stop`,
      };
    }
  });

  const data = Object.values(airlineMap).sort((a, b) => a.price - b.price);
  const minPrice = data[0]?.price || 0;

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const item = payload[0].payload;
      return (
        <div className="bg-navy-900 text-white p-3 rounded-xl shadow-lg text-xs space-y-1">
          <p className="font-bold text-sm text-skybrand-300">{item.fullName}</p>
          <p className="text-emerald-400 font-extrabold text-base">{formatPrice(item.price)}</p>
          <p className="text-slate-300">Duration: {item.duration} ({item.stops})</p>
          {item.price === minPrice && (
            <p className="text-xs text-emerald-300 font-semibold">🏆 Lowest Fare</p>
          )}
        </div>
      );
    }
    return null;
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm mb-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-skybrand-600" />
          <h3 className="font-bold text-slate-800 text-base">
            Airline Fare Comparison
          </h3>
        </div>
        <span className="text-xs text-slate-500 font-medium">
          Lowest fare per carrier ({formatPrice(minPrice)} min)
        </span>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 10, left: -10, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
            <XAxis
              dataKey="name"
              tick={{ fontSize: 11, fill: '#64748b' }}
              interval={0}
              angle={-20}
              textAnchor="end"
            />
            <YAxis
              tick={{ fontSize: 11, fill: '#64748b' }}
              tickFormatter={(v) => formatPrice(v)}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="price" radius={[6, 6, 0, 0]}>
              {data.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={entry.price === minPrice ? '#10b981' : '#0e8ce4'}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
