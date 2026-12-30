// Nazmus: API calls for the Pet Shop Marketplace (F16-F20).
import { api, apiUpload, query } from './client.js';

export const PRODUCT_CATEGORIES = ['FOOD', 'LITTER', 'TOY', 'ACCESSORY', 'HEALTH', 'OTHER'];
export const PAYMENT_METHODS = [
  { value: 'BKASH', label: 'bKash' },
  { value: 'CARD', label: 'Debit / credit card' },
  { value: 'COD', label: 'Cash on delivery' },
];
export function labelOf(list, value) {
  return list.find((item) => item.value === value)?.label ?? value;
}

export const ORDER_STEPS = ['PLACED', 'CONFIRMED', 'SHIPPED', 'DELIVERED'];
export const NEXT_ORDER_STATUS = { PLACED: 'CONFIRMED', CONFIRMED: 'SHIPPED', SHIPPED: 'DELIVERED' };
export const TICKET_CATEGORIES = ['ORDER', 'PRODUCT', 'SHOP', 'PROVIDER', 'OTHER'];
export const TICKET_STATUSES = ['OPEN', 'IN_PROGRESS', 'RESOLVED'];

export const shopApi = {
  // ---- Shops (F19) ----
  shops: (filters = {}) => api(`/api/shops${query(filters)}`),
  shop: (id) => api(`/api/shops/${id}`),
  myShop: () => api('/api/shops/mine'),
  registerShop: (body) => api('/api/shops', { method: 'POST', body }),
  updateShop: (id, body) => api(`/api/shops/${id}`, { method: 'PUT', body }),
  allShops: () => api('/api/shops/admin/all'),
  verifyShop: (id, status, note) => api(`/api/shops/${id}/verification`, { method: 'PUT', body: { status, note } }),

  // ---- Products & inventory (F20) ----
  products: (filters = {}) => api(`/api/products${query(filters)}`),
  product: (id) => api(`/api/products/${id}`),
  myProducts: () => api('/api/products/mine'),
  createProduct: (body) => api('/api/products', { method: 'POST', body }),
  updateProduct: (id, body) => api(`/api/products/${id}`, { method: 'PUT', body }),
  deleteProduct: (id) => api(`/api/products/${id}`, { method: 'DELETE' }),
  uploadProductImage: (id, file) => {
    const form = new FormData();
    form.append('file', file);
    return apiUpload(`/api/products/${id}/image`, form);
  },

  // ---- Cart & checkout (F16) ----
  cart: () => api('/api/cart'),
  addToCart: (productId, quantity = 1) => api('/api/cart/items', { method: 'POST', body: { productId, quantity } }),
  updateCartItem: (id, quantity) => api(`/api/cart/items/${id}`, { method: 'PUT', body: { quantity } }),
  removeCartItem: (id) => api(`/api/cart/items/${id}`, { method: 'DELETE' }),
  checkout: (body) => api('/api/cart/checkout', { method: 'POST', body }),

  // ---- Payments (F17) ----
  payment: (ref) => api(`/api/payments/${ref}`),
  pay: (ref, body) => api(`/api/payments/${ref}/pay`, { method: 'POST', body }),

  // ---- Orders & tracking (F17) ----
  myOrders: () => api('/api/orders/me'),
  shopOrders: (status) => api(`/api/orders/shop${query({ status })}`),
  order: (id) => api(`/api/orders/${id}`),
  setOrderStatus: (id, status) => api(`/api/orders/${id}/status`, { method: 'PUT', body: { status } }),
  cancelOrder: (id) => api(`/api/orders/${id}/cancel`, { method: 'POST' }),

  // ---- Shop dashboard (F18) ----
  dashboard: () => api('/api/shop-dashboard'),

  // ---- Complaints & customer care (F18) ----
  myTickets: () => api('/api/support-tickets'),
  createTicket: (body) => api('/api/support-tickets', { method: 'POST', body }),
  allTickets: (status) => api(`/api/support-tickets/admin/all${query({ status })}`),
  setTicketStatus: (id, status, adminReply) => api(`/api/support-tickets/${id}/status`, { method: 'PUT', body: { status, adminReply } }),

  // ---- Policies & helpline (F18) ----
  policies: () => api('/api/policies', { auth: false }),
  policy: (slug) => api(`/api/policies/${slug}`, { auth: false }),
  savePolicy: (slug, body) => api(`/api/policies/${slug}`, { method: 'PUT', body }),
  deletePolicy: (slug) => api(`/api/policies/${slug}`, { method: 'DELETE' }),
  helpline: () => api('/api/policies/helpline', { auth: false }),
  saveHelpline: (body) => api('/api/policies/helpline', { method: 'PUT', body }),
};
