import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { labelOf, PAYMENT_METHODS, shopApi } from '../api/shop.js';
import { formatDateTime, formatPrice, label, statusClass } from '../utils/format.js';

// Nazmus: sandbox payment for bKash or card (F17). No real money moves and only
// masked digits are stored. Stock stays reserved until the countdown ends.

function useCountdown(until) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  if (!until) return null;
  return Math.max(0, Math.floor((new Date(until).getTime() - now) / 1000));
}

export default function PaymentPage() {
  const { ref } = useParams();
  const [payment, setPayment] = useState(null);
  const [form, setForm] = useState({ walletNumber: '', pin: '', cardNumber: '', expiry: '', cvc: '', cardHolder: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const secondsLeft = useCountdown(payment?.expiresAt);

  useEffect(() => {
    shopApi.payment(ref).then(setPayment).catch((err) => setError(err.message));
  }, [ref]);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function pay(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    const body = payment.method === 'BKASH'
      ? { walletNumber: form.walletNumber, pin: form.pin }
      : { cardNumber: form.cardNumber.replace(/\s/g, ''), expiry: form.expiry, cvc: form.cvc, cardHolder: form.cardHolder.trim() };
    try {
      setPayment(await shopApi.pay(ref, body));
      setForm((f) => ({ ...f, pin: '', cvc: '' }));
    } catch (err) {
      setError(err.message);
      setForm((f) => ({ ...f, pin: '', cvc: '' }));
      shopApi.payment(ref).then(setPayment).catch(() => {});
    } finally {
      setBusy(false);
    }
  }

  if (!payment) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  if (payment.status === 'PAID') {
    return (
      <div className="card" style={{ maxWidth: 520 }}>
        <h1>Payment successful</h1>
        <p>{formatPrice(payment.amount)} paid by {labelOf(PAYMENT_METHODS, payment.method)} {payment.payerReference && `(${payment.payerReference})`}.</p>
        <p className="muted small">Transaction {payment.transactionId} · {formatDateTime(payment.paidAt)}</p>
        <Link className="btn" to="/orders">Track my orders</Link>
      </div>
    );
  }

  const expired = payment.status === 'EXPIRED' || secondsLeft === 0;
  if (expired) {
    return (
      <div className="card" style={{ maxWidth: 520 }}>
        <h1>Payment time ran out</h1>
        <p>The reserved items were released and the orders were cancelled. You can add them to your cart again.</p>
        <Link className="btn" to="/shop">Back to shop</Link>
      </div>
    );
  }

  const minutes = Math.floor((secondsLeft ?? 0) / 60);
  const seconds = String((secondsLeft ?? 0) % 60).padStart(2, '0');

  return (
    <div style={{ maxWidth: 520 }}>
      <div className="page-header">
        <h1>Pay {formatPrice(payment.amount)}</h1>
        <span className={statusClass(payment.status)}>{label(payment.status)}</span>
      </div>
      {secondsLeft != null && <p className="notice" role="timer">Items reserved for {minutes}:{seconds}</p>}
      {payment.failureReason && <p className="error">Last attempt failed: {payment.failureReason}</p>}

      <form className="card" onSubmit={pay}>
        <p className="tag tag-info">Sandbox: no real money is charged</p>
        {payment.method === 'BKASH' ? (
          <>
            <h2 style={{ color: '#e2136e' }}>bKash</h2>
            <label>bKash number<input inputMode="numeric" value={form.walletNumber} onChange={(e) => set('walletNumber', e.target.value)}
              required pattern="01\d{9}" placeholder="01XXXXXXXXX" autoComplete="off" /></label>
            <label>PIN<input type="password" inputMode="numeric" value={form.pin} onChange={(e) => set('pin', e.target.value)}
              required pattern="\d{5}" maxLength={5} autoComplete="off" /></label>
            <p className="muted small">Test: any 01 number with any 5-digit PIN succeeds; PIN 00000 simulates insufficient balance.</p>
          </>
        ) : (
          <>
            <h2>Card</h2>
            <label>Card number<input inputMode="numeric" value={form.cardNumber} onChange={(e) => set('cardNumber', e.target.value)}
              required placeholder="4242 4242 4242 4242" autoComplete="cc-number" /></label>
            <div className="form-grid">
              <label>Expiry<input value={form.expiry} onChange={(e) => set('expiry', e.target.value)} required pattern="(0[1-9]|1[0-2])/\d{2}" placeholder="MM/YY" autoComplete="cc-exp" /></label>
              <label>CVC<input type="password" inputMode="numeric" value={form.cvc} onChange={(e) => set('cvc', e.target.value)} required pattern="\d{3,4}" autoComplete="cc-csc" /></label>
            </div>
            <label>Name on card<input value={form.cardHolder} onChange={(e) => set('cardHolder', e.target.value)} required autoComplete="cc-name" /></label>
            <p className="muted small">Test: 4242 4242 4242 4242 succeeds, 4000 0000 0000 0002 is declined. Use any future expiry.</p>
          </>
        )}
        {error && <p className="error">{error}</p>}
        <button className="btn" type="submit" disabled={busy} style={{ width: '100%' }}>{busy ? 'Processing…' : `Pay ${formatPrice(payment.amount)}`}</button>
      </form>
      <Link to="/orders">Pay later from My orders</Link>
    </div>
  );
}
