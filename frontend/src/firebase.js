// src/firebase.js
import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';

const firebaseConfig = {
    apiKey: process.env.REACT_APP_FIREBASE_API_KEY || "AIzaSyDs_lx4-SVnctJcyN1biAlzc1PxJ2tnQKE",
    authDomain: process.env.REACT_APP_FIREBASE_AUTH_DOMAIN || "cloud-assignment-1-414516.firebaseapp.com",
    projectId: process.env.REACT_APP_FIREBASE_PROJECT_ID || "cloud-assignment-1-414516",
    storageBucket: process.env.REACT_APP_FIREBASE_STORAGE_BUCKET || "cloud-assignment-1-414516.firebasestorage.app",
    messagingSenderId: process.env.REACT_APP_FIREBASE_MESSAGING_SENDER_ID || "487762088869",
    appId: process.env.REACT_APP_FIREBASE_APP_ID || "1:487762088869:web:d881fb570a7555266c4e4c"
  };

// Initialize Firebase
const app = initializeApp(firebaseConfig);

// Export the Auth instance
export const auth = getAuth(app);
