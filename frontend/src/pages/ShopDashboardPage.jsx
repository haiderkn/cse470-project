import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fileUrl } from '../api/client.js';
import { labelOf, NEXT_ORDER_STATUS, PAYMENT_METHODS, PRODUCT_CATEGORIES, shopApi } from '../api/shop.js';
import { formatDateTime, formatPrice, label, statusClass } from '../utils/format.js';

// Nazmus: shop owner workspace. Registration & verification (F19), analytics (F18),
// order processing (F17) and the product catalogue with inventory (F20).
const TABS = ['Overview', 'Orders', 'Products', 'Shop profile'];

export default function ShopDashboardPage() {
  const [shop, setShop] = useState(undefined);
  const [tab, setTab] = useState(TABS[0]);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi
      .myShop()
      .then(setShop)
      .catch((err) => (err.status === 404 ? setShop(null) : setError(err.message)));
  }, []);

  if (shop === undefined) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  if (!shop) {
    return (
      <div style={{ maxWidth: 640 }}>
        <div className="page-header"><h1>Register your shop</h1></div>
        <p className="notice">After you register, an admin checks your trade licence. You can list products once the shop is verified.</p>
        <ShopForm onSaved={setShop} />
      </div>
    );
  }

  const verified = shop.verificationStatus === 'VERIFIED';

  return (
    <div>
      <div className="page-header">
        <h1>{shop.name}</h1>
        <div className="row">
          <span className={statusClass(shop.verificationStatus)}>{label(shop.verificationStatus)}</span>
          {verified && <Link to={`/shops/${shop.id}`}>View public page</Link>}
        </div>
      </div>
      {shop.verificationStatus === 'PENDING' && <p className="notice">Waiting for admin verification. Products can be added once you're verified.</p>}
      {shop.verificationStatus === 'REJECTED' && (
        <p className="notice strong">Verification was rejected{shop.reviewNote && `: ${shop.reviewNote}`}. Fix the details in Shop profile (for example, the trade licence number) to resubmit.</p>
      )}
      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t} className={`tab ${tab === t ? 'active' : ''}`} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>
      {tab === 'Overview' && <Overview />}
      {tab === 'Orders' && <Orders />}
      {tab === 'Products' && <Products canEdit={verified} />}
      {tab === 'Shop profile' && <ShopForm shop={shop} onSaved={setShop} />}
    </div>
  );
}

