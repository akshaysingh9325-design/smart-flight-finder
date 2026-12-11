import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { CurrencyProvider } from './context/CurrencyContext';
import Navbar from './components/Navbar';
import HomePage from './pages/HomePage';
import SearchResultsPage from './pages/SearchResultsPage';
import DashboardPage from './pages/DashboardPage';
import SavedFlightsPage from './pages/SavedFlightsPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import { Plane, ShieldCheck, Heart } from 'lucide-react';

function Footer() {
  return (
    <footer className="bg-navy-900 text-slate-400 text-xs py-12 border-t border-navy-800 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6 pb-8 border-b border-navy-800">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-skybrand-500 text-white flex items-center justify-center font-bold">
              <Plane className="w-4 h-4 -rotate-45" />
            </div>
            <span className="font-extrabold text-white text-lg tracking-tight">
              Smart<span className="text-skybrand-400">Flight</span>Finder
            </span>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-6 text-slate-300">
            <Link to="/" className="hover:text-white transition-colors">Search Flights</Link>
            <Link to="/dashboard" className="hover:text-white transition-colors">Fare Analytics</Link>
            <Link to="/saved" className="hover:text-white transition-colors">Saved Wishlist</Link>
            <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer" className="hover:text-white transition-colors">FastAPI Docs</a>
          </div>
        </div>

        <div className="flex flex-col md:flex-row items-center justify-between gap-4 text-slate-400 text-[11px] leading-relaxed">
          <p>
            Smart Flight Finder compares airfares from supported airlines and flight data providers. Airport datasets sourced from verified Public Domain OpenFlights database covering 6,000+ commercial passenger hubs.
          </p>
          <p className="shrink-0 text-slate-400">
            © {new Date().getFullYear()} Smart Flight Finder. Built with React & FastAPI.
          </p>
        </div>
      </div>
    </footer>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <CurrencyProvider>
        <Router>
          <div className="min-h-screen flex flex-col bg-slate-50 text-slate-800 font-sans">
            <Navbar />
            <main className="flex-1">
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/search" element={<SearchResultsPage />} />
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/saved" element={<SavedFlightsPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
              </Routes>
            </main>
            <Footer />
          </div>
        </Router>
      </CurrencyProvider>
    </AuthProvider>
  );
}
