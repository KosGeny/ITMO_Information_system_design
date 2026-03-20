/**
 * Контекст аутентификации.
 * Управляет состоянием пользователя, токенами и методами входа/выхода.
 */

import { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  // Проверка авторизации при загрузке
  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      // Проверяем токен, загружая данные пользователя
      authAPI.getCurrentUser()
        .then((response) => {
          setUser(response.data);
          setIsAuthenticated(true);
        })
        .catch(() => {
          // Токен истёк, пробуем обновить
          const refreshToken = localStorage.getItem('refresh_token');
          if (refreshToken) {
            authAPI.refreshToken(refreshToken)
              .then((response) => {
                const { access_token, refresh_token } = response.data;
                localStorage.setItem('access_token', access_token);
                localStorage.setItem('refresh_token', refresh_token);
                return authAPI.getCurrentUser();
              })
              .then((response) => {
                setUser(response.data);
                setIsAuthenticated(true);
              })
              .catch(() => {
                logout();
              });
          } else {
            logout();
          }
        })
        .finally(() => {
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, []);

  // Вход пользователя
  const login = async (email, password) => {
    const response = await authAPI.loginForm(
      new URLSearchParams({ username: email, password })
    );
    const { access_token, refresh_token } = response.data;
    
    localStorage.setItem('access_token', access_token);
    localStorage.setItem('refresh_token', refresh_token);
    
    const userResponse = await authAPI.getCurrentUser();
    setUser(userResponse.data);
    setIsAuthenticated(true);
    
    return userResponse.data;
  };

  // Регистрация пользователя
  const register = async (email, password) => {
    const response = await authAPI.register(email, password);
    const { access_token, refresh_token } = response.data;
    
    localStorage.setItem('access_token', access_token);
    localStorage.setItem('refresh_token', refresh_token);
    
    const userResponse = await authAPI.getCurrentUser();
    setUser(userResponse.data);
    setIsAuthenticated(true);
    
    return userResponse.data;
  };

  // Выход пользователя
  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setUser(null);
    setIsAuthenticated(false);
  };

  const value = {
    user,
    loading,
    isAuthenticated,
    login,
    register,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
