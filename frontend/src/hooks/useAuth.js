/**
 * Corenexus AI — Auth Hook (Simple)
 *
 * Basic authentication state management.
 * For hackathon demo, we use a simple local state.
 * In production, this would connect to Supabase Auth.
 */

import { useState, useCallback } from 'react';

export function useAuth() {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('corenexus_user');
    return saved ? JSON.parse(saved) : null;
  });

  const login = useCallback(async (email, name) => {
    // Simple local auth for demo
    const userData = { email, name, id: 'demo-user' };
    setUser(userData);
    localStorage.setItem('corenexus_user', JSON.stringify(userData));
    return userData;
  }, []);

  const logout = useCallback(() => {
    setUser(null);
    localStorage.removeItem('corenexus_user');
  }, []);

  return { user, login, logout, isAuthenticated: !!user };
}
