import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  getAdminStats, getPendingUsers, getAllUsers, approveUser, suspendUser,
  getAdminZones, createZone, updateZone,
  getAdminMarkets, createMarket, toggleMarket,
  getAdminProductTypes, createProductType, toggleProductType,
  getRevenue,
} from '../api/client';
import { Modal, Empty, StatusChip, ErrorMsg, StatCard, bdt, toast, LoadingPage } from '../components/UI';

const TABS = [
  { id: 'overview', label: '📊 ড্যাশবোর্ড' },
  { id: 'approvals', label: '✅ অনুমোদন' },
  { id: 'users', label: '👥 ব্যবহারকারী' },
  { id: 'zones', label: '🗺️ জেলা' },
  { id: 'markets', label: '🏪 মার্কেট' },
  { id: 'products', label: '📦 পণ্যের ধরন' },
  { id: 'revenue', label: '💰 আয়' },
];

export default function AdminPanel() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState('overview');
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user?.is_admin) { navigate('/'); return; }
    getAdminStats().then((r) => setStats(r.data)).finally(() => setLoading(false));
  }, [user]);

  if (loading) return <LoadingPage text="অ্যাডমিন প্যানেল লোড হচ্ছে..." />;

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '220px 1fr', minHeight: 'calc(100vh - var(--nav-h))' }}>
      {/* Admin Sidebar */}
      <div style={{ background: '#1e2d3d', color: '#fff', padding: '16px 0' }}>
        <div style={{ padding: '14px 20px 18px', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
          <div style={{ fontWeight: 700, fontSize: 15 }}>⚙️ অ্যাডমিন প্যানেল</div>
          <div style={{ fontSize: 12, opacity: .65, marginTop: 3 }}>সুপার অ্যাডমিন</div>
        </div>
        {TABS.map((t) => (
          <button key={t.id} onClick={() => setTab(t.id)} style={{
            display: 'flex', alignItems: 'center', width: '100%', padding: '10px 20px',
            background: tab === t.id ? 'rgba(255,255,255,0.12)' : 'transparent',
            border: 'none', color: tab === t.id ? '#fff' : 'rgba(255,255,255,0.7)',
            fontFamily: 'inherit', fontSize: 13.5, cursor: 'pointer', textAlign: 'left',
            borderLeft: tab === t.id ? '3px solid var(--gold)' : '3px solid transparent',
            fontWeight: tab === t.id ? 600 : 400,
          }}>
            {t.label}
            {t.id === 'approvals' && stats?.pending_approvals > 0 && (
              <span style={{ marginLeft: 'auto', background: 'var(--red)', color: '#fff', fontSize: 11, fontWeight: 700, padding: '1px 6px', borderRadius: 10 }}>{stats.pending_approvals}</span>
            )}
          </button>
        ))}
      </div>

      {/* Admin Content */}
      <div style={{ padding: '28px', background: '#f0f2f5', overflowY: 'auto' }}>
        {tab === 'overview' && <AdminOverview stats={stats} />}
        {tab === 'approvals' && <ApprovalsTab onUpdate={() => getAdminStats().then((r) => setStats(r.data))} />}
        {tab === 'users' && <UsersTab />}
        {tab === 'zones' && <ZonesTab />}
        {tab === 'markets' && <MarketsTab />}
        {tab === 'products' && <ProductTypesTab />}
        {tab === 'revenue' && <RevenueTab />}
      </div>
    </div>
  );
}