// ---------------------------------------------------------------- Overview (F18)
function Overview() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.dashboard().then(setData).catch((err) => setError(err.message));
  }, []);

  if (!data) return error ? <p className="error">{error}</p> : <p>Loading…</p>;

  const maxRevenue = Math.max(1, ...data.salesByDay.map((d) => d.revenue));
  const stat = (title, value) => (
    <div className="card compact">
      <div className="muted small">{title}</div>
      <div style={{ fontSize: '1.5rem', fontWeight: 600 }}>{value}</div>
    </div>
  );

  return (
    <div>
      <div className="grid-3" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))' }}>
        {stat('Revenue (all time)', formatPrice(data.revenueTotal))}
        {stat('Revenue (30 days)', formatPrice(data.revenue30Days))}
        {stat('Orders', data.ordersTotal)}
        {stat('Average order', formatPrice(data.averageOrderValue))}
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Sales, last 30 days</h2>
        {data.salesByDay.every((d) => d.revenue === 0) ? <p className="muted">No sales yet.</p> : (
          <div role="img" aria-label="Daily revenue bar chart" style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 160 }}>
            {data.salesByDay.map((d) => (
              <div key={d.date} title={`${d.date}: ${formatPrice(d.revenue)}, ${d.orders} orders`}
                style={{ flex: 1, height: `${(d.revenue / maxRevenue) * 100}%`, minHeight: d.revenue ? 2 : 0, background: 'var(--primary)', borderRadius: '3px 3px 0 0' }} />
            ))}
          </div>
        )}
        <div className="row small muted" style={{ marginTop: 8 }}>
          {Object.entries(data.ordersByStatus).map(([s, n]) => <span key={s}>{label(s)}: <strong>{n}</strong></span>)}
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginTop: 0 }}>Best sellers</h2>
          {data.bestSellers.length === 0 ? <p className="muted">No sales yet.</p> : (
            <table className="table">
              <thead><tr><th scope="col">Product</th><th scope="col">Sold</th><th scope="col">Revenue</th></tr></thead>
              <tbody>{data.bestSellers.map((b) => <tr key={b.productName}><td>{b.productName}</td><td>{b.quantity}</td><td>{formatPrice(b.revenue)}</td></tr>)}</tbody>
            </table>
          )}
        </div>
        <div className="card">
          <h2 style={{ marginTop: 0 }}>Low stock (≤ {data.lowStockThreshold})</h2>
          {data.lowStock.length === 0 ? <p className="muted">All products are well stocked.</p> : data.lowStock.map((p) => (
            <div key={p.productId} className="row-between">
              <span>{p.productName}</span>
              <span className={p.stockQuantity === 0 ? 'tag tag-bad' : 'tag tag-warn'}>{p.stockQuantity} left</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- Orders (F17)
function Orders() {
  const [status, setStatus] = useState('');
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.shopOrders(status).then(setOrders).catch((err) => setError(err.message));
  }, [status]);

  async function move(o, next) {
    if (next === 'CANCELLED' && !window.confirm(`Cancel order #${o.id}? The stock goes back to your inventory.`)) return;
    setError('');
    try {
      const updated = await shopApi.setOrderStatus(o.id, next);
      setOrders((list) => list.map((x) => (x.id === updated.id ? updated : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}>
        <option value="">All orders</option>
        {['PENDING_PAYMENT', 'PLACED', 'CONFIRMED', 'SHIPPED', 'DELIVERED', 'CANCELLED'].map((s) => <option key={s} value={s}>{label(s)}</option>)}
      </select>
      {error && <p className="error">{error}</p>}
      {orders.length === 0 && <p className="empty">No orders.</p>}
      {orders.map((o) => {
        const next = NEXT_ORDER_STATUS[o.status];
        return (
          <div key={o.id} className="card compact">
            <div className="row-between">
              <div>
                <strong>#{o.id}</strong> · {o.customerName} · {o.phone}
                <div className="muted small">{formatDateTime(o.createdAt)} · {labelOf(PAYMENT_METHODS, o.paymentMethod)} · {o.isPaid ? 'Paid' : 'Unpaid'}</div>
                <div className="small">{o.deliveryAddress}</div>
              </div>
              <span className={statusClass(o.status)}>{label(o.status)}</span>
            </div>
            <div className="small" style={{ margin: '6px 0' }}>
              {o.items.map((i) => `${i.productName} × ${i.quantity}`).join(', ')} · <strong>{formatPrice(o.total)}</strong>
            </div>
            <div className="row">
              {next && <button className="btn btn-sm" type="button" onClick={() => move(o, next)}>Mark {label(next).toLowerCase()}</button>}
              {(o.status === 'PLACED' || o.status === 'CONFIRMED') && (
                <button className="btn btn-danger btn-sm" type="button" onClick={() => move(o, 'CANCELLED')}>Cancel</button>
              )}
              {o.status === 'PENDING_PAYMENT' && <span className="muted small">Waiting for the customer to pay.</span>}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------- Products (F20)
const EMPTY_PRODUCT = { name: '', category: 'FOOD', description: '', price: '', stockQuantity: 10, active: true };

function Products({ canEdit }) {
  const [products, setProducts] = useState([]);
  const [form, setForm] = useState(EMPTY_PRODUCT);
  const [image, setImage] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    shopApi.myProducts().then(setProducts).catch((err) => setError(err.message));
  }, []);

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function save(e) {
    e.preventDefault();
    setError('');
    const body = { ...form, description: form.description || null, price: Number(form.price), stockQuantity: Number(form.stockQuantity) };
    try {
      let saved = editingId ? await shopApi.updateProduct(editingId, body) : await shopApi.createProduct(body);
      if (image) saved = await shopApi.uploadProductImage(saved.id, image);
      setProducts((list) => (editingId ? list.map((p) => (p.id === saved.id ? saved : p)) : [saved, ...list]));
      setForm(EMPTY_PRODUCT);
      setImage(null);
      setEditingId(null);
      e.target.reset();
    } catch (err) {
      setError(err.message);
    }
  }

  async function quickStock(p, delta) {
    try {
      const saved = await shopApi.updateProduct(p.id, {
        name: p.name, category: p.category, description: p.description, price: p.price, active: p.active,
        stockQuantity: Math.max(0, p.stockQuantity + delta),
      });
      setProducts((list) => list.map((x) => (x.id === saved.id ? saved : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(p) {
    if (!window.confirm(`Delete "${p.name}"? Past orders keep their details.`)) return;
    try {
      await shopApi.deleteProduct(p.id);
      setProducts((list) => list.filter((x) => x.id !== p.id));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="split-wide">
      <div>
        {error && <p className="error">{error}</p>}
        {products.length === 0 && <p className="empty">No products yet.</p>}
        {products.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col"></th><th scope="col">Product</th><th scope="col">Price</th><th scope="col">Stock</th><th scope="col"></th></tr></thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id} style={!p.active ? { opacity: 0.55 } : undefined}>
                    <td>{p.imageUrl && <img className="thumb" src={fileUrl(p.imageUrl)} alt="" style={{ width: 44, height: 44, objectFit: 'cover' }} />}</td>
                    <td>{p.name}<div className="muted small">{label(p.category)}{!p.active && ' · hidden'}</div></td>
                    <td>{formatPrice(p.price)}</td>
                    <td>
                      <div className="row">
                        <button className="btn btn-ghost btn-sm" type="button" aria-label="Remove one" disabled={!canEdit || p.stockQuantity === 0} onClick={() => quickStock(p, -1)}>−</button>
                        <span className={p.stockQuantity === 0 ? 'tag tag-bad' : p.stockQuantity <= 5 ? 'tag tag-warn' : 'tag'}>{p.stockQuantity}</span>
                        <button className="btn btn-ghost btn-sm" type="button" aria-label="Add one" disabled={!canEdit} onClick={() => quickStock(p, 1)}>+</button>
                      </div>
                    </td>
                    <td className="row">
                      <button className="btn btn-ghost btn-sm" type="button" disabled={!canEdit} onClick={() => {
                        setEditingId(p.id);
                        setForm({ name: p.name, category: p.category, description: p.description ?? '', price: p.price, stockQuantity: p.stockQuantity, active: p.active });
                      }}>Edit</button>
                      <button className="btn btn-danger btn-sm" type="button" disabled={!canEdit} onClick={() => remove(p)}>Delete</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <form className="card" onSubmit={save}>
        <h2 style={{ marginTop: 0 }}>{editingId ? 'Edit product' : 'Add product'}</h2>
        {!canEdit && <p className="notice small">Available after your shop is verified.</p>}
        <fieldset disabled={!canEdit} style={{ border: 0, padding: 0, margin: 0 }}>
          <label>Name<input value={form.name} onChange={(e) => set('name', e.target.value)} required minLength={2} /></label>
          <label>Category
            <select value={form.category} onChange={(e) => set('category', e.target.value)}>
              {PRODUCT_CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
            </select>
          </label>
          <div className="form-grid">
            <label>Price (৳)<input type="number" min="0.01" step="0.01" value={form.price} onChange={(e) => set('price', e.target.value)} required /></label>
            <label>Stock<input type="number" min={0} value={form.stockQuantity} onChange={(e) => set('stockQuantity', e.target.value)} required /></label>
          </div>
          <label>Description<textarea rows={3} value={form.description} onChange={(e) => set('description', e.target.value)} /></label>
          <label>Image<input type="file" accept="image/*" onChange={(e) => setImage(e.target.files[0] || null)} /></label>
          <label className="check"><input type="checkbox" checked={form.active} onChange={(e) => set('active', e.target.checked)} /> Visible to customers</label>
          <div className="row">
            <button className="btn" type="submit">{editingId ? 'Save' : 'Add product'}</button>
            {editingId && <button className="btn btn-ghost" type="button" onClick={() => { setEditingId(null); setForm(EMPTY_PRODUCT); }}>Cancel</button>}
          </div>
        </fieldset>
      </form>
    </div>
  );
}

// ---------------------------------------------------------------- Shop profile (F19)
function ShopForm({ shop, onSaved }) {
  const [form, setForm] = useState({
    name: shop?.name ?? '', tradeLicenseNo: shop?.tradeLicenseNo ?? '', address: shop?.address ?? '',
    area: shop?.area ?? '', phone: shop?.phone ?? '', description: shop?.description ?? '',
  });
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));

  async function save(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    const body = { ...form, description: form.description || null };
    try {
      onSaved(shop ? await shopApi.updateShop(shop.id, body) : await shopApi.registerShop(body));
      setMessage(shop ? 'Saved.' : 'Shop registered.');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card" onSubmit={save} style={{ maxWidth: 640 }}>
      <label>Shop name<input value={form.name} onChange={(e) => set('name', e.target.value)} required minLength={2} /></label>
      <label>Trade licence number<input value={form.tradeLicenseNo} onChange={(e) => set('tradeLicenseNo', e.target.value)} required minLength={3} /></label>
      <label>Address<input value={form.address} onChange={(e) => set('address', e.target.value)} required minLength={3} /></label>
      <div className="form-grid">
        <label>Area<input value={form.area} onChange={(e) => set('area', e.target.value)} required minLength={2} /></label>
        <label>Phone<input value={form.phone} onChange={(e) => set('phone', e.target.value)} required minLength={5} /></label>
      </div>
      <label>About the shop<textarea rows={3} value={form.description} onChange={(e) => set('description', e.target.value)} /></label>
      {message && <p className="success" role="status">{message}</p>}
      {error && <p className="error">{error}</p>}
      <button className="btn" type="submit">{shop ? 'Save' : 'Register shop'}</button>
    </form>
  );
}
