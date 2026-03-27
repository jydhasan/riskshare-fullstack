import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { login, register, getZones, getMarkets } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { toast } from '../components/UI';
import { ErrorMsg } from '../components/UI';

// ─── LOGIN PAGE ───
export function LoginPage() {
  const [form, setForm] = useState({ mobile: '', password: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const { loginUser, user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => { if (user) navigate('/dashboard'); }, [user, navigate]);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true); setError(null);
    try {
      const res = await login(form.mobile, form.password);
      loginUser(res.data);
      toast.success('সফলভাবে লগইন হয়েছে!');
      navigate(res.data.is_admin ? '/admin' : '/dashboard');
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 'calc(100vh - var(--nav-h))', padding: 24, background: 'var(--bg)' }}>
      <div className="card card-pad-lg fade-in" style={{ maxWidth: 420, width: '100%' }}>
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <div style={{ fontSize: 40, marginBottom: 8 }}>⚖️</div>
          <h1 style={{ fontSize: 24 }}>লগইন করুন</h1>
          <p className="text-muted mt-8">আপনার অ্যাকাউন্টে প্রবেশ করুন</p>
        </div>

        <ErrorMsg error={error} />

        <form onSubmit={submit}>
          <div className="form-group">
            <label>মোবাইল নম্বর</label>
            <input type="tel" placeholder="01XXXXXXXXX" value={form.mobile} onChange={set('mobile')} required />
          </div>
          <div className="form-group">
            <label>পাসওয়ার্ড</label>
            <input type="password" placeholder="••••••••" value={form.password} onChange={set('password')} required />
          </div>
          <button type="submit" className="btn btn-primary btn-full btn-lg" disabled={loading}>
            {loading ? 'অপেক্ষা করুন...' : 'লগইন করুন →'}
          </button>
        </form>

        <p style={{ textAlign: 'center', marginTop: 20, fontSize: 13, color: 'var(--text-muted)' }}>
          অ্যাকাউন্ট নেই?{' '}
          <Link to="/register" style={{ color: 'var(--green)', fontWeight: 600 }}>নিবন্ধন করুন</Link>
        </p>

        {/* Demo credentials */}
        <div className="alert alert-info mt-16" style={{ fontSize: 12 }}>
          <div>
            <strong>টেস্ট অ্যাকাউন্ট:</strong><br />
            অ্যাডমিন: 01700000000 / admin123<br />
            বিক্রেতা: 01711111111 / test123<br />
            ক্রেতা: 01722222222 / test123
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── REGISTER PAGE ───
export function RegisterPage() {
  const [form, setForm] = useState({
    zone_id: '', market_id: '', full_name: '', mobile: '', email: '',
    password: '', confirm_password: '', user_type: '', nid_number: '',
    trade_license: '', tin_number: '', business_address: '',
  });
  const [zones, setZones] = useState([]);
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    getZones().then((r) => setZones(r.data)).catch(() => {});
  }, []);

  const set = (k) => (e) => {
    setForm((f) => ({ ...f, [k]: e.target.value }));
    if (k === 'zone_id') {
      setForm((f) => ({ ...f, zone_id: e.target.value, market_id: '' }));
      if (e.target.value) getMarkets(e.target.value).then((r) => setMarkets(r.data)).catch(() => {});
      else setMarkets([]);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (form.password !== form.confirm_password) {
      setError({ message: 'পাসওয়ার্ড মিলছে না' });
      return;
    }
    setLoading(true); setError(null);
    try {
      const payload = { ...form };
      delete payload.confirm_password;
      if (!payload.email) delete payload.email;
      if (!payload.tin_number) delete payload.tin_number;
      payload.zone_id = parseInt(payload.zone_id);
      payload.market_id = parseInt(payload.market_id);
      await register(payload);
      setSuccess(true);
      toast.success('আবেদন জমা হয়েছে!');
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 'calc(100vh - var(--nav-h))', padding: 24 }}>
        <div className="card card-pad-lg fade-in" style={{ maxWidth: 480, textAlign: 'center' }}>
          <div style={{ fontSize: 56, marginBottom: 16 }}>✅</div>
          <h2 style={{ fontSize: 24, marginBottom: 12 }}>আবেদন জমা হয়েছে!</h2>
          <p style={{ color: 'var(--text-muted)', lineHeight: 1.7, marginBottom: 24 }}>
            আপনার আবেদন পর্যালোচনা করা হচ্ছে।
            <strong> ৩ কার্যদিবসের মধ্যে</strong> SMS/ইমেইলে জানানো হবে।
          </p>
          <button className="btn btn-primary" onClick={() => navigate('/login')}>লগইন পেজে যান</button>
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: '40px 24px', maxWidth: 680, margin: '0 auto' }}>
      <div className="card card-pad-lg fade-in">
        <h2 style={{ fontSize: 24, marginBottom: 6 }}>ব্যবসায়ী নিবন্ধন</h2>
        <p className="text-muted mb-24">সকল তথ্য সঠিকভাবে পূরণ করুন। কাগজপত্র যাচাইয়ের পর অ্যাকাউন্ট সক্রিয় হবে।</p>

        <div className="alert alert-warn">
          ⏳ বর্তমানে শুধুমাত্র <strong>ঢাকা</strong> জেলায় সেবা চালু। অ্যাডমিন ৩ কার্যদিবসের মধ্যে অনুমোদন দেবেন।
        </div>

        <ErrorMsg error={error} />

        <form onSubmit={submit}>
          <div className="form-row">
            <div className="form-group">
              <label>জেলা *</label>
              <select value={form.zone_id} onChange={set('zone_id')} required>
                <option value="">জেলা বেছে নিন</option>
                {zones.map((z) => <option key={z.id} value={z.id}>{z.name}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>মার্কেট *</label>
              <select value={form.market_id} onChange={set('market_id')} required disabled={!form.zone_id}>
                <option value="">মার্কেট বেছে নিন</option>
                {markets.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            </div>
          </div>

          <div className="form-group">
            <label>অ্যাকাউন্টের ধরন *</label>
            <select value={form.user_type} onChange={set('user_type')} required>
              <option value="">ধরন বেছে নিন</option>
              <option value="seller">বিক্রেতা (Seller)</option>
              <option value="buyer">ক্রেতা (Buyer)</option>
              <option value="both">ক্রেতা ও বিক্রেতা উভয়</option>
            </select>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>পূর্ণ নাম *</label>
              <input type="text" placeholder="মোহাম্মদ রফিকুল ইসলাম" value={form.full_name} onChange={set('full_name')} required />
            </div>
            <div className="form-group">
              <label>মোবাইল নম্বর *</label>
              <input type="tel" placeholder="01XXXXXXXXX" value={form.mobile} onChange={set('mobile')} required />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>NID নম্বর *</label>
              <input type="text" placeholder="১৯XXXXXXXXXXXXXXXX" value={form.nid_number} onChange={set('nid_number')} required />
            </div>
            <div className="form-group">
              <label>ট্রেড লাইসেন্স নম্বর *</label>
              <input type="text" placeholder="TL-XXXX-DHAKA-XXXXX" value={form.trade_license} onChange={set('trade_license')} required />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>ইমেইল</label>
              <input type="email" placeholder="name@example.com" value={form.email} onChange={set('email')} />
            </div>
            <div className="form-group">
              <label>TIN নম্বর</label>
              <input type="text" placeholder="TIN-XXXXXXXXX" value={form.tin_number} onChange={set('tin_number')} />
            </div>
          </div>

          <div className="form-group">
            <label>ব্যবসার ঠিকানা *</label>
            <input type="text" placeholder="মহল্লা, থানা, জেলা" value={form.business_address} onChange={set('business_address')} required />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>পাসওয়ার্ড *</label>
              <input type="password" placeholder="কমপক্ষে ৬ অক্ষর" value={form.password} onChange={set('password')} required minLength={6} />
            </div>
            <div className="form-group">
              <label>পাসওয়ার্ড নিশ্চিত করুন *</label>
              <input type="password" placeholder="আবার লিখুন" value={form.confirm_password} onChange={set('confirm_password')} required />
              {form.confirm_password && form.password !== form.confirm_password &&
                <div className="form-note error">পাসওয়ার্ড মিলছে না</div>}
            </div>
          </div>

          <button type="submit" className="btn btn-primary btn-full btn-lg" disabled={loading} style={{ marginTop: 8 }}>
            {loading ? 'জমা হচ্ছে...' : '📋 আবেদন জমা দিন'}
          </button>

          <p style={{ textAlign: 'center', marginTop: 16, fontSize: 13, color: 'var(--text-muted)' }}>
            ইতিমধ্যে অ্যাকাউন্ট আছে? <Link to="/login" style={{ color: 'var(--green)', fontWeight: 600 }}>লগইন করুন</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
