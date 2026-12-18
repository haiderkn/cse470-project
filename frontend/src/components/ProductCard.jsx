import { useState } from 'react';
import { Link } from 'react-router-dom';
import { fileUrl } from '../api/client.js';
import { shopApi } from '../api/shop.js';
import { formatPrice, label } from '../utils/format.js';

// Nazmus: one product tile with "Add to cart" (F16, F20). Used by ShopPage and ShopDetailPage.
export default function ProductCard({ product: p, showShop = true }) {
  const [quantity, setQuantity] = useState(1);
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');

  async function add() {
    setError('');
    setStatus('');
    try {
      await shopApi.addToCart(p.id, quantity);
      setStatus('Added to cart');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="card compact">
      {p.imageUrl
        ? <img className="thumb" src={fileUrl(p.imageUrl)} alt={p.name} style={{ width: '100%', height: 160, objectFit: 'cover' }} />
        : <div className="placeholder-img" style={{ height: 160 }} aria-hidden="true">{label(p.category)}</div>}
      <strong style={{ display: 'block', marginTop: 6 }}>{p.name}</strong>
      {showShop && <Link className="small" to={`/shops/${p.shopId}`}>{p.shopName}</Link>}
      <div className="row-between" style={{ margin: '4px 0' }}>
        <span><strong>{formatPrice(p.price)}</strong></span>
        <span className={p.inStock ? 'tag tag-ok' : 'tag tag-bad'}>{p.inStock ? `${p.stockQuantity} in stock` : 'Out of stock'}</span>
      </div>
      {p.description && <p className="muted small" style={{ margin: '4px 0' }}>{p.description}</p>}
      {p.inStock && (
        <div className="row">
          <input type="number" aria-label="Quantity" min={1} max={Math.min(100, p.stockQuantity)} value={quantity}
            onChange={(e) => setQuantity(Math.max(1, Number(e.target.value) || 1))} style={{ width: 64 }} />
          <button className="btn btn-sm" type="button" onClick={add}>Add to cart</button>
        </div>
      )}
      {status && <p className="success small" role="status">{status} · <Link to="/cart">View cart</Link></p>}
      {error && <p className="error small">{error}</p>}
    </div>
  );
}
