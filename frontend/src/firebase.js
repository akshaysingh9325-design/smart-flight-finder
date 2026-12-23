import { initializeApp, getApps, getApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';
import { getAnalytics, isSupported as isAnalyticsSupported } from 'firebase/analytics';

/**
 * Firebase Web App configuration loaded from Vite environment variables (frontend/.env).
 * Get these values from Firebase Console -> Project Settings -> General -> Your apps.
 */
const firebaseConfig = {
  apiKey: (import.meta.env.VITE_FIREBASE_API_KEY || '').trim(),
  authDomain: (import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || '').trim(),
  projectId: (import.meta.env.VITE_FIREBASE_PROJECT_ID || '').trim(),
  storageBucket: (import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || '').trim(),
  messagingSenderId: (import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || '').trim(),
  appId: (import.meta.env.VITE_FIREBASE_APP_ID || '').trim(),
  ...(import.meta.env.VITE_FIREBASE_MEASUREMENT_ID
    ? { measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID.trim() }
    : {}),
};

const REQUIRED_KEYS = ['apiKey', 'authDomain', 'projectId', 'appId'];

function hasRealValue(val) {
  return Boolean(val) && !val.startsWith('YOUR_') && !val.includes('REPLACE_ME');
}

export const isFirebaseConfigured = REQUIRED_KEYS.every((key) =>
  hasRealValue(firebaseConfig[key])
);

let app = null;
let auth = null;
let db = null;
let analytics = null;
let initializationError = null;

if (isFirebaseConfigured) {
  try {
    app = getApps().length > 0 ? getApp() : initializeApp(firebaseConfig);
    auth = getAuth(app);
    db = getFirestore(app);

    if (typeof window !== 'undefined' && hasRealValue(firebaseConfig.measurementId)) {
      isAnalyticsSupported()
        .then((supported) => {
          if (supported && app) {
            analytics = getAnalytics(app);
          }
        })
        .catch(() => {
          analytics = null;
        });
    }
  } catch (err) {
    initializationError = err instanceof Error ? err.message : String(err);
  }
}

/**
 * Returns non-sensitive Firebase initialization status for diagnostics.
 */
export function getFirebaseStatus() {
  const missingKeys = REQUIRED_KEYS.filter((key) => !hasRealValue(firebaseConfig[key]));
  return {
    configured: isFirebaseConfigured,
    initialized: Boolean(app),
    projectId: isFirebaseConfigured ? firebaseConfig.projectId : null,
    missingKeys,
    error: initializationError,
  };
}

export { app, auth, db, analytics, firebaseConfig };
export default app;
