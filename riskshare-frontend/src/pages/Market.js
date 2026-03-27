import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { getListings, getMarkets, getZones, placeBid } from '../api/client';
import { Modal, Empty, StatusChip, ErrorMsg, bdt, toast, LoadingPage } from '../components/UI';

export default function MarketPage() {
  const { user } = useAuth();
  const [zones, setZones] = useState([]);
  const [markets, setMarkets] = useState([]);
  const [listings, setListings] = useState([]);
  const [selZone, setSelZone] = useState('');
  const [selMarket, setSelMarket] = useState('');
  const [loading, setLoading] = useState(false);
  const [bidModal, setBidModal] = useState(null); // listing object
  const [bidForm, setBidForm] = useState({ bid_price: '', requested_extra_days: 0, note: '' });
  const [bidLoading, setBidLoading] = useState(false);
  const [bidError, setBidError] = useState(null);

  useEffect(() => {
    getZones().then((r) => setZones(r.data)).catch(() => {});
    fetchListings();
  }, []);

  const fetchListings = async (params = {}) => {
    setLoading(true);
    try {
      const r = await getListings({ status: 'active', ...params });
      setListings(r.data);
    } catch { } finally { setLoading(false); }
  };

  const onZoneChange = (e) => {
    setSelZone(e.target.value);
    setSelMarket('');
    setMarkets([]);
    if (e.target.value) getMarkets(e.target.value).then((r) => setMarkets(r.data)).catch(() => {});
  };

  const onMarketChange = (e) => {
    setSelMarket(e.target.value);
    fetchListings(e.target.value ? { market_id: e.target.value } : {});
  };

  const openBid = (listing) => {
    if (!user) { toast.warn('বিড করতে প্রথমে লগইন করুন'); return; }
    setBidModal(listing);
    setBidForm({ bid_price: listing.total_price, requested_extra_days: 0, note: '' });
    setBidError(null);
  };

  const submitBid = async () => {
    if (!bidForm.bid_price || bidForm.bid_price <= 0) { setBidError({ message: 'বিড মূল্য দিন' }); return; }
    setBidLoading(true); setBidError(null);
    try {
      await placeBid({
        listing_id: bidModal.id,
        bid_price: parseFloat(bidForm.bid_price),
        requested_extra_days: parseInt(bidForm.requested_extra_days) || 0,
        note: bidForm.note,
      });
      toast.success('বিড সফলভাবে জমা হয়েছে! বিক্রেতার সিদ্ধান্তের অপেক্ষা করুন।');
      setBidModal(null);
      fetchListings(selMarket ? { market_id: selMarket } : {});
    } catch (err) { setBidError(err); }
    finally { setBidLoading(false); }
  };

  const security = bidForm.bid_price ? Math.round(parseFloat(bidForm.bid_price) * 0.01) : 0;

  return (
    <div style={{ maxWidth: 1080, margin: '0 auto', padding: '32px 20px' }}>
      {/* Header + Filters */}
      <div className="flex justify-between items-center mb-24" style={{ flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700 }}>মার্কেট</h2>
          <p className="text-muted mt-8">পণ্য খুঁজুন এবং বিড করুন</p>
        </div>
        <div className="flex gap-8" style={{ flexWrap: 'wrap' }}>
          <select value={selZone} onChange={onZoneChange} style={{ padding: '8px 14px', border: '1.5px solid var(--border)', borderRadius: 8, fontFamily: 'inherit', fontSize: 14, minWidth: 130 }}>
            <option value="">সব জেলা</option>
            {zones.map((z) => <option key={z.id} value={z.id}>{z.name}</option>)}
          </select>
          <select value={selMarket} onChange={onMarketChange} disabled={!selZone} style={{ padding: '8px 14px', border: '1.5px solid var(--border)', borderRadius: 8, fontFamily: 'inherit', fontSize: 14, minWidth: 170 }}>
            <option value="">সব মার্কেট</option>
            {markets.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
          <button className="btn btn-outline" onClick={() => fetchListings(selMarket ? { market_id: selMarket } : {})}>🔄 রিফ্রেশ</button>
        </div>
      </div>

      {/* Listings */}
      {loading ? <LoadingPage text="পণ্য লোড হচ্ছে..." /> : listings.length === 0 ? (
        <Empty icon="📦" title="কোনো পণ্য নেই" subtitle="বর্তমানে কোনো সক্রিয় অফার নেই" />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {listings.map((l) => <ListingCard key={l.id} listing={l} onBid={openBid} user={user} />)}
        </div>
      )}

      {/* BID MODAL */}
      <Modal open={!!bidModal} onClose={() => setBidModal(null)} title="বিড করুন" width={540}>
        {bidModal && (
          <div>
            <div className="alert alert-info">
              💡 বিড গৃহীত হলে আপনার বিড মূল্যের <strong>১% ({bdt(security)})</strong> জামানত হিসেবে কাটা হবে।
            </div>
            <ErrorMsg error={bidError} />

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginBottom: 20 }}>
              {[
                ['পণ্য', `${bidModal.product_type?.name} — ${bidModal.quantity}${bidModal.product_type?.unit}`],
                ['বিক্রেতার দাম', bdt(bidModal.total_price)],
                ['ডেলিভারি', `${bidModal.delivery_days} দিন`],
              ].map(([l, v]) => (
                <div key={l} style={{ background: 'var(--bg)', borderRadius: 8, padding: '10px 12px', textAlign: 'center' }}>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{l}</div>
                  <div style={{ fontWeight: 700, marginTop: 4, fontSize: 14 }}>{v}</div>
                </div>
              ))}
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>আপনার বিড মূল্য (৳) *</label>
                <input type="number" value={bidForm.bid_price} onChange={(e) => setBidForm((f) => ({ ...f, bid_price: e.target.value }))} placeholder="মূল্য লিখুন" />
                {security > 0 && <div className="form-note success">জামানত: {bdt(security)}</div>}
              </div>
              <div className="form-group">
                <label>অতিরিক্ত ডেলিভারি দিন</label>
                <select value={bidForm.requested_extra_days} onChange={(e) => setBidForm((f) => ({ ...f, requested_extra_days: e.target.value }))}>
                  <option value="0">অতিরিক্ত সময় নেই</option>
                  <option value="3">+৩ দিন</option>
                  <option value="7">+৭ দিন</option>
                  <option value="14">+১৪ দিন</option>
                </select>
              </div>
            </div>
            <div className="form-group">
              <label>বার্তা (ঐচ্ছিক)</label>
              <input type="text" placeholder="বিক্রেতাকে কিছু জানাতে চাইলে লিখুন..." value={bidForm.note} onChange={(e) => setBidForm((f) => ({ ...f, note: e.target.value }))} />
            </div>

            <div className="flex gap-8">
              <button className="btn btn-primary" onClick={submitBid} disabled={bidLoading} style={{ flex: 1 }}>
                {bidLoading ? 'জমা হচ্ছে...' : `✅ বিড করুন (জামানত: ${bdt(security)})`}
              </button>
              <button className="btn btn-outline" onClick={() => setBidModal(null)}>বাতিল</button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

function ListingCard({ listing, onBid, user }) {
  const isSeller = user?.user_id === listing.seller_id;
  const canBid = listing.status === 'active' && !isSeller;

  return (
    <div className="card fade-in" style={{ padding: '18px 22px', display: 'flex', alignItems: 'center', gap: 18, flexWrap: 'wrap', transition: 'box-shadow .2s', cursor: 'default' }}
      onMouseOver={(e) => e.currentTarget.style.boxShadow = 'var(--shadow-lg)'}
      onMouseOut={(e) => e.currentTarget.style.boxShadow = 'var(--shadow)'}>
      <div style={{ width: 50, height: 50, background: 'var(--green-light)', borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 26, flexShrink: 0 }}>
        {listing.product_type?.icon || '📦'}
      </div>
      <div style={{ flex: 1, minWidth: 160 }}>
        <div style={{ fontWeight: 700, fontSize: 15 }}>{listing.product_type?.name}</div>
        <div className="text-muted" style={{ fontSize: 13, marginTop: 3 }}>
          পরিমাণ: {listing.quantity} {listing.product_type?.unit} &nbsp;|&nbsp;
          বিক্রেতা: {listing.seller?.full_name || `#${listing.seller_id}`} &nbsp;|&nbsp;
          ডেলিভারি: {listing.delivery_days} দিন
        </div>
        {listing.description && <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>{listing.description}</div>}
      </div>
      <div style={{ textAlign: 'right', minWidth: 130 }}>
        <div style={{ fontSize: 20, fontWeight: 800, color: 'var(--green-dark)', fontFamily: "'Baloo Da 2', cursive" }}>{bdt(listing.total_price)}</div>
        <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>জামানত: {bdt(listing.security_amount)}</div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6, minWidth: 110, alignItems: 'flex-end' }}>
        <StatusChip status={listing.status} />
        {canBid ? (
          <button className="btn btn-primary btn-sm" onClick={() => onBid(listing)}>বিড করুন</button>
        ) : listing.status === 'bid_locked' ? (
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>🔒 বিড চলছে</span>
        ) : isSeller ? (
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>আপনার পণ্য</span>
        ) : (
          <button className="btn btn-outline btn-sm" onClick={() => onBid(listing)}>বিড করুন</button>
        )}
      </div>
    </div>
  );
}
