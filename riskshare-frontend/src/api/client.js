import axios from 'axios';

/**
 * API Base URL নির্ধারণ:
 * - Development (npm start): package.json এর proxy → localhost:8000
 * - Docker Production: nginx /api/ proxy → api:8000
 * - Custom: REACT_APP_API_URL env variable
 */
const BASE_URL = process.env.REACT_APP_API_URL || '';

const API = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
});

// JWT token auto-attach
API.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// 401 → logout
API.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.clear();
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

// ─── AUTH ───
export const login = (mobile, password) =>
  API.post('/api/auth/login', { mobile, password });
export const register = (data) =>
  API.post('/api/auth/register', data);

// ─── PUBLIC ───
export const getZones = () => API.get('/api/public/zones');
export const getMarkets = (zone_id) =>
  API.get('/api/public/markets', { params: zone_id ? { zone_id } : {} });
export const getProductTypes = (market_id) =>
  API.get('/api/public/product-types', { params: market_id ? { market_id } : {} });

// ─── LISTINGS ───
export const getListings = (params) => API.get('/api/listings/', { params });
export const getMyListings = () => API.get('/api/listings/my');
export const createListing = (data) => API.post('/api/listings/', data);
export const cancelListing = (id) => API.delete(`/api/listings/${id}`);

// ─── BIDS ───
export const placeBid = (data) => API.post('/api/bids/', data);
export const getMySentBids = () => API.get('/api/bids/my-sent');
export const getMyReceivedBids = () => API.get('/api/bids/my-received');
export const resolveBid = (id, data) => API.patch(`/api/bids/${id}/resolve`, data);

// ─── CONTRACTS ───
export const getMyContracts = () => API.get('/api/contracts/my');
export const confirmDelivery = (id) =>
  API.post(`/api/contracts/${id}/confirm-delivery`, { confirmed: true });
export const requestExtension = (id, data) =>
  API.post(`/api/contracts/${id}/request-extension`, data);
export const resolveExtension = (extId, action) =>
  API.patch(`/api/contracts/extensions/${extId}/resolve`, { action });
export const getExtensions = (contractId) =>
  API.get(`/api/contracts/${contractId}/extensions`);

// ─── WALLET ───
export const getWallet = () => API.get('/api/wallet/');
export const deposit = (amount) => API.post('/api/wallet/deposit', { amount });
export const withdraw = (amount) => API.post('/api/wallet/withdraw', { amount });
export const getTransactions = () => API.get('/api/wallet/transactions');

// ─── ADMIN ───
export const getAdminStats = () => API.get('/api/admin/stats');
export const getPendingUsers = () => API.get('/api/admin/pending-users');
export const getAllUsers = (params) => API.get('/api/admin/users', { params });
export const approveUser = (id, data) => API.patch(`/api/admin/users/${id}/approve`, data);
export const suspendUser = (id) => API.patch(`/api/admin/users/${id}/suspend`);
export const getAdminZones = () => API.get('/api/admin/zones');
export const createZone = (data) => API.post('/api/admin/zones', data);
export const updateZone = (id, data) => API.patch(`/api/admin/zones/${id}`, data);
export const getAdminMarkets = (zone_id) =>
  API.get('/api/admin/markets', { params: zone_id ? { zone_id } : {} });
export const createMarket = (data) => API.post('/api/admin/markets', data);
export const toggleMarket = (id) => API.patch(`/api/admin/markets/${id}/toggle`);
export const getAdminProductTypes = (market_id) =>
  API.get('/api/admin/product-types', { params: market_id ? { market_id } : {} });
export const createProductType = (data) => API.post('/api/admin/product-types', data);
export const toggleProductType = (id) => API.patch(`/api/admin/product-types/${id}/toggle`);
export const getRevenue = () => API.get('/api/admin/revenue');

export default API;
