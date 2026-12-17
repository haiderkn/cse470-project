// Formatting helpers shared by every module.

const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit',
});
const dateFormat = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
const timeFormat = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' });

export const formatDateTime = (value) => (value ? dateTimeFormat.format(new Date(value)) : '');
export const formatDate = (value) => (value ? dateFormat.format(new Date(value)) : '');
export const formatTime = (value) => (value ? timeFormat.format(new Date(value)) : '');
export const formatPrice = (amount) => `৳ ${Number(amount ?? 0).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;

/** 'HOME_VISIT' -> 'Home visit' */
export function label(value) {
  if (!value) return '';
  const text = String(value).replace(/_/g, ' ').toLowerCase();
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Value for <input type="datetime-local"> from an ISO string or Date (local time). */
export function toLocalInput(value) {
  const d = value ? new Date(value) : new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** ISO string (with time zone) from an <input type="datetime-local"> value. */
export function fromLocalInput(value) {
  return value ? new Date(value).toISOString() : null;
}

export const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

/** CSS class for a status tag: green, amber, red or blue. */
export function statusClass(status) {
  const good = ['VERIFIED', 'COMPLETED', 'DELIVERED', 'PAID', 'APPROVED', 'RESOLVED', 'AVAILABLE', 'DONE'];
  const warn = ['PENDING', 'PENDING_PAYMENT', 'IN_PROGRESS', 'MEETING_SCHEDULED', 'DUE_TODAY', 'SUBMITTED', 'OPEN'];
  const bad = ['REJECTED', 'CANCELLED', 'EXPIRED', 'FAILED', 'OVERDUE', 'CLOSED'];
  if (good.includes(status)) return 'tag tag-ok';
  if (warn.includes(status)) return 'tag tag-warn';
  if (bad.includes(status)) return 'tag tag-bad';
  return 'tag';
}