// ─── OVERVIEW ───
function AdminOverview({ stats }) {
  if (!stats) return null;
  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>সার্বিক পরিসংখ্যান</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(155px,1fr))', gap: 14, marginBottom: 20 }}>
        <StatCard label="মোট ব্যবহারকারী" value={stats.total_users} icon="👥" />
        <StatCard label="অনুমোদন অপেক্ষমান" value={stats.pending_approvals} icon="⏳" color="var(--red)" />
        <StatCard label="সক্রিয় লিস্টিং" value={stats.active_listings} icon="📦" color="var(--gold-dark)" />
        <StatCard label="সক্রিয় চুক্তি" value={stats.active_contracts} icon="📋" color="var(--green-mid)" />
        <StatCard label="আজকের আয়" value={bdt(stats.today_revenue)} icon="💰" sub="১৳/হাজার ফি" />
        <StatCard label="মোট আয়" value={bdt(stats.total_revenue)} icon="📈" />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 14 }}>
        {[
          ['মোট জেলা', stats.total_zones, 'সক্রিয়: ' + stats.active_zones],
          ['মোট মার্কেট', stats.total_markets, ''],
          ['পণ্যের ধরন', stats.total_product_types, ''],
        ].map(([l, v, s]) => (
          <div key={l} className="card card-pad" style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 26, fontWeight: 700, color: 'var(--green-dark)', fontFamily: "'Baloo Da 2', cursive" }}>{v}</div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{l}</div>
            {s && <div style={{ fontSize: 11, color: 'var(--green)', marginTop: 3 }}>{s}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── APPROVALS ───
function ApprovalsTab({ onUpdate }) {
  const [pending, setPending] = useState([]);
  const [note, setNote] = useState({});

  useEffect(() => { getPendingUsers().then((r) => setPending(r.data)).catch(() => {}); }, []);

  const handle = async (id, status) => {
    try {
      await approveUser(id, { status, admin_note: note[id] });
      toast.success(status === 'approved' ? '✅ অ্যাকাউন্ট অনুমোদন দেওয়া হয়েছে।' : '❌ আবেদন বাতিল করা হয়েছে।');
      setPending((p) => p.filter((u) => u.id !== id));
      onUpdate();
    } catch (e) { toast.error(e?.response?.data?.detail || 'সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>অনুমোদন অপেক্ষমান ({pending.length})</h2>
      {pending.length === 0 ? <Empty icon="✅" title="কোনো অপেক্ষমান আবেদন নেই" /> : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {pending.map((u) => (
            <div key={u.id} className="card card-pad">
              <div className="flex justify-between items-center mb-12" style={{ flexWrap: 'wrap', gap: 8 }}>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 15 }}>{u.full_name}</div>
                  <div className="text-muted" style={{ fontSize: 13 }}>{u.mobile} {u.email && `| ${u.email}`}</div>
                </div>
                <span className={`chip ${u.user_type === 'seller' ? 'chip-green' : u.user_type === 'buyer' ? 'chip-blue' : 'chip-gold'}`}>
                  {u.user_type === 'seller' ? 'বিক্রেতা' : u.user_type === 'buyer' ? 'ক্রেতা' : 'উভয়'}
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 10, marginBottom: 14, fontSize: 13 }}>
                <div><span className="text-muted">NID: </span>{u.nid_number}</div>
                <div><span className="text-muted">ট্রেড লাইসেন্স: </span>{u.trade_license}</div>
                <div><span className="text-muted">ঠিকানা: </span>{u.business_address}</div>
              </div>
              <div className="form-group">
                <label>অ্যাডমিন মন্তব্য (ঐচ্ছিক)</label>
                <input type="text" placeholder="অনুমোদন/বাতিলের কারণ..." value={note[u.id] || ''} onChange={(e) => setNote((n) => ({ ...n, [u.id]: e.target.value }))} />
              </div>
              <div className="flex gap-8">
                <button className="btn btn-primary btn-sm" onClick={() => handle(u.id, 'approved')}>✅ অনুমোদন দিন</button>
                <button className="btn btn-danger btn-sm" onClick={() => handle(u.id, 'rejected')}>❌ বাতিল করুন</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── USERS ───
function UsersTab() {
  const [users, setUsers] = useState([]);
  useEffect(() => { getAllUsers().then((r) => setUsers(r.data)).catch(() => {}); }, []);

  const suspend = async (id) => {
    try { await suspendUser(id); toast.success('ব্যবহারকারী স্থগিত করা হয়েছে।'); setUsers((u) => u.map((x) => x.id === id ? { ...x, status: 'suspended' } : x)); }
    catch (e) { toast.error('সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>সকল ব্যবহারকারী ({users.length})</h2>
      <div className="card">
        <div className="table-wrap">
          <table><thead><tr><th>নাম</th><th>মোবাইল</th><th>ধরন</th><th>জেলা</th><th>অবস্থা</th><th>নিবন্ধন</th><th>পদক্ষেপ</th></tr></thead>
            <tbody>
              {users.length === 0 ? (
                <tr><td colSpan={7} style={{ textAlign: 'center', padding: 30 }}>লোড হচ্ছে...</td></tr>
              ) : users.map((u) => (
                <tr key={u.id}>
                  <td style={{ fontWeight: 600 }}>{u.full_name}</td>
                  <td>{u.mobile}</td>
                  <td>{u.user_type === 'seller' ? 'বিক্রেতা' : u.user_type === 'buyer' ? 'ক্রেতা' : 'উভয়'}</td>
                  <td>জেলা #{u.zone_id}</td>
                  <td><StatusChip status={u.status} /></td>
                  <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{new Date(u.created_at).toLocaleDateString('bn-BD')}</td>
                  <td>{u.status === 'approved' && <button className="btn btn-danger btn-sm" onClick={() => suspend(u.id)}>স্থগিত</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// ─── ZONES ───
function ZonesTab() {
  const [zones, setZones] = useState([]);
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState({ name: '', name_en: '' });
  const [err, setErr] = useState(null);

  useEffect(() => { getAdminZones().then((r) => setZones(r.data)).catch(() => {}); }, []);

  const create = async () => {
    setErr(null);
    try {
      const r = await createZone(form);
      setZones((z) => [...z, r.data]);
      setModal(false); setForm({ name: '', name_en: '' });
      toast.success('নতুন জেলা যোগ হয়েছে।');
    } catch (e) { setErr(e); }
  };

  const toggle = async (id, is_active) => {
    try {
      await updateZone(id, { is_active: !is_active });
      setZones((z) => z.map((x) => x.id === id ? { ...x, is_active: !is_active } : x));
      toast.success('জেলার অবস্থা পরিবর্তিত হয়েছে।');
    } catch { toast.error('সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <div className="flex justify-between items-center mb-20">
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>জেলা ব্যবস্থাপনা</h2>
        <button className="btn btn-primary btn-sm" onClick={() => setModal(true)}>+ নতুন জেলা</button>
      </div>
      <div className="card">
        <div className="table-wrap">
          <table><thead><tr><th>জেলার নাম</th><th>ইংরেজি নাম</th><th>অবস্থা</th><th>পদক্ষেপ</th></tr></thead>
            <tbody>{zones.map((z) => (
              <tr key={z.id}>
                <td style={{ fontWeight: 600 }}>{z.name}</td>
                <td>{z.name_en}</td>
                <td><StatusChip status={z.is_active ? 'approved' : 'suspended'} /></td>
                <td>
                  <button className={`btn btn-sm ${z.is_active ? 'btn-outline' : 'btn-primary'}`} onClick={() => toggle(z.id, z.is_active)}>
                    {z.is_active ? 'নিষ্ক্রিয়' : 'সক্রিয় করুন'}
                  </button>
                </td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </div>
      <Modal open={modal} onClose={() => setModal(false)} title="নতুন জেলা যোগ করুন" width={400}>
        <ErrorMsg error={err} />
        <div className="form-group"><label>বাংলা নাম *</label><input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} placeholder="ঢাকা" /></div>
        <div className="form-group"><label>ইংরেজি নাম *</label><input value={form.name_en} onChange={(e) => setForm((f) => ({ ...f, name_en: e.target.value }))} placeholder="Dhaka" /></div>
        <div className="flex gap-8">
          <button className="btn btn-primary" onClick={create} style={{ flex: 1 }}>যোগ করুন</button>
          <button className="btn btn-outline" onClick={() => setModal(false)}>বাতিল</button>
        </div>
      </Modal>
    </div>
  );
}

// ─── MARKETS ───
function MarketsTab() {
  const [markets, setMarkets] = useState([]);
  const [zones, setZones] = useState([]);
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState({ zone_id: '', name: '', name_en: '', icon: '🏪', description: '' });
  const [err, setErr] = useState(null);

  useEffect(() => {
    getAdminMarkets().then((r) => setMarkets(r.data)).catch(() => {});
    getAdminZones().then((r) => setZones(r.data)).catch(() => {});
  }, []);

  const create = async () => {
    setErr(null);
    try {
      const r = await createMarket({ ...form, zone_id: parseInt(form.zone_id) });
      setMarkets((m) => [...m, r.data]); setModal(false);
      toast.success('নতুন মার্কেট যোগ হয়েছে।');
    } catch (e) { setErr(e); }
  };

  const toggle = async (id) => {
    try {
      const r = await toggleMarket(id);
      setMarkets((m) => m.map((x) => x.id === id ? r.data : x));
      toast.success('মার্কেটের অবস্থা পরিবর্তিত হয়েছে।');
    } catch { toast.error('সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <div className="flex justify-between items-center mb-20">
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>মার্কেট ব্যবস্থাপনা</h2>
        <button className="btn btn-primary btn-sm" onClick={() => setModal(true)}>+ নতুন মার্কেট</button>
      </div>
      <div className="card">
        <div className="table-wrap">
          <table><thead><tr><th>মার্কেট</th><th>জেলা</th><th>অবস্থা</th><th>পদক্ষেপ</th></tr></thead>
            <tbody>{markets.map((m) => (
              <tr key={m.id}>
                <td style={{ fontWeight: 600 }}>{m.icon} {m.name}</td>
                <td>{m.zone?.name || `#${m.zone_id}`}</td>
                <td><StatusChip status={m.is_active ? 'approved' : 'suspended'} /></td>
                <td><button className={`btn btn-sm ${m.is_active ? 'btn-outline' : 'btn-primary'}`} onClick={() => toggle(m.id)}>{m.is_active ? 'নিষ্ক্রিয়' : 'সক্রিয় করুন'}</button></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </div>
      <Modal open={modal} onClose={() => setModal(false)} title="নতুন মার্কেট যোগ করুন" width={440}>
        <ErrorMsg error={err} />
        <div className="form-group"><label>জেলা *</label>
          <select value={form.zone_id} onChange={(e) => setForm((f) => ({ ...f, zone_id: e.target.value }))} required>
            <option value="">জেলা বেছে নিন</option>
            {zones.map((z) => <option key={z.id} value={z.id}>{z.name}</option>)}
          </select>
        </div>
        <div className="form-row">
          <div className="form-group"><label>বাংলা নাম *</label><input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} placeholder="কৃষি বাজার" /></div>
          <div className="form-group"><label>ইংরেজি নাম *</label><input value={form.name_en} onChange={(e) => setForm((f) => ({ ...f, name_en: e.target.value }))} placeholder="Agriculture Market" /></div>
        </div>
        <div className="form-row">
          <div className="form-group"><label>আইকন</label><input value={form.icon} onChange={(e) => setForm((f) => ({ ...f, icon: e.target.value }))} placeholder="🏪" /></div>
          <div className="form-group"><label>বিবরণ</label><input value={form.description} onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))} placeholder="ঐচ্ছিক..." /></div>
        </div>
        <div className="flex gap-8">
          <button className="btn btn-primary" onClick={create} style={{ flex: 1 }}>যোগ করুন</button>
          <button className="btn btn-outline" onClick={() => setModal(false)}>বাতিল</button>
        </div>
      </Modal>
    </div>
  );
}

// ─── PRODUCT TYPES ───
function ProductTypesTab() {
  const [pts, setPts] = useState([]);
  const [markets, setMarkets] = useState([]);
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState({ market_id: '', name: '', name_en: '', unit: 'কেজি', icon: '📦' });
  const [err, setErr] = useState(null);

  useEffect(() => {
    getAdminProductTypes().then((r) => setPts(r.data)).catch(() => {});
    getAdminMarkets().then((r) => setMarkets(r.data)).catch(() => {});
  }, []);

  const create = async () => {
    setErr(null);
    try {
      const r = await createProductType({ ...form, market_id: parseInt(form.market_id) });
      setPts((p) => [...p, r.data]); setModal(false);
      toast.success('নতুন পণ্যের ধরন যোগ হয়েছে।');
    } catch (e) { setErr(e); }
  };

  const toggle = async (id) => {
    try {
      const r = await toggleProductType(id);
      setPts((p) => p.map((x) => x.id === id ? r.data : x));
      toast.success('পণ্যের ধরনের অবস্থা পরিবর্তিত হয়েছে।');
    } catch { toast.error('সমস্যা হয়েছে'); }
  };

  return (
    <div className="fade-in">
      <div className="flex justify-between items-center mb-20">
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>পণ্যের ধরন ব্যবস্থাপনা</h2>
        <button className="btn btn-primary btn-sm" onClick={() => setModal(true)}>+ নতুন পণ্যের ধরন</button>
      </div>
      <div className="card">
        <div className="table-wrap">
          <table><thead><tr><th>পণ্য</th><th>মার্কেট</th><th>একক</th><th>অবস্থা</th><th>পদক্ষেপ</th></tr></thead>
            <tbody>{pts.map((p) => (
              <tr key={p.id}>
                <td style={{ fontWeight: 600 }}>{p.icon} {p.name}</td>
                <td>#{p.market_id}</td>
                <td>{p.unit}</td>
                <td><StatusChip status={p.is_active ? 'approved' : 'suspended'} /></td>
                <td><button className={`btn btn-sm ${p.is_active ? 'btn-outline' : 'btn-primary'}`} onClick={() => toggle(p.id)}>{p.is_active ? 'নিষ্ক্রিয়' : 'সক্রিয় করুন'}</button></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </div>
      <Modal open={modal} onClose={() => setModal(false)} title="নতুন পণ্যের ধরন" width={440}>
        <ErrorMsg error={err} />
        <div className="form-group"><label>মার্কেট *</label>
          <select value={form.market_id} onChange={(e) => setForm((f) => ({ ...f, market_id: e.target.value }))} required>
            <option value="">মার্কেট বেছে নিন</option>
            {markets.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        </div>
        <div className="form-row">
          <div className="form-group"><label>বাংলা নাম *</label><input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} placeholder="পেঁয়াজ" /></div>
          <div className="form-group"><label>ইংরেজি নাম *</label><input value={form.name_en} onChange={(e) => setForm((f) => ({ ...f, name_en: e.target.value }))} placeholder="Onion" /></div>
        </div>
        <div className="form-row">
          <div className="form-group"><label>একক *</label>
            <select value={form.unit} onChange={(e) => setForm((f) => ({ ...f, unit: e.target.value }))}>
              {['কেজি', 'টন', 'ব্যাগ', 'পিস', 'ট্রাক', 'লিটার', 'হাজার পিস'].map((u) => <option key={u} value={u}>{u}</option>)}
            </select>
          </div>
          <div className="form-group"><label>আইকন</label><input value={form.icon} onChange={(e) => setForm((f) => ({ ...f, icon: e.target.value }))} placeholder="📦" /></div>
        </div>
        <div className="flex gap-8">
          <button className="btn btn-primary" onClick={create} style={{ flex: 1 }}>যোগ করুন</button>
          <button className="btn btn-outline" onClick={() => setModal(false)}>বাতিল</button>
        </div>
      </Modal>
    </div>
  );
}

// ─── REVENUE ───
function RevenueTab() {
  const [data, setData] = useState(null);
  useEffect(() => { getRevenue().then((r) => setData(r.data)).catch(() => {}); }, []);
  if (!data) return <LoadingPage text="আয়ের তথ্য লোড হচ্ছে..." />;

  return (
    <div className="fade-in">
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 20 }}>আয়ের বিস্তারিত</h2>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14, marginBottom: 20 }}>
        <StatCard label="মোট আয়" value={bdt(data.total_revenue)} icon="💰" sub="প্রতি ১০০০৳ = ১৳ ফি" />
        <div className="card card-pad">
          <div className="alert alert-info" style={{ marginBottom: 0 }}>
            ✅ প্ল্যাটফর্ম শুধুমাত্র <strong>সফল ডেলিভারি</strong> থেকে আয় করে।
            বাতিল বা ডিফল্ট চুক্তিতে কোনো ফি নেই।
          </div>
        </div>
      </div>
      <div className="card">
        <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border)', fontWeight: 700 }}>সাম্প্রতিক ফি</div>
        <div className="table-wrap">
          <table><thead><tr><th>চুক্তি #</th><th>লেনদেন মূল্য</th><th>ফি</th><th>তারিখ</th></tr></thead>
            <tbody>
              {data.recent_fees.length === 0 ? (
                <tr><td colSpan={4} style={{ textAlign: 'center', padding: 30, color: 'var(--text-muted)' }}>কোনো ফি নেই</td></tr>
              ) : data.recent_fees.map((f) => (
                <tr key={f.id}>
                  <td>#{f.contract_id}</td>
                  <td>{bdt(f.transaction_value)}</td>
                  <td style={{ fontWeight: 700, color: 'var(--green)' }}>{bdt(f.amount)}</td>
                  <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{new Date(f.collected_at).toLocaleString('bn-BD')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
