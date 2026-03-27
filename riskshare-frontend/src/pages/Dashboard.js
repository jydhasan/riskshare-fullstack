import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  getWallet, getTransactions, deposit, withdraw,
  getMyListings, createListing, cancelListing,
  getMySentBids, getMyReceivedBids, resolveBid,
  getMyContracts, confirmDelivery, requestExtension, resolveExtension,
  getMarkets, getProductTypes,
} from '../api/client';
import { Modal, Confirm, Empty, StatusChip, ErrorMsg, StatCard, bdt, toast, LoadingPage } from '../components/UI';

const TABS = [
  { id: 'overview', label: '📊 সারসংক্ষেপ' },
  { id: 'my-listings', label: '📦 আমার পণ্য' },
  { id: 'add-listing', label: '➕ পণ্য যোগ' },
  { id: 'bids-received', label: '📥 পাওয়া বিড' },
  { id: 'bids-sent', label: '📤 করা বিড' },
  { id: 'contracts', label: '📋 চুক্তি' },
  { id: 'wallet', label: '💰 ওয়ালেট' },
];

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState('overview');
  const [wallet, setWallet] = useState(null);
  const [txns, setTxns] = useState([]);
  const [listings, setListings] = useState([]);
  const [sentBids, setSentBids] = useState([]);
  const [receivedBids, setReceivedBids] = useState([]);
  const [contracts, setContracts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) { navigate('/login'); return; }
    loadAll();
  }, [user]);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [w, t, l, sb, rb, c] = await Promise.allSettled([
        getWallet(), getTransactions(), getMyListings(),
        getMySentBids(), getMyReceivedBids(), getMyContracts(),
      ]);
      if (w.status === 'fulfilled') setWallet(w.value.data);
      if (t.status === 'fulfilled') setTxns(t.value.data);
      if (l.status === 'fulfilled') setListings(l.value.data);
      if (sb.status === 'fulfilled') setSentBids(sb.value.data);
      if (rb.status === 'fulfilled') setReceivedBids(rb.value.data);
      if (c.status === 'fulfilled') setContracts(c.value.data);
    } finally { setLoading(false); }
  };

  if (loading) return <LoadingPage text="ড্যাশবোর্ড লোড হচ্ছে..." />;

  const pendingBids = receivedBids.filter((b) => b.status === 'pending');
  const activeContracts = contracts.filter((c) => c.status === 'active');

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '250px 1fr', minHeight: 'calc(100vh - var(--nav-h))', gap: 0 }}>
      {/* Sidebar */}
      <div style={{ background: 'var(--green-dark)', color: '#fff', padding: '0' }}>
        {/* Profile */}
        <div style={{ padding: '28px 20px 20px', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
          <div style={{ width: 52, height: 52, background: 'var(--gold)', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 22, marginBottom: 12 }}>👤</div>
          <div style={{ fontWeight: 700, fontSize: 15 }}>{user?.full_name || `ব্যবহারকারী #${user?.user_id}`}</div>
          <div style={{ fontSize: 12, opacity: .7, marginTop: 3 }}>
            {user?.user_type === 'seller' ? 'বিক্রেতা' : user?.user_type === 'buyer' ? 'ক্রেতা' : 'ক্রেতা ও বিক্রেতা'}
          </div>
          {wallet && (
            <div style={{ marginTop: 12, background: 'rgba(255,255,255,0.1)', borderRadius: 8, padding: '8px 12px', fontSize: 13 }}>
              💰 {bdt(wallet.balance - wallet.locked_balance)} উপলব্ধ
            </div>
          )}
        </div>
        {/* Menu */}
        <div style={{ padding: '8px 0' }}>
          {TABS.map((t) => (
            <button key={t.id} onClick={() => setTab(t.id)} style={{
              display: 'flex', alignItems: 'center', width: '100%', padding: '11px 20px',
              background: tab === t.id ? 'rgba(255,255,255,0.15)' : 'transparent',
              border: 'none', color: tab === t.id ? '#fff' : 'rgba(255,255,255,0.75)',
              fontFamily: 'inherit', fontSize: 14, cursor: 'pointer', textAlign: 'left',
              borderLeft: tab === t.id ? '3px solid var(--gold)' : '3px solid transparent',
              fontWeight: tab === t.id ? 600 : 400, transition: 'all .15s',
            }}>
              {t.label}
              {t.id === 'bids-received' && pendingBids.length > 0 && (
                <span style={{ marginLeft: 'auto', background: 'var(--red)', color: '#fff', fontSize: 11, fontWeight: 700, padding: '2px 6px', borderRadius: 10 }}>{pendingBids.length}</span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div style={{ padding: '28px 28px', overflowY: 'auto', background: 'var(--bg)' }}>
        {tab === 'overview' && <OverviewTab wallet={wallet} listings={listings} receivedBids={receivedBids} contracts={contracts} pendingBids={pendingBids} />}
        {tab === 'my-listings' && <MyListingsTab listings={listings} reload={loadAll} />}
        {tab === 'add-listing' && <AddListingTab reload={loadAll} onDone={() => setTab('my-listings')} />}
        {tab === 'bids-received' && <ReceivedBidsTab bids={receivedBids} reload={loadAll} />}
        {tab === 'bids-sent' && <SentBidsTab bids={sentBids} />}
        {tab === 'contracts' && <ContractsTab contracts={contracts} reload={loadAll} />}
        {tab === 'wallet' && <WalletTab wallet={wallet} txns={txns} reload={loadAll} />}
      </div>
    </div>
  );
}

// ─── OVERVIEW ───
function OverviewTab({ wallet, listings, receivedBids, contracts, pendingBids }) {
  const activeL = listings.filter((l) => l.status === 'active').length;
  const activeC = contracts.filter((c) => c.status === 'active').length;

  return (
    <div className="fade-in">
      {pendingBids.length > 0 && (
        <div className="alert alert-warn">⚠️ আপনার <strong>{pendingBids.length}টি</strong> বিড পর্যালোচনার অপেক্ষায়। সিদ্ধান্ত নিন!</div>
      )}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(155px,1fr))', gap: 14, marginBottom: 24 }}>
        <StatCard label="সক্রিয় পণ্য" value={activeL} icon="📦" />
        <StatCard label="পাওয়া বিড" value={receivedBids.length} icon="📥" color="var(--gold-dark)" />
        <StatCard label="সক্রিয় চুক্তি" value={activeC} icon="📋" color="var(--green-mid)" />
        <StatCard label="উপলব্ধ ব্যালেন্স" value={bdt(wallet ? wallet.balance - wallet.locked_balance : 0)} icon="💰" />
        <StatCard label="লকড জামানত" value={bdt(wallet?.locked_balance || 0)} icon="🔒" color="var(--red)" />
      </div>

      <div className="card card-pad">
        <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>সাম্প্রতিক পণ্য অফার</h3>
        {listings.length === 0 ? <Empty icon="📦" title="কোনো পণ্য নেই" subtitle="প্রথম পণ্য যোগ করুন" /> : (
          <div className="table-wrap">
            <table><thead><tr><th>পণ্য</th><th>পরিমাণ</th><th>মূল্য</th><th>জামানত</th><th>অবস্থা</th></tr></thead>
              <tbody>{listings.slice(0, 5).map((l) => (
                <tr key={l.id}>
                  <td>{l.product_type?.icon} {l.product_type?.name}</td>
                  <td>{l.quantity} {l.product_type?.unit}</td>
                  <td style={{ fontWeight: 700 }}>{bdt(l.total_price)}</td>
                  <td>{bdt(l.security_amount)}</td>
                  <td><StatusChip status={l.status} /></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── MY LISTINGS ───
function MyListingsTab({ listings, reload }) {
  const [confirm, setConfirm] = useState(null);
  const cancel = async () => {
    try { await cancelListing(confirm); toast.success('পণ্য অফার বাতিল করা হয়েছে। জামানত ফেরত পাবেন।'); reload(); }
    catch (e) { toast.error(e?.response?.data?.detail || 'সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>আমার পণ্য অফার</h2>
      {listings.length === 0 ? <Empty icon="📦" title="কোনো পণ্য নেই" subtitle="পণ্য যোগ করুন ট্যাব থেকে" /> : (
        <div className="card">
          <div className="table-wrap">
            <table><thead><tr><th>পণ্য</th><th>পরিমাণ</th><th>মূল্য</th><th>জামানত</th><th>ডেলিভারি</th><th>অবস্থা</th><th>পদক্ষেপ</th></tr></thead>
              <tbody>{listings.map((l) => (
                <tr key={l.id}>
                  <td><strong>{l.product_type?.icon} {l.product_type?.name}</strong></td>
                  <td>{l.quantity} {l.product_type?.unit}</td>
                  <td style={{ fontWeight: 700 }}>{bdt(l.total_price)}</td>
                  <td>{bdt(l.security_amount)}</td>
                  <td>{l.delivery_days} দিন</td>
                  <td><StatusChip status={l.status} /></td>
                  <td>
                    {l.status === 'active' && (
                      <button className="btn btn-danger btn-sm" onClick={() => setConfirm(l.id)}>বাতিল</button>
                    )}
                  </td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>
      )}
      <Confirm open={!!confirm} onClose={() => setConfirm(null)} onConfirm={cancel} title="পণ্য বাতিল করুন" message="এই পণ্য অফার বাতিল করবেন? জামানত ফেরত পাবেন।" danger />
    </div>
  );
}

// ─── ADD LISTING ───
function AddListingTab({ reload, onDone }) {
  const { user } = useAuth();
  const [markets, setMarkets] = useState([]);
  const [productTypes, setProductTypes] = useState([]);
  const [form, setForm] = useState({ product_type_id: '', quantity: '', total_price: '', description: '', delivery_days: '7' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (user) getMarkets().then((r) => setMarkets(r.data)).catch(() => {});
  }, []);

  const onMarketChange = (e) => {
    setForm((f) => ({ ...f, product_type_id: '' }));
    if (e.target.value) getProductTypes(e.target.value).then((r) => setProductTypes(r.data)).catch(() => {});
  };

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const security = form.total_price ? Math.round(parseFloat(form.total_price) * 0.01) : 0;

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true); setError(null);
    try {
      await createListing({
        product_type_id: parseInt(form.product_type_id),
        quantity: parseFloat(form.quantity),
        total_price: parseFloat(form.total_price),
        description: form.description,
        delivery_days: parseInt(form.delivery_days),
      });
      toast.success(`পণ্য পোস্ট হয়েছে! জামানত ${bdt(security)} কাটা হয়েছে।`);
      reload();
      onDone();
    } catch (err) { setError(err); }
    finally { setLoading(false); }
  };

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>নতুন পণ্য পোস্ট করুন</h2>
      <div className="card card-pad-lg" style={{ maxWidth: 580 }}>
        <ErrorMsg error={error} />
        {security > 0 && (
          <div className="alert alert-info">💡 পোস্ট করলে <strong>{bdt(security)}</strong> জামানত হিসেবে কাটবে।</div>
        )}
        <form onSubmit={submit}>
          <div className="form-group">
            <label>মার্কেট</label>
            <select onChange={onMarketChange} required>
              <option value="">মার্কেট বেছে নিন</option>
              {markets.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label>পণ্যের ধরন *</label>
            <select value={form.product_type_id} onChange={set('product_type_id')} required>
              <option value="">পণ্য বেছে নিন</option>
              {productTypes.map((p) => <option key={p.id} value={p.id}>{p.icon} {p.name} ({p.unit})</option>)}
            </select>
          </div>
          <div className="form-row">
            <div className="form-group">
              <label>পরিমাণ *</label>
              <input type="number" placeholder="500" value={form.quantity} onChange={set('quantity')} required min="0.01" step="0.01" />
            </div>
            <div className="form-group">
              <label>মোট মূল্য (৳) *</label>
              <input type="number" placeholder="35000" value={form.total_price} onChange={set('total_price')} required min="1" />
              {security > 0 && <div className="form-note success">জামানত: {bdt(security)}</div>}
            </div>
          </div>
          <div className="form-group">
            <label>ডেলিভারির সময়সীমা (দিন) *</label>
            <select value={form.delivery_days} onChange={set('delivery_days')}>
              {[3, 5, 7, 10, 14, 21, 30].map((d) => <option key={d} value={d}>{d} দিন</option>)}
            </select>
          </div>
          <div className="form-group">
            <label>বিস্তারিত বিবরণ</label>
            <textarea rows={3} placeholder="পণ্যের মান, গ্রেড, উৎস ইত্যাদি..." value={form.description} onChange={set('description')} />
          </div>
          <button type="submit" className="btn btn-primary btn-full" disabled={loading}>
            {loading ? 'পোস্ট হচ্ছে...' : `📦 পোস্ট করুন (জামানত: ${bdt(security)})`}
          </button>
        </form>
      </div>
    </div>
  );
}

// ─── RECEIVED BIDS ───
function ReceivedBidsTab({ bids, reload }) {
  const [resolving, setResolving] = useState(null);
  const [counter, setCounter] = useState('');
  const [note, setNote] = useState('');
  const [err, setErr] = useState(null);

  const resolve = async (bid, action) => {
    setErr(null);
    try {
      await resolveBid(bid.id, { action, seller_note: note, counter_price: action === 'counter' ? parseFloat(counter) : undefined });
      toast.success(action === 'accept' ? '✅ বিড গৃহীত হয়েছে! চুক্তি তৈরি হয়েছে।' : action === 'reject' ? '❌ বিড প্রত্যাখ্যাত। ক্রেতার জামানত ফেরত দেওয়া হয়েছে।' : '↩ পাল্টা অফার পাঠানো হয়েছে।');
      setResolving(null);
      reload();
    } catch (e) { setErr(e); }
  };

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>পাওয়া বিড</h2>
      {bids.length === 0 ? <Empty icon="📥" title="কোনো বিড নেই" subtitle="আপনার পণ্যে এখনো কোনো বিড আসেনি" /> : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {bids.map((bid) => (
            <div key={bid.id} className="card card-pad">
              <div className="flex justify-between items-center mb-12" style={{ flexWrap: 'wrap', gap: 8 }}>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 15 }}>বিড #{bid.id} — Listing #{bid.listing_id}</div>
                  <div className="text-muted" style={{ fontSize: 13, marginTop: 3 }}>ক্রেতা: {bid.buyer?.full_name || `#${bid.buyer_id}`}</div>
                </div>
                <StatusChip status={bid.status} />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginBottom: 16 }}>
                {[['বিড মূল্য', bdt(bid.bid_price)], ['জামানত', bdt(bid.security_amount)], ['অতিরিক্ত দিন', `+${bid.requested_extra_days} দিন`]].map(([l, v]) => (
                  <div key={l} style={{ background: 'var(--bg)', borderRadius: 8, padding: '10px 12px', textAlign: 'center' }}>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{l}</div>
                    <div style={{ fontWeight: 700, marginTop: 4 }}>{v}</div>
                  </div>
                ))}
              </div>
              {bid.note && <div className="alert alert-info" style={{ marginBottom: 12 }}>💬 {bid.note}</div>}
              {bid.status === 'pending' && (
                resolving?.id === bid.id ? (
                  <div>
                    <ErrorMsg error={err} />
                    {resolving.action === 'counter' && (
                      <div className="form-group">
                        <label>পাল্টা মূল্য (৳)</label>
                        <input type="number" value={counter} onChange={(e) => setCounter(e.target.value)} placeholder="আপনার দাম লিখুন" />
                      </div>
                    )}
                    <div className="form-group">
                      <label>মন্তব্য (ঐচ্ছিক)</label>
                      <input type="text" value={note} onChange={(e) => setNote(e.target.value)} placeholder="ক্রেতাকে কিছু জানান..." />
                    </div>
                    <div className="flex gap-8">
                      <button className="btn btn-primary btn-sm" onClick={() => resolve(bid, resolving.action)}>নিশ্চিত করুন</button>
                      <button className="btn btn-outline btn-sm" onClick={() => setResolving(null)}>বাতিল</button>
                    </div>
                  </div>
                ) : (
                  <div className="flex gap-8" style={{ flexWrap: 'wrap' }}>
                    <button className="btn btn-primary btn-sm" onClick={() => { setResolving({ ...bid, action: 'accept' }); setNote(''); }}>✅ গ্রহণ করুন</button>
                    <button className="btn btn-danger btn-sm" onClick={() => { setResolving({ ...bid, action: 'reject' }); setNote(''); }}>❌ প্রত্যাখ্যান</button>
                    <button className="btn btn-outline btn-sm" onClick={() => { setResolving({ ...bid, action: 'counter' }); setCounter(''); setNote(''); }}>↩ পাল্টা অফার</button>
                  </div>
                )
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── SENT BIDS ───
function SentBidsTab({ bids }) {
  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>আমার করা বিড</h2>
      {bids.length === 0 ? <Empty icon="📤" title="কোনো বিড করা হয়নি" subtitle="মার্কেটে গিয়ে পণ্যে বিড করুন" /> : (
        <div className="card">
          <div className="table-wrap">
            <table><thead><tr><th>Listing #</th><th>বিড মূল্য</th><th>জামানত</th><th>পাল্টা মূল্য</th><th>অবস্থা</th><th>তারিখ</th></tr></thead>
              <tbody>{bids.map((b) => (
                <tr key={b.id}>
                  <td>#{b.listing_id}</td>
                  <td style={{ fontWeight: 700 }}>{bdt(b.bid_price)}</td>
                  <td>{bdt(b.security_amount)}</td>
                  <td>{b.counter_price ? bdt(b.counter_price) : '—'}</td>
                  <td><StatusChip status={b.status} /></td>
                  <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{new Date(b.created_at).toLocaleDateString('bn-BD')}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

// ─── CONTRACTS ───
function ContractsTab({ contracts, reload }) {
  const [extModal, setExtModal] = useState(null);
  const [extForm, setExtForm] = useState({ extra_days: 3, reason: '' });
  const [resolveExtModal, setResolveExtModal] = useState(null);
  const { user } = useAuth();

  const confirmDel = async (id) => {
    try {
      await confirmDelivery(id);
      toast.success('ডেলিভারি নিশ্চিত হয়েছে! উভয়ের জামানত মুক্ত হয়েছে।');
      reload();
    } catch (e) { toast.error(e?.response?.data?.detail || 'সমস্যা হয়েছে'); }
  };

  const submitExt = async () => {
    try {
      await requestExtension(extModal, { extra_days: parseInt(extForm.extra_days), reason: extForm.reason });
      toast.success('সময় বৃদ্ধির অনুরোধ পাঠানো হয়েছে।');
      setExtModal(null); reload();
    } catch (e) { toast.error(e?.response?.data?.detail || 'সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>চুক্তি</h2>
      {contracts.length === 0 ? <Empty icon="📋" title="কোনো চুক্তি নেই" /> : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {contracts.map((c) => {
            const isBuyer = c.buyer_id === user?.user_id;
            const deadline = new Date(c.delivery_deadline);
            const overdue = deadline < new Date();
            return (
              <div key={c.id} className="card card-pad" style={{ borderLeft: `4px solid ${c.status === 'active' ? 'var(--green)' : c.status === 'delivered' ? 'var(--gold)' : 'var(--red)'}` }}>
                <div className="flex justify-between items-center mb-12" style={{ flexWrap: 'wrap', gap: 8 }}>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 15 }}>চুক্তি #{c.id}</div>
                    <div className="text-muted" style={{ fontSize: 13, marginTop: 3 }}>
                      আপনি: {isBuyer ? 'ক্রেতা' : 'বিক্রেতা'}
                    </div>
                  </div>
                  <StatusChip status={c.status} />
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(120px,1fr))', gap: 10, marginBottom: 16 }}>
                  {[
                    ['চুক্তি মূল্য', bdt(c.agreed_price)],
                    ['আপনার জামানত', bdt(isBuyer ? c.buyer_security : c.seller_security)],
                    ['ডেলিভারি সময়সীমা', deadline.toLocaleDateString('bn-BD')],
                    ['প্ল্যাটফর্ম ফি', bdt(c.platform_fee)],
                  ].map(([l, v]) => (
                    <div key={l} style={{ background: 'var(--bg)', borderRadius: 8, padding: '10px 12px' }}>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{l}</div>
                      <div style={{ fontWeight: 700, marginTop: 4, fontSize: 14 }}>{v}</div>
                    </div>
                  ))}
                </div>
                {overdue && c.status === 'active' && <div className="alert alert-danger">⚠️ ডেলিভারির সময়সীমা পার হয়েছে!</div>}
                {c.status === 'active' && (
                  <div className="flex gap-8" style={{ flexWrap: 'wrap' }}>
                    {isBuyer && <button className="btn btn-primary btn-sm" onClick={() => confirmDel(c.id)}>✅ ডেলিভারি নিশ্চিত করুন</button>}
                    <button className="btn btn-outline btn-sm" onClick={() => { setExtModal(c.id); setExtForm({ extra_days: 3, reason: '' }); }}>⏰ সময় বৃদ্ধি অনুরোধ</button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Extension Modal */}
      <Modal open={!!extModal} onClose={() => setExtModal(null)} title="সময় বৃদ্ধির অনুরোধ" width={420}>
        <div className="form-group">
          <label>অতিরিক্ত দিন</label>
          <select value={extForm.extra_days} onChange={(e) => setExtForm((f) => ({ ...f, extra_days: e.target.value }))}>
            {[3, 5, 7, 10, 14].map((d) => <option key={d} value={d}>+{d} দিন</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>কারণ</label>
          <textarea rows={2} placeholder="কেন সময় বাড়াতে চান..." value={extForm.reason} onChange={(e) => setExtForm((f) => ({ ...f, reason: e.target.value }))} />
        </div>
        <div className="flex gap-8">
          <button className="btn btn-primary" onClick={submitExt} style={{ flex: 1 }}>অনুরোধ পাঠান</button>
          <button className="btn btn-outline" onClick={() => setExtModal(null)}>বাতিল</button>
        </div>
      </Modal>
    </div>
  );
}

// ─── WALLET ───
function WalletTab({ wallet, txns, reload }) {
  const [depModal, setDepModal] = useState(false);
  const [witModal, setWitModal] = useState(false);
  const [amount, setAmount] = useState('');
  const [loading, setLoading] = useState(false);

  const doDeposit = async () => {
    setLoading(true);
    try { await deposit(parseFloat(amount)); toast.success(`${bdt(amount)} জমা হয়েছে!`); setDepModal(false); setAmount(''); reload(); }
    catch (e) { toast.error(e?.response?.data?.detail || 'সমস্যা হয়েছে'); }
    finally { setLoading(false); }
  };

  const doWithdraw = async () => {
    setLoading(true);
    try { await withdraw(parseFloat(amount)); toast.success(`${bdt(amount)} উত্তোলন হয়েছে!`); setWitModal(false); setAmount(''); reload(); }
    catch (e) { toast.error(e?.response?.data?.detail || 'সমস্যা হয়েছে'); }
    finally { setLoading(false); }
  };

  const avail = wallet ? wallet.balance - wallet.locked_balance : 0;

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>ওয়ালেট</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(150px,1fr))', gap: 14, marginBottom: 20 }}>
        <StatCard label="মোট ব্যালেন্স" value={bdt(wallet?.balance)} icon="💰" />
        <StatCard label="লকড জামানত" value={bdt(wallet?.locked_balance)} icon="🔒" color="var(--red)" />
        <StatCard label="উপলব্ধ" value={bdt(avail)} icon="✅" color="var(--gold-dark)" />
        <StatCard label="মোট জমা" value={bdt(wallet?.total_deposited)} icon="⬆️" color="var(--green-mid)" />
        <StatCard label="মোট উত্তোলন" value={bdt(wallet?.total_withdrawn)} icon="⬇️" color="var(--text-muted)" />
      </div>
      <div className="flex gap-8 mb-24">
        <button className="btn btn-primary" onClick={() => { setDepModal(true); setAmount(''); }}>+ জমা করুন</button>
        <button className="btn btn-outline" onClick={() => { setWitModal(true); setAmount(''); }}>↑ উত্তোলন করুন</button>
      </div>

      <div className="card">
        <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border)', fontWeight: 700 }}>লেনদেনের ইতিহাস</div>
        <div className="table-wrap">
          <table><thead><tr><th>বিবরণ</th><th>ধরন</th><th>পরিমাণ</th><th>তারিখ</th></tr></thead>
            <tbody>
              {txns.length === 0 ? (
                <tr><td colSpan={4} style={{ textAlign: 'center', padding: 30, color: 'var(--text-muted)' }}>কোনো লেনদেন নেই</td></tr>
              ) : txns.map((t) => (
                <tr key={t.id}>
                  <td style={{ maxWidth: 220 }}>{t.description}</td>
                  <td><span className={`chip ${['deposit', 'security_release'].includes(t.txn_type) ? 'chip-green' : 'chip-red'}`}>{t.txn_type}</span></td>
                  <td style={{ fontWeight: 700, color: ['deposit', 'security_release'].includes(t.txn_type) ? 'var(--green)' : 'var(--red)' }}>
                    {['deposit', 'security_release'].includes(t.txn_type) ? '+' : '-'}{bdt(t.amount)}
                  </td>
                  <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{new Date(t.created_at).toLocaleString('bn-BD')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Deposit Modal */}
      <Modal open={depModal} onClose={() => setDepModal(false)} title="টাকা জমা করুন" width={380}>
        <div className="form-group">
          <label>পরিমাণ (৳)</label>
          <input type="number" placeholder="1000" value={amount} onChange={(e) => setAmount(e.target.value)} autoFocus />
        </div>
        <div className="flex gap-8">
          <button className="btn btn-primary" onClick={doDeposit} disabled={!amount || loading} style={{ flex: 1 }}>
            {loading ? 'জমা হচ্ছে...' : 'জমা করুন'}
          </button>
          <button className="btn btn-outline" onClick={() => setDepModal(false)}>বাতিল</button>
        </div>
      </Modal>

      {/* Withdraw Modal */}
      <Modal open={witModal} onClose={() => setWitModal(false)} title="টাকা উত্তোলন করুন" width={380}>
        <div className="alert alert-info">উপলব্ধ: <strong>{bdt(avail)}</strong></div>
        <div className="form-group">
          <label>পরিমাণ (৳)</label>
          <input type="number" placeholder="500" value={amount} onChange={(e) => setAmount(e.target.value)} max={avail} autoFocus />
        </div>
        <div className="flex gap-8">
          <button className="btn btn-primary" onClick={doWithdraw} disabled={!amount || loading} style={{ flex: 1 }}>
            {loading ? 'হচ্ছে...' : 'উত্তোলন করুন'}
          </button>
          <button className="btn btn-outline" onClick={() => setWitModal(false)}>বাতিল</button>
        </div>
      </Modal>
    </div>
  );
}
