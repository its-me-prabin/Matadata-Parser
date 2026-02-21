import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { listJobs, uploadJob } from '../api/client';

const STATUS_COLORS = {
  pending:    { bg: '#fef3c7', color: '#92400e', label: 'Pending' },
  processing: { bg: '#dbeafe', color: '#1e40af', label: 'Processing' },
  completed:  { bg: '#d1fae5', color: '#065f46', label: 'Completed' },
  failed:     { bg: '#fee2e2', color: '#991b1b', label: 'Failed' },
};

const BATCH_OPTIONS = [
  { value: '50',  label: 'First 50 pages' },
  { value: '100', label: 'First 100 pages' },
  { value: '200', label: 'First 200 pages' },
  { value: '500', label: 'First 500 pages' },
  { value: 'all', label: 'All pages at once' },
];

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [error, setError] = useState('');
  const [batchSize, setBatchSize] = useState('100');
  const [showBatchPicker, setShowBatchPicker] = useState(false);
  const [pendingFile, setPendingFile] = useState(null);
  const fileRef = useRef();

  const fetchJobs = () => {
    listJobs()
      .then((res) => setJobs(res.data.results || res.data))
      .catch(() => setError('Failed to load jobs'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchJobs();
    const interval = setInterval(fetchJobs, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleFilePicked = (file) => {
    if (!file || !file.name.endsWith('.pdf')) {
      setError('Please select a PDF file.');
      return;
    }
    setError('');
    setPendingFile(file);
    setShowBatchPicker(true);
  };

  const handleStartUpload = async () => {
    setShowBatchPicker(false);
    setUploading(true);
    setUploadPct(0);
    try {
      const fd = new FormData();
      fd.append('file', pendingFile);
      fd.append('batch_size', batchSize);
      const res = await uploadJob(pendingFile, setUploadPct, batchSize);
      navigate(`/jobs/${res.data.id}`);
    } catch (err) {
      setError(err.response?.data?.file?.[0] || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
      setUploadPct(0);
      setPendingFile(null);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (file) handleFilePicked(file);
  };

  const fmt = (d) => d ? new Date(d).toLocaleDateString('en-GB', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  }) : '—';

  return (
    <div style={s.page}>
      <nav style={s.nav}>
        <div style={s.navLeft}>
          <span style={s.navLogo}>📄</span>
          <span style={s.navTitle}>PDF Card Extractor</span>
        </div>
        <div style={s.navRight}>
          <span style={s.navUser}>👤 {user?.username}</span>
          <button style={s.logoutBtn} onClick={logout}>Sign Out</button>
        </div>
      </nav>

      <div style={s.container}>
        <h2 style={s.heading}>Processing Jobs</h2>

        {/* ── Batch Picker Modal ── */}
        {showBatchPicker && (
          <div style={s.modalOverlay}>
            <div style={s.modal}>
              <h3 style={s.modalTitle}>📄 Upload Settings</h3>
              <p style={s.modalFile}>File: <strong>{pendingFile?.name}</strong></p>
              <p style={s.modalFile}>Size: <strong>{pendingFile ? (pendingFile.size / 1024 / 1024).toFixed(1) + ' MB' : ''}</strong></p>

              <div style={s.modalSection}>
                <label style={s.modalLabel}>How many pages to process now?</label>
                <p style={s.modalHint}>Large PDFs can be processed in batches. You can continue from where it left off.</p>
                <div style={s.batchGrid}>
                  {BATCH_OPTIONS.map(opt => (
                    <button
                      key={opt.value}
                      style={batchSize === opt.value ? s.batchOptActive : s.batchOpt}
                      onClick={() => setBatchSize(opt.value)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div style={s.modalActions}>
                <button style={s.cancelBtn} onClick={() => { setShowBatchPicker(false); setPendingFile(null); }}>
                  Cancel
                </button>
                <button style={s.startBtn} onClick={handleStartUpload}>
                  ▶ Start Processing
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ── Upload Zone ── */}
        <div
          style={uploading ? s.dropzoneActive : s.dropzone}
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
          onClick={() => !uploading && fileRef.current.click()}
        >
          <input
            ref={fileRef}
            type="file"
            accept=".pdf"
            style={{ display: 'none' }}
            onChange={(e) => handleFilePicked(e.target.files[0])}
          />
          {uploading ? (
            <div>
              <div style={s.uploadingText}>Uploading... {uploadPct}%</div>
              <div style={s.progressBar}>
                <div style={{ ...s.progressFill, width: `${uploadPct}%` }} />
              </div>
            </div>
          ) : (
            <div>
              <div style={s.dropIcon}>⬆️</div>
              <div style={s.dropText}>Drop a PDF here or click to upload</div>
              <div style={s.dropHint}>You can choose how many pages to process per batch</div>
            </div>
          )}
        </div>

        {error && <div style={s.error}>{error}</div>}

        {/* ── Jobs Table ── */}
        {loading ? (
          <div style={s.loadingText}>Loading jobs...</div>
        ) : jobs.length === 0 ? (
          <div style={s.empty}>No jobs yet. Upload a PDF to get started.</div>
        ) : (
          <div style={s.tableWrap}>
            <table style={s.table}>
              <thead>
                <tr>
                  {['File', 'Status', 'Pages Processed', 'Cards', 'Progress', 'Created', ''].map(h => (
                    <th key={h} style={s.th}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {jobs.map(job => {
                  const sc = STATUS_COLORS[job.status] || STATUS_COLORS.pending;
                  const pct = job.progress_pct || 0;
                  const pageRange = job.batch_page_to
                    ? `${job.batch_page_from}–${job.batch_page_to} of ${job.total_pages || '?'}`
                    : job.total_pages ? `All ${job.total_pages}` : '—';
                  const morePages = job.has_more_pages && job.status === 'completed';
                  return (
                    <tr key={job.id} style={s.tr}>
                      <td style={s.td}>
                        <div style={s.filename}>{job.document?.original_filename || '—'}</div>
                        <div style={s.filesize}>{job.document?.file_size_mb} MB</div>
                      </td>
                      <td style={s.td}>
                        <span style={{ ...s.badge, background: sc.bg, color: sc.color }}>
                          {sc.label}
                          {morePages && ' ✓'}
                        </span>
                        {morePages && (
                          <div style={s.morePages}>More pages available</div>
                        )}
                      </td>
                      <td style={s.td}>{pageRange}</td>
                      <td style={s.td}>
                        <div>{job.processed_cards} extracted</div>
                        {job.failed_cards > 0 && <div style={{ color: '#dc2626' }}>{job.failed_cards} failed</div>}
                      </td>
                      <td style={s.td}>
                        <div style={s.miniBarBg}>
                          <div style={{ ...s.miniBarFill, width: `${pct}%` }} />
                        </div>
                        <span style={s.pctLabel}>{pct}%</span>
                      </td>
                      <td style={s.td}>{fmt(job.created_at)}</td>
                      <td style={s.td}>
                        <button style={s.viewBtn} onClick={() => navigate(`/jobs/${job.id}`)}>View →</button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

const s = {
  page:        { minHeight: '100vh', background: '#f3f4f6', fontFamily: 'system-ui, sans-serif' },
  nav:         { background: '#1e3a5f', color: '#fff', padding: '0 24px', height: 56, display: 'flex', alignItems: 'center', justifyContent: 'space-between' },
  navLeft:     { display: 'flex', alignItems: 'center', gap: 10 },
  navLogo:     { fontSize: 22 },
  navTitle:    { fontWeight: 700, fontSize: 17 },
  navRight:    { display: 'flex', alignItems: 'center', gap: 16 },
  navUser:     { fontSize: 14, opacity: 0.85 },
  logoutBtn:   { padding: '6px 14px', background: 'rgba(255,255,255,0.15)', border: '1px solid rgba(255,255,255,0.3)', borderRadius: 6, color: '#fff', cursor: 'pointer', fontSize: 13 },
  container:   { maxWidth: 1100, margin: '0 auto', padding: '28px 20px' },
  heading:     { margin: '0 0 20px', fontSize: 22, fontWeight: 700, color: '#111' },

  // Modal
  modalOverlay:{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 },
  modal:       { background: '#fff', borderRadius: 12, padding: 32, width: 480, boxShadow: '0 20px 60px rgba(0,0,0,0.3)' },
  modalTitle:  { margin: '0 0 12px', fontSize: 20, fontWeight: 700 },
  modalFile:   { margin: '4px 0', fontSize: 14, color: '#374151' },
  modalSection:{ marginTop: 20 },
  modalLabel:  { fontWeight: 600, fontSize: 15, display: 'block', marginBottom: 6 },
  modalHint:   { fontSize: 13, color: '#6b7280', marginBottom: 12 },
  batchGrid:   { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 },
  batchOpt:    { padding: '10px 12px', border: '2px solid #e5e7eb', borderRadius: 8, background: '#fff', cursor: 'pointer', fontSize: 14, textAlign: 'left' },
  batchOptActive: { padding: '10px 12px', border: '2px solid #1e3a5f', borderRadius: 8, background: '#eff6ff', cursor: 'pointer', fontSize: 14, textAlign: 'left', fontWeight: 600, color: '#1e3a5f' },
  modalActions:{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 24 },
  cancelBtn:   { padding: '10px 20px', border: '1px solid #d1d5db', borderRadius: 8, background: '#fff', cursor: 'pointer', fontSize: 14 },
  startBtn:    { padding: '10px 24px', border: 'none', borderRadius: 8, background: '#1e3a5f', color: '#fff', cursor: 'pointer', fontSize: 14, fontWeight: 600 },

  // Upload zone
  dropzone:    { border: '2px dashed #d1d5db', borderRadius: 12, padding: '36px 20px', textAlign: 'center', cursor: 'pointer', background: '#fff', marginBottom: 16, transition: 'border-color 0.2s' },
  dropzoneActive:{ border: '2px dashed #3b82f6', borderRadius: 12, padding: '36px 20px', textAlign: 'center', background: '#eff6ff', marginBottom: 16 },
  dropIcon:    { fontSize: 36, marginBottom: 8 },
  dropText:    { fontWeight: 600, fontSize: 16, color: '#374151' },
  dropHint:    { fontSize: 13, color: '#6b7280', marginTop: 4 },
  uploadingText:{ fontWeight: 600, marginBottom: 10, color: '#1e40af' },
  progressBar: { height: 8, background: '#e5e7eb', borderRadius: 4, overflow: 'hidden', width: 300, margin: '0 auto' },
  progressFill:{ height: '100%', background: '#3b82f6', borderRadius: 4, transition: 'width 0.3s' },
  error:       { background: '#fee2e2', color: '#991b1b', padding: '10px 14px', borderRadius: 8, marginBottom: 16, fontSize: 14 },

  // Table
  tableWrap:   { background: '#fff', borderRadius: 12, boxShadow: '0 1px 3px rgba(0,0,0,0.07)', overflow: 'hidden' },
  table:       { width: '100%', borderCollapse: 'collapse' },
  th:          { padding: '12px 16px', textAlign: 'left', fontSize: 12, fontWeight: 600, color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.05em', background: '#f9fafb', borderBottom: '1px solid #e5e7eb' },
  tr:          { borderBottom: '1px solid #f3f4f6' },
  td:          { padding: '12px 16px', fontSize: 14, color: '#374151', verticalAlign: 'middle' },
  filename:    { fontWeight: 600, color: '#111', maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  filesize:    { fontSize: 12, color: '#9ca3af', marginTop: 2 },
  badge:       { display: 'inline-block', padding: '3px 10px', borderRadius: 20, fontSize: 12, fontWeight: 600 },
  morePages:   { fontSize: 11, color: '#1e40af', marginTop: 3 },
  miniBarBg:   { height: 6, background: '#e5e7eb', borderRadius: 3, overflow: 'hidden', width: 80, display: 'inline-block', verticalAlign: 'middle', marginRight: 6 },
  miniBarFill: { height: '100%', background: '#10b981', borderRadius: 3 },
  pctLabel:    { fontSize: 12, color: '#6b7280' },
  viewBtn:     { padding: '6px 14px', background: '#1e3a5f', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontSize: 13 },
  loadingText: { padding: 40, textAlign: 'center', color: '#6b7280' },
  empty:       { padding: 40, textAlign: 'center', color: '#9ca3af', fontSize: 15 },
};
