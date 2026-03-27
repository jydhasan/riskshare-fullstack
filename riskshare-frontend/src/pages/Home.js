import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Home() {
  const { user } = useAuth();

  return (
    <div>
      {/* HERO */}
      <div style={{
        background: 'linear-gradient(135deg, var(--green-dark) 0%, var(--green-mid) 60%, #1a5c30 100%)',
        color: '#fff', padding: '80px 24px 70px', textAlign: 'center', position: 'relative', overflow: 'hidden',
      }}>
        {/* Pattern bg */}
        <div style={{ position: 'absolute', inset: 0, opacity: .05, backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='%23ffffff'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/svg%3E")` }} />

        <div style={{ position: 'relative', maxWidth: 680, margin: '0 auto' }}>
          <div style={{ display: 'inline-block', background: 'rgba(255,255,255,0.12)', border: '1px solid rgba(255,255,255,0.2)', padding: '5px 18px', borderRadius: 20, fontSize: 13, marginBottom: 20 }}>
            🇧🇩 বাংলাদেশের প্রথম ব্যবসায়িক ঝুঁকি শেয়ারিং প্ল্যাটফর্ম
          </div>
          <h1 style={{ fontSize: 'clamp(28px,5vw,52px)', fontWeight: 800, lineHeight: 1.15, marginBottom: 18 }}>
            বাজারের ঝুঁকি <span style={{ color: 'var(--gold)' }}>ভাগ করুন</span>,<br />ব্যবসা নিরাপদ রাখুন
          </h1>
          <p style={{ fontSize: 17, opacity: .88, maxWidth: 540, margin: '0 auto 36px', lineHeight: 1.75 }}>
            ক্রেতা ও বিক্রেতা উভয়ই ১% জামানত দিয়ে ভবিষ্যৎ মূল্য নিশ্চিত করুন।
            বাজার উঠলে বিক্রেতা সুরক্ষিত, নামলে ক্রেতা সুরক্ষিত।
          </p>
          <div className="flex gap-12 justify-center" style={{ flexWrap: 'wrap' }}>
            {user ? (
              <Link to="/dashboard" className="btn btn-gold btn-lg">📊 আমার ড্যাশবোর্ড</Link>
            ) : (
              <>
                <Link to="/register" className="btn btn-gold btn-lg">🚀 বিক্রেতা হিসেবে শুরু করুন</Link>
                <Link to="/market" className="btn btn-lg" style={{ background: 'rgba(255,255,255,0.12)', color: '#fff', border: '1.5px solid rgba(255,255,255,0.3)' }}>📊 মার্কেট দেখুন</Link>
              </>
            )}
          </div>
        </div>
      </div>

      {/* STATS */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5,1fr)', background: '#fff', borderTop: '3px solid var(--gold)' }}>
        {[
          ['১', 'সক্রিয় জেলা'],
          ['৩', 'মার্কেট'],
          ['১৫', 'পণ্যের ধরন'],
          ['১%', 'জামানত হার'],
          ['১৳/হাজার', 'প্ল্যাটফর্ম ফি'],
        ].map(([n, l], i) => (
          <div key={i} style={{ padding: '20px 12px', textAlign: 'center', borderRight: i < 4 ? '1px solid var(--border)' : 'none' }}>
            <div style={{ fontSize: 24, fontWeight: 800, color: 'var(--green)', fontFamily: "'Baloo Da 2', cursive" }}>{n}</div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 3 }}>{l}</div>
          </div>
        ))}
      </div>

      {/* HOW IT WORKS */}
      <div style={{ maxWidth: 1060, margin: '0 auto', padding: '56px 24px' }}>
        <h2 style={{ textAlign: 'center', fontSize: 28, marginBottom: 8 }}>কিভাবে কাজ করে?</h2>
        <p style={{ textAlign: 'center', color: 'var(--text-muted)', marginBottom: 36 }}>মাত্র ৪টি ধাপে ঝুঁকি শেয়ার করুন</p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(220px,1fr))', gap: 20 }}>
          {[
            ['1', 'অ্যাকাউন্ট নিবন্ধন', 'ব্যবসায়িক কাগজপত্র দিয়ে নিবন্ধন করুন। ৩ কার্যদিবসে অ্যাডমিন অনুমোদন দেবেন।'],
            ['2', 'পণ্য পোস্ট ও জামানত', 'পণ্যের বিবরণ ও দাম দিন। মূল্যের ১% জামানত ওয়ালেট থেকে কাটবে।'],
            ['3', 'বিড ও আলোচনা', 'ক্রেতা দাম নিয়ে বিড করবেন। তারও ১% জামানত লক হবে।'],
            ['4', 'ডেলিভারি ও নিষ্পত্তি', 'সময়মতো ডেলিভারিতে জামানত ফেরত। ব্যর্থতায় জামানত অপর পক্ষের।'],
          ].map(([n, t, d]) => (
            <div key={n} className="card card-pad fade-in" style={{ borderTop: '3px solid var(--green)' }}>
              <div style={{ width: 38, height: 38, background: 'var(--green)', color: '#fff', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: 16, marginBottom: 14, fontFamily: "'Baloo Da 2', cursive" }}>{n}</div>
              <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 8 }}>{t}</h3>
              <p style={{ fontSize: 13.5, color: 'var(--text-muted)', lineHeight: 1.65 }}>{d}</p>
            </div>
          ))}
        </div>
      </div>

      {/* RISK EXPLAIN */}
      <div style={{ background: '#fff', borderTop: '1px solid var(--border)', borderBottom: '1px solid var(--border)', padding: '48px 24px' }}>
        <div style={{ maxWidth: 900, margin: '0 auto' }}>
          <h2 style={{ textAlign: 'center', fontSize: 26, marginBottom: 32 }}>ঝুঁকি ভাগাভাগির কৌশল</h2>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
            <div style={{ background: 'var(--red-light)', borderRadius: 12, padding: 24, borderLeft: '4px solid var(--red)' }}>
              <div style={{ fontSize: 22, marginBottom: 10 }}>📈 বাজার বেড়ে গেলে</div>
              <p style={{ fontSize: 14, lineHeight: 1.7, color: '#5a1010' }}>
                বিক্রেতা চুক্তি ভাঙলে <strong>বিক্রেতার জামানত</strong> ক্রেতার কাছে যাবে।
                বিক্রেতা বেশি দামে বিক্রি করতে পারবেন — কিন্তু জামানত হারাবেন।
              </p>
            </div>
            <div style={{ background: 'var(--green-light)', borderRadius: 12, padding: 24, borderLeft: '4px solid var(--green)' }}>
              <div style={{ fontSize: 22, marginBottom: 10 }}>📉 বাজার কমে গেলে</div>
              <p style={{ fontSize: 14, lineHeight: 1.7, color: '#1a3c1a' }}>
                ক্রেতা পণ্য না নিলে <strong>ক্রেতার জামানত</strong> বিক্রেতার কাছে যাবে।
                ক্রেতা কম দামে অন্যত্র কিনতে পারবেন — কিন্তু জামানত হারাবেন।
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* CTA */}
      {!user && (
        <div style={{ textAlign: 'center', padding: '60px 24px' }}>
          <h2 style={{ fontSize: 26, marginBottom: 12 }}>আজই শুরু করুন</h2>
          <p style={{ color: 'var(--text-muted)', marginBottom: 24 }}>বর্তমানে ঢাকা জেলায় সেবা চালু। শীঘ্রই সারা বাংলাদেশে।</p>
          <Link to="/register" className="btn btn-primary btn-lg">বিনামূল্যে নিবন্ধন করুন →</Link>
        </div>
      )}
    </div>
  );
}
