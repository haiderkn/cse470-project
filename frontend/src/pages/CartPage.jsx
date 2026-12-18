import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, fileUrl } from '../api/client.js';
import { PAYMENT_METHODS, shopApi } from '../api/shop.js';
import { formatPrice } from '../utils/format.js';

// Nazmus: multi-shop cart and checkout (F16). Each shop becomes its own order;
// stock is reserved at checkout and released if online payment isn't completed in time.
export default function CartPage() {
  const navigate = useNavigate();
  const [cart, setCart] = useState(null);
  const [form, setForm] = useState({ deliveryAddress: '', phone: '', paymentMethod: 'BKASH' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.cart().then(setCart).catch((err) => setError(err.message));
    // Prefill delivery details from the user's profile (shared /api/users/me endpoint).
    api('/api/users/me')
      .then((p) => setForm((f) => ({ ...f, deliveryAddress: p.address ?? '', phone: p.phone ?? '' })))
      .catch(() => {});
  }, []);

  async function changeQuantity(item, quantity) {
    setError('');
    try {
      setCart(quantity < 1 ? await shopApi.removeCartItem(item.id) : await shopApi.updateCartItem(item.id, quantity));
    } catch (err) {
      setError(err.message);
    }
  }

  async function checkout(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const result = await shopApi.checkout(form);
      if (form.paymentMethod === 'COD') navigate('/orders', { state: { placed: result.orders.length } });
      else navigate(`/pay/${result.checkoutRef}`);
    } catch (err) {
      setError(err.message);
      shopApi.cart().then(setCart).catch(() => {});
    } finally {
      setBusy(false);
    }
  }

  if (!cart) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  const unavailable = cart.shops.some((g) => g.items.some((i) => !i.available));

  return (
    <div>
      <div className="page-header"><h1>Cart</h1><Link to="/shop">Continue shopping</Link></div>
      {error && <p className="error">{error}</p>}
      {cart.shops.length === 0 ? <p className="empty">Your cart is empty.</p> : (
        <div className="split-wide">
          <div>
            {cart.shops.length > 1 && <p className="notice">Items from {cart.shops.length} shops will be delivered as {cart.shops.length} separate orders.</p>}
            {cart.shops.map((g) => (
              <div key={g.shopId} className="card">
                <h2 style={{ marginTop: 0 }}><Link to={`/shops/${g.shopId}`}>{g.shopName}</Link></h2>
                {g.items.map((i) => (
                  <div key={i.id} className="row" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                    {i.imageUrl ? <img className="thumb" src={fileUrl(i.imageUrl)} alt="" style={{ width: 56, height: 56, objectFit: 'cover' }} /> : null}
                    <div className="grow">
                      <strong>{i.productName}</strong>
                      <div className="muted small">{formatPrice(i.unitPrice)} each</div>
                      {!i.available && <div className="error small">Only {i.stockQuantity} left. Lower the quantity to check out.</div>}
                    </div>
                    <div className="row">
                      <button className="btn btn-ghost btn-sm" type="button" aria-label="Decrease" onClick={() => changeQuantity(i, i.quantity - 1)}>−</button>
                      <span aria-label="Quantity">{i.quantity}</span>
                      <button className="btn btn-ghost btn-sm" type="button" aria-label="Increase" disabled={i.quantity >= i.stockQuantity}
                        onClick={() => changeQuantity(i, i.quantity + 1)}>+</button>
                    </div>
                    <strong style={{ minWidth: 80, textAlign: 'right' }}>{formatPrice(i.lineTotal)}</strong>
                    <button className="link-btn small" type="button" onClick={() => changeQuantity(i, 0)}>Remove</button>
                  </div>
                ))}
                <div className="row-between small" style={{ marginTop: 8 }}>
                  <span>Subtotal {formatPrice(g.subtotal)} + delivery {formatPrice(g.deliveryFee)}</span>
                  <strong>{formatPrice(g.subtotal + g.deliveryFee)}</strong>
                </div>
              </div>
            ))}
          </div>

          <form className="card" onSubmit={checkout}>
            <h2 style={{ marginTop: 0 }}>Checkout</h2>
            <label>Delivery address<textarea rows={2} value={form.deliveryAddress} onChange={(e) => setForm((f) => ({ ...f, deliveryAddress: e.target.value }))} required minLength={5} /></label>
            <label>Phone<input value={form.phone} onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))} required minLength={5} /></label>
            <fieldset style={{ border: 0, padding: 0 }}>
              <legend>Payment</legend>
              {PAYMENT_METHODS.map((m) => (
                <label key={m.value} className="check">
                  <input type="radio" name="payment" value={m.value} checked={form.paymentMethod === m.value}
                    onChange={() => setForm((f) => ({ ...f, paymentMethod: m.value }))} /> {m.label}
                </label>
              ))}
            </fieldset>
            {form.paymentMethod !== 'COD' && <p className="muted small">Your items are held for 15 minutes while you pay.</p>}
            <div className="row-between" style={{ margin: '12px 0' }}><span>Total ({cart.itemCount} items)</span><strong>{formatPrice(cart.total)}</strong></div>
            <button className="btn" type="submit" disabled={busy || unavailable} style={{ width: '100%' }}>
              {busy ? 'Placing order…' : form.paymentMethod === 'COD' ? 'Place order' : 'Continue to payment'}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
