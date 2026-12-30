import { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { labelOf, ORDER_STEPS, PAYMENT_METHODS, shopApi } from '../api/shop.js';
import { formatDateTime, formatPrice, label, statusClass } from '../utils/format.js';

// Nazmus: customer order tracking Placed → Confirmed → Shipped → Delivered (F17).
export default function OrdersPage() {
  const location = useLocation();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.myOrders().then(setOrders).catch((err) => setError(err.message)).finally(() => setLoading(false));
  }, []);

  async function cancel(o) {
    if (!window.confirm(`Cancel order #${o.id} from ${o.shopName}?`)) return;
    try {
      const updated = await shopApi.cancelOrder(o.id);
      setOrders((list) => list.map((x) => (x.id === updated.id ? updated : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header"><h1>My orders</h1><Link to="/support">Need help?</Link></div>
      {location.state?.placed && <p className="success" role="status">Order placed. Pay the courier on delivery.</p>}
      {error && <p className="error">{error}</p>}
      {loading ? <p>Loading…</p> : orders.length === 0 ? <p className="empty">No orders yet. <Link to="/shop">Start shopping</Link></p> : orders.map((o) => {
        const reached = new Set(o.history.map((h) => h.status));
        const at = Object.fromEntries(o.history.map((h) => [h.status, h.at]));
        return (
          <div key={o.id} className="card">
            <div className="row-between">
              <div>
                <strong>Order #{o.id}</strong> · <Link to={`/shops/${o.shopId}`}>{o.shopName}</Link>
                <div className="muted small">{formatDateTime(o.createdAt)} · {labelOf(PAYMENT_METHODS, o.paymentMethod)} · {o.isPaid ? 'Paid' : 'Not paid yet'}</div>
              </div>
              <span className={statusClass(o.status)}>{label(o.status)}</span>
            </div>

            {o.status === 'PENDING_PAYMENT' && (
              <p className="notice">
                Waiting for payment{o.reservedUntil && ` until ${formatDateTime(o.reservedUntil)}`}.{' '}
                <Link to={`/pay/${o.checkoutRef}`}>Pay now</Link>
              </p>
            )}
            {o.status !== 'CANCELLED' && o.status !== 'PENDING_PAYMENT' && (
              <ol className="steps" aria-label="Order progress">
                {ORDER_STEPS.map((s) => (
                  <li key={s} className={reached.has(s) ? 'done' : ''}>
                    {label(s)}{at[s] && <div className="muted small">{formatDateTime(at[s])}</div>}
                  </li>
                ))}
              </ol>
            )}

            <table className="table" style={{ marginTop: 8 }}>
              <tbody>
                {o.items.map((i, n) => (
                  <tr key={n}><td>{i.productName}</td><td>× {i.quantity}</td><td style={{ textAlign: 'right' }}>{formatPrice(i.lineTotal)}</td></tr>
                ))}
                <tr><td colSpan={2} className="muted">Delivery</td><td style={{ textAlign: 'right' }}>{formatPrice(o.deliveryFee)}</td></tr>
                <tr><th colSpan={2} scope="row">Total</th><th style={{ textAlign: 'right' }}>{formatPrice(o.total)}</th></tr>
              </tbody>
            </table>
            <div className="row" style={{ marginTop: 8 }}>
              {o.canCancel && <button className="btn btn-danger btn-sm" type="button" onClick={() => cancel(o)}>Cancel order</button>}
              {o.status === 'DELIVERED' && <Link className="btn btn-ghost btn-sm" to={`/shops/${o.shopId}`}>Review this shop</Link>}
              <Link className="btn btn-ghost btn-sm" to={`/support?reference=${encodeURIComponent(`Order #${o.id}`)}&category=ORDER`}>Report a problem</Link>
            </div>
          </div>
        );
      })}
    </div>
  );
}
