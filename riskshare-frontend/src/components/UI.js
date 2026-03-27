import React, { useState, useEffect, useCallback } from 'react';

// ─── TOAST SYSTEM ───
let toastFn = null;
export const toast = {
  success: (msg) => toastFn?.('success', msg),
  error: (msg) => toastFn?.('error', msg),
  warn: (msg) => toastFn?.('warn', msg),
  info: (msg) => toastFn?.('info', msg),
};

export function ToastContainer() {
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    toastFn = (type, message) => {
      const id = Date.now();
      setToasts((t) => [...t, { id, type, message }]);
      setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3500);
    };
    return () => { toastFn = null; };
  }, []);

  return (
    <div className="toast-container">
      {toasts.map((t) => (
        <div key={t.id} className={`toast ${t.type}`}>
          {t.type === 'success' && '✅ '}
          {t.type === 'error' && '❌ '}
          {t.type === 'warn' && '⚠️ '}
          {t.message}
        </div>
      ))}
    </div>
  );
}

// ─── SPINNER ───
export function Spinner({ size = 40 }) {
  return (
    <div style={{ width: size, height: size, border: '3px solid var(--border)', borderTopColor: 'var(--green)', borderRadius: '50%', animation: 'spin 0.7s linear infinite', margin: '40px auto' }} />
  );
}

// ─── LOADING PAGE ───
export function LoadingPage({ text = 'লোড হচ্ছে...' }) {
  return (
    <div className="loading-page">
      <Spinner />
      <span>{text}</span>
    </div>
  );
}

// ─── MODAL ───
export function Modal({ open, onClose, title, children, width = 520 }) {
  useEffect(() => {
    if (open) document.body.style.overflow = 'hidden';
    else document.body.style.overflow = '';
    return () => { document.body.style.overflow = ''; };
  }, [open]);

  if (!open) return null;
  return (
    <div className="modal-overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" style={{ maxWidth: width }}>
        <div className="modal-header">
          <div className="modal-title">{title}</div>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

// ─── CONFIRM DIALOG ───
export function Confirm({ open, onClose, onConfirm, title, message, danger }) {
  return (
    <Modal open={open} onClose={onClose} title={title || 'নিশ্চিত করুন'} width={400}>
      <p style={{ color: 'var(--text-muted)', marginBottom: 24 }}>{message}</p>
      <div className="flex gap-8 justify-center">
        <button className="btn btn-outline" onClick={onClose}>বাতিল</button>
        <button className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`} onClick={() => { onConfirm(); onClose(); }}>
          নিশ্চিত
        </button>
      </div>
    </Modal>
  );
}

// ─── EMPTY STATE ───
export function Empty({ icon = '📭', title = 'কিছু নেই', subtitle, action }) {
  return (
    <div className="empty fade-in">
      <div className="empty-icon">{icon}</div>
      <h3>{title}</h3>
      {subtitle && <p style={{ marginTop: 6 }}>{subtitle}</p>}
      {action && <div style={{ marginTop: 20 }}>{action}</div>}
    </div>
  );
}

// ─── PAGE HEADER ───
export function PageHeader({ title, subtitle, action }) {
  return (
    <div className="flex justify-between items-center mb-24" style={{ flexWrap: 'wrap', gap: 12 }}>
      <div>
        <h2 style={{ fontSize: 22, fontWeight: 700 }}>{title}</h2>
        {subtitle && <p className="text-muted mt-8">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

// ─── STAT CARD ───
export function StatCard({ label, value, color = 'var(--green)', icon, sub }) {
  return (
    <div className="card card-pad" style={{ textAlign: 'center' }}>
      {icon && <div style={{ fontSize: 28, marginBottom: 8 }}>{icon}</div>}
      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.5px' }}>{label}</div>
      <div style={{ fontSize: 26, fontWeight: 700, color, fontFamily: "'Baloo Da 2', cursive" }}>{value}</div>
      {sub && <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

// ─── ERROR MESSAGE ───
export function ErrorMsg({ error }) {
  if (!error) return null;
  const msg = error?.response?.data?.detail || error?.message || 'একটি সমস্যা হয়েছে';
  return <div className="alert alert-danger">⚠️ {msg}</div>;
}

// ─── BDT FORMAT ───
export const bdt = (n) =>
  '৳ ' + Number(n || 0).toLocaleString('en-BD', { minimumFractionDigits: 0, maximumFractionDigits: 0 });

// ─── STATUS CHIP ───
const statusMap = {
  active: ['chip-green', 'সক্রিয়'],
  bid_locked: ['chip-gold', 'বিড লক'],
  completed: ['chip-blue', 'সম্পন্ন'],
  expired: ['chip-grey', 'মেয়াদোত্তীর্ণ'],
  cancelled: ['chip-red', 'বাতিল'],
  pending: ['chip-gold', 'অপেক্ষমান'],
  accepted: ['chip-green', 'গৃহীত'],
  rejected: ['chip-red', 'প্রত্যাখ্যাত'],
  countered: ['chip-blue', 'পাল্টা অফার'],
  approved: ['chip-green', 'অনুমোদিত'],
  suspended: ['chip-red', 'স্থগিত'],
  delivered: ['chip-green', 'ডেলিভারি সম্পন্ন'],
  seller_default: ['chip-red', 'বিক্রেতা ডিফল্ট'],
  buyer_default: ['chip-red', 'ক্রেতা ডিফল্ট'],
};

export function StatusChip({ status }) {
  const [cls, label] = statusMap[status] || ['chip-grey', status];
  return <span className={`chip ${cls}`}>{label}</span>;
}
