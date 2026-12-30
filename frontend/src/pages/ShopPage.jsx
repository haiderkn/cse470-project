import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PRODUCT_CATEGORIES, shopApi } from '../api/shop.js';
import ProductCard from '../components/ProductCard.jsx';
import { label } from '../utils/format.js';

// Nazmus: marketplace search across all verified shops (F16, F20).
export default function ShopPage() {
  const [tab, setTab] = useState('products');
  const [filters, setFilters] = useState({ q: '', category: '', minPrice: '', maxPrice: '', inStock: false, sort: 'new' });
  const [products, setProducts] = useState([]);
  const [shops, setShops] = useState([]);
  const [shopQuery, setShopQuery] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (tab !== 'products') return undefined;
    const timer = setTimeout(() => {
      shopApi.products(filters).then(setProducts).catch((err) => setError(err.message));
    }, 250);
    return () => clearTimeout(timer);
  }, [filters, tab]);

  useEffect(() => {
    if (tab !== 'shops') return;
    shopApi.shops({ q: shopQuery }).then(setShops).catch((err) => setError(err.message));
  }, [shopQuery, tab]);

  const set = (name, value) => setFilters((f) => ({ ...f, [name]: value }));

  return (
    <div>
      <div className="page-header">
        <h1>Pet shop</h1>
        <div className="row"><Link to="/orders">My orders</Link><Link className="btn" to="/cart">Cart</Link></div>
      </div>
      <div className="tabs" role="tablist">
        <button type="button" role="tab" aria-selected={tab === 'products'} className={`tab ${tab === 'products' ? 'active' : ''}`} onClick={() => setTab('products')}>Products</button>
        <button type="button" role="tab" aria-selected={tab === 'shops'} className={`tab ${tab === 'shops' ? 'active' : ''}`} onClick={() => setTab('shops')}>Shops</button>
      </div>
      {error && <p className="error">{error}</p>}

      {tab === 'products' && (
        <>
          <div className="card row">
            <input className="grow" aria-label="Search" placeholder="Search food, toys, litter…" value={filters.q} onChange={(e) => set('q', e.target.value)} />
            <select aria-label="Category" value={filters.category} onChange={(e) => set('category', e.target.value)}>
              <option value="">All categories</option>
              {PRODUCT_CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
            </select>
            <input type="number" aria-label="Minimum price" placeholder="Min ৳" min={0} value={filters.minPrice} onChange={(e) => set('minPrice', e.target.value)} style={{ width: 90 }} />
            <input type="number" aria-label="Maximum price" placeholder="Max ৳" min={0} value={filters.maxPrice} onChange={(e) => set('maxPrice', e.target.value)} style={{ width: 90 }} />
            <select aria-label="Sort" value={filters.sort} onChange={(e) => set('sort', e.target.value)}>
              <option value="new">Newest</option>
              <option value="price_asc">Price: low to high</option>
              <option value="price_desc">Price: high to low</option>
              <option value="name">Name</option>
            </select>
            <label className="check"><input type="checkbox" checked={filters.inStock} onChange={(e) => set('inStock', e.target.checked)} /> In stock</label>
          </div>
          {products.length === 0 && <p className="empty">No products match.</p>}
          <div className="grid-3">
            {products.map((p) => <ProductCard key={p.id} product={p} />)}
          </div>
        </>
      )}

      {tab === 'shops' && (
        <>
          <div className="card row">
            <input className="grow" aria-label="Search shops" placeholder="Shop name or area" value={shopQuery} onChange={(e) => setShopQuery(e.target.value)} />
          </div>
          {shops.length === 0 && <p className="empty">No verified shops found.</p>}
          <div className="grid-2">
            {shops.map((s) => (
              <Link key={s.id} to={`/shops/${s.id}`} className="card" style={{ color: 'inherit', textDecoration: 'none' }}>
                <div className="row-between"><strong>{s.name}</strong><span className="tag tag-ok">Verified</span></div>
                <div className="muted small">{s.address}, {s.area}</div>
                <div className="small">{s.rating != null ? `★ ${s.rating.toFixed(1)}` : 'No ratings yet'} ({s.reviewCount})</div>
              </Link>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
