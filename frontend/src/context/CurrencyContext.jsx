import React, { createContext, useContext, useState, useEffect } from 'react';

const CurrencyContext = createContext(null);

export const CURRENCIES = {
  INR: { code: 'INR', symbol: '₹', label: 'INR (₹)', rate: 1.0 },
  USD: { code: 'USD', symbol: '$', label: 'USD ($)', rate: 1 / 85.0 },
  EUR: { code: 'EUR', symbol: '€', label: 'EUR (€)', rate: 1 / 92.0 },
  GBP: { code: 'GBP', symbol: '£', label: 'GBP (£)', rate: 1 / 108.0 },
};

export const CurrencyProvider = ({ children }) => {
  // Default currency is Indian Rupee (INR)
  const [currency, setCurrency] = useState(() => {
    return localStorage.getItem('sff_currency') || 'INR';
  });

  useEffect(() => {
    localStorage.setItem('sff_currency', currency);
  }, [currency]);

  const currentConfig = CURRENCIES[currency] || CURRENCIES.INR;

  /**
   * Format an amount (base INR) into the selected currency with appropriate symbol and commas.
   * e.g. formatPrice(24500) -> "₹24,500"
   */
  const formatPrice = (amountInINR, includeSymbol = true) => {
    if (amountInINR === undefined || amountInINR === null || isNaN(amountInINR)) {
      return includeSymbol ? `${currentConfig.symbol}0` : '0';
    }

    const converted = amountInINR * currentConfig.rate;

    if (currency === 'INR') {
      // Indian numbering format (e.g. 1,50,000)
      const formatted = Math.round(converted).toLocaleString('en-IN');
      return includeSymbol ? `₹${formatted}` : formatted;
    } else {
      // International numbering format (e.g. $1,250)
      const formatted = Math.round(converted).toLocaleString('en-US');
      return includeSymbol ? `${currentConfig.symbol}${formatted}` : formatted;
    }
  };

  /**
   * Convert an amount into the active currency value (number)
   */
  const convertAmount = (amountInINR) => {
    return Math.round(amountInINR * currentConfig.rate);
  };

  /**
   * Format an offer in its exact provider currency (e.g. INR, USD, EUR, GBP)
   * without inventing conversion rates when sourceCurrency !== 'INR'.
   */
  const formatOfferPrice = (amount, sourceCurrency = 'INR') => {
    if (amount === undefined || amount === null || isNaN(amount)) {
      return 'N/A';
    }
    const cur = (sourceCurrency || 'INR').toUpperCase();
    if (cur === 'INR') {
      return formatPrice(amount, true);
    }
    try {
      return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: cur,
        maximumFractionDigits: 0,
      }).format(amount);
    } catch {
      return `${cur} ${Math.round(amount).toLocaleString('en-US')}`;
    }
  };

  return (
    <CurrencyContext.Provider
      value={{
        currency,
        setCurrency,
        symbol: currentConfig.symbol,
        formatPrice,
        formatOfferPrice,
        convertAmount,
        currencies: CURRENCIES,
      }}
    >
      {children}
    </CurrencyContext.Provider>
  );
};

export const useCurrency = () => useContext(CurrencyContext);
