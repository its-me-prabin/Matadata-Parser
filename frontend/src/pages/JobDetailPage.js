import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getJobDetail, getJobStatus, getJobRecords, exportRecords, cancelJob, continueJob } from '../api/client';

const STATUS_CFG = {
  pending:    { color: '#92400e', bg: '#fef3c7', label: 'Pending' },
  processing: { color: '#1e40af', bg: '#dbeafe', label: 'Processing...' },
  completed:  { color: '#065f46', bg: '#d1fae5', label: 'Completed' },
  failed:     { color: '#991b1b', bg: '#fee2e2', label: 'Failed' },
};

const VALID_CFG = {
  pending:   { color: '#374151', bg: '#f3f4f6' },
  valid:     { color: '#065f46', bg: '#d1fae5' },
  flagged:   { color: '#92400e', bg: '#fef3c7' },
  approved:  { color: '#1e40af', bg: '#dbeafe' },
  rejected:  { color: '#991b1b', bg: '#fee2e2' },
};

const FILTERS = [
  { key: '', label: 'All' },
  { key: 'valid', label: '✓ Valid' },
  { key: 'flagged', label: '⚠ Flagged' },
  { key: 'approved', label: '✅ Approved' },
  { key: 'rejected', label: '❌ Rejected' },
];

export default function JobDetailPage() {
  const { jobId } = useParams();
  const navigate = useNavigate();

  const [job, setJob] = useState(null);
  const [records, setRecords] = useState([]);
  const [totalRecords, setTotalRecords] = useState(0);
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState('');
  const [search, setSearch] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [continuing, setContinuing] = useState(false);
  const [continueBatch, setContinueBatch] = useState('100');
  const [showContinuePicker, setShowContinuePicker] = useState(false);

  const handleCancel = async () => {
    if (!window.confirm('Stop processing this job?')) return;
    setCancelling(true);
    try {
      await cancelJob(jobId);
      alert('Stop signal sent.');
    } catch (e) {
      alert('Could not stop: ' + (e.response?.data?.error || e.message));
    } finally {
      setCancelling(false);
    }
  };

  const handleContinue = async () => {
    setContinuing(true);
    setShowContinuePicker(false);
    try {
      const res = await continueJob(jobId, continueBatch);
      alert(res.data.message);
      const detail = await getJobDetail(jobId);
      setJob(detail.data);
    } catch (e) {
      alert('Could not continue: ' + (e.response?.data?.error || e.message));
    } finally {
      setContinuing(false);
    }
  };

  // ── Fetch job status (live polling while processing) ──────
  useEffect(() => {
    const fetchStatus = () => {
      getJobStatus(jobId)
        .then((res) => setJob((prev) => ({ ...prev, ...res.data })))
        .catch(console.error);
    };

    getJobDetail(jobId)
      .then((res) => { setJob(res.data); setLoading(false); })
      .catch(() => navigate('/'));

    const interval = setInterval(() => {
      fetchStatus();
    }, 3000);

    return () => clearInterval(interval);
  }, [jobId, navigate]);

  // ── Fetch records ─────────────────────────────────────────
  const fetchRecords = useCallback(() => {
    const params = { page, page_size: 50 };
    if (filter) params.validation_status = filter;
    if (search) params.search = search;

    getJobRecords(jobId, params)
      .then((res) => {
        setRecords(res.data.results || res.data);
        setTotalRecords(res.data.count || (res.data.results || res.data).length);
      })
      .catch(console.error);
  }, [jobId, page, filter, search]);

  useEffect(() => {
    fetchRecords();
    const interval = setInterval(fetchRecords, 5000);
    return () => clearInterval(interval);
  }, [fetchRecords]);

  const handleExport = async (fmt) => {
    setExporting(true);
    try {
      await exportRecords(jobId, fmt, filter ? { validation_status: filter } : {});
    } catch (e) {
      alert('Export failed. Please try again.');
    } finally {
      setExporting(false);
    }
  };

  const confColor = (c) => {
    if (c >= 0.8) return '#065f46';
    if (c >= 0.6) return '#92400e';
    return '#991b1b';
  };

  if (loading) return <div style={s.loading}>Loading job...</div>;
  if (!job) return null;

  const sc = STATUS_CFG[job.status] || STATUS_CFG.pending;
  const totalProcessed = (job.processed_cards || 0) + (job.failed_cards || 0);
  const pct = job.total_cards > 0 ? Math.round(totalProcessed / job.total_cards * 100) : 0;

  return (
    <div style={s.page}>
      {/* ── Header ── */}
      <div style={s.topBar}>
        <button style={s.backBtn} onClick={() => navigate('/')}>← Dashboard</button>
        <h2 style={s.title}>Job: <code style={s.code}>{String(job.id).slice(0, 8)}…</code></h2>
        <span style={{ ...s.statusBadge, background: sc.bg, color: sc.color }}>{sc.label}</span>
      </div>

      <div style={s.container}>
        {/* ── Stats Row ── */}
        <div style={s.statsRow}>
          {[
            { label: 'File', value: job.document?.original_filename || '—' },
            { label: 'Pages', value: job.total_pages || '—' },
            { label: 'Total Cards', value: job.total_cards || '—' },
            { label: 'Processed', value: job.processed_cards || 0 },
            { label: 'Failed', value: job.failed_cards || 0 },
            { label: 'File Size', value: job.document ? `${job.document.file_size_mb} MB` : '—' },
          ].map(({ label, value }) => (
            <div key={label} style={s.stat}>
              <div style={s.statLabel}>{label}</div>
              <div style={s.statValue}>{value}</div>
            </div>
          ))}
        </div>

        {/* ── Header Info Panel ── */}
        {(job.header_district || job.header_municipality) && (
          <div style={s.headerPanel}>
            <div style={s.headerTitle}>📍 Location Info (from PDF header)</div>
            <div style={s.headerGrid}>
              {[
                ['District (जिल्ला)', job.header_district],
                ['Province (प्रदेश)', job.header_province],
                ['Municipality (पालिका)', job.header_municipality],
                ['Ward No (वडा नं)', job.header_ward_no],
                ['Polling Center (मतदान केन्द्र)', job.header_polling_center],
              ].filter(([,v]) => v).map(([label, value]) => (
                <div key={label} style={s.headerItem}>
                  <span style={s.headerItemLabel}>{label}</span>
                  <span style={{ fontFamily: "'Noto Sans Devanagari', sans-serif", fontWeight: 600 }}>{value}</span>
                </div>
              ))}
            </div>
          </div>
        )}
        </div>

        {/* ── Progress Bar ── */}
        {job.status === 'processing' && (
          <div style={s.progressSection}>
            <div style={s.progressHeader}>
              <div style={s.progressLabel}>
                Processing cards... {totalProcessed}/{job.total_cards} ({pct}%)
              </div>
              <button
                style={cancelling ? s.stopBtnDisabled : s.stopBtn}
                onClick={handleCancel}
                disabled={cancelling}
              >
                {cancelling ? '⏳ Stopping...' : '⏹ Stop Job'}
              </button>
            </div>
            <div style={s.progressBg}>
              <div style={{ ...s.progressFill, width: `${pct}%` }} />
            </div>
          </div>
        )}

        {/* ── Continue Batch Modal ── */}
        {showContinuePicker && (
          <div style={sm.overlay}>
            <div style={sm.modal}>
              <h3 style={sm.title}>▶ Continue Processing</h3>
              <p style={sm.info}>Completed: pages {job.batch_page_from}–{job.last_page_done} of {job.total_pages}</p>
              <p style={sm.info}>Remaining: <strong>{job.total_pages - (job.last_page_done || 0)} pages</strong></p>
              <label style={sm.label}>How many pages to process next?</label>
              <div style={sm.grid}>
                {[['50','Next 50'],['100','Next 100'],['200','Next 200'],['all','All remaining']].map(([v,l]) => (
                  <button key={v}
                    style={continueBatch===v ? sm.optActive : sm.opt}
                    onClick={() => setContinueBatch(v)}>
                    {l}
                  </button>
                ))}
              </div>
              <div style={sm.actions}>
                <button style={sm.cancelBtn} onClick={() => setShowContinuePicker(false)}>Cancel</button>
                <button style={sm.goBtn} onClick={handleContinue} disabled={continuing}>
                  {continuing ? '⏳ Starting…' : '▶ Start Next Batch'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ── More Pages Banner ── */}
        {job.has_more_pages && job.status === 'completed' && (
          <div style={sm.banner}>
            <div>
              <strong>Batch complete!</strong> Pages {job.batch_page_from}–{job.last_page_done} processed.{' '}
              <span style={{ color: '#1e40af' }}>{job.total_pages - (job.last_page_done || 0)} more pages</span> remaining in this PDF.
            </div>
            <button style={sm.continueBtn} onClick={() => setShowContinuePicker(true)} disabled={continuing}>
              {continuing ? '⏳ Starting…' : '▶ Continue Next Batch'}
            </button>
          </div>
        )}

        {/* ── Controls ── */}
        <div style={s.controls}>
          <div style={s.filterTabs}>
            {FILTERS.map(f => (
              <button
                key={f.key}
                style={filter === f.key ? s.tabActive : s.tab}
                onClick={() => { setFilter(f.key); setPage(1); }}
              >
                {f.label}
              </button>
            ))}
          </div>
          <div style={s.rightControls}>
            <input
              style={s.searchInput}
              placeholder="Search name, voter ID…"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') { setSearch(searchInput); setPage(1); }
              }}
            />
            <button style={s.exportBtn} onClick={() => handleExport('csv')} disabled={exporting}>
              ⬇ CSV
            </button>
            <button style={s.exportBtn} onClick={() => handleExport('excel')} disabled={exporting}>
              ⬇ Excel
            </button>
          </div>
        </div>

        {/* ── Records Count ── */}
        <div style={s.recordCount}>
          Showing {records.length} of {totalRecords} records
        </div>

        {/* ── Records Table ── */}
        <div style={s.tableWrap}>
          <table style={s.table}>
            <thead>
              <tr>
                {['Page', 'Name (नाम)', 'Gender (लिङ्ग)', 'Age (उमेर)', 'Voter ID (मतदाता नं)', 'Confidence', 'Status', 'Action'].map(h => (
                  <th key={h} style={s.th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {records.length === 0 ? (
                <tr>
                  <td colSpan={8} style={s.empty}>
                    {job.status === 'processing' ? '⏳ Extracting records...' : 'No records found.'}
                  </td>
                </tr>
              ) : records.map((rec) => {
                const vc = VALID_CFG[rec.validation_status] || VALID_CFG.pending;
                return (
                  <tr key={rec.id} style={s.tr}>
                    <td style={s.td}><small style={s.pos}>p{rec.page_number}</small></td>
                    <td style={{ ...s.td, fontFamily: "'Noto Sans Devanagari', sans-serif", fontWeight: 500 }}>
                      {rec.name || <span style={s.missing}>—</span>}
                    </td>
                    <td style={s.td}>{rec.gender || <span style={s.missing}>—</span>}</td>
                    <td style={s.td}>{rec.age ?? <span style={s.missing}>—</span>}</td>
                    <td style={s.td}><code style={s.voterCode}>{rec.voter_id || '—'}</code></td>
                    <td style={s.td}>
                      <span style={{ color: confColor(rec.confidence), fontWeight: 600 }}>
                        {(rec.confidence * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td style={s.td}>
                      <span style={{ ...s.vBadge, background: vc.bg, color: vc.color }}>
                        {rec.validation_status}
                      </span>
                    </td>
                    <td style={s.td}>
                      <button style={s.reviewBtn} onClick={() => navigate(`/records/${rec.id}`)}>
                        Review
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* ── Pagination ── */}
        {totalRecords > 50 && (
          <div style={s.pagination}>
            <button style={s.pageBtn} onClick={() => setPage(p => Math.max(1, p-1))} disabled={page === 1}>← Prev</button>
            <span style={s.pageNum}>Page {page} of {Math.ceil(totalRecords / 50)}</span>
            <button style={s.pageBtn} onClick={() => setPage(p => p+1)} disabled={records.length < 50}>Next →</button>
          </div>
        )}
      </div>
    </div>
  );
}

const s = {
  page: { minHeight: '100vh', background: '#f0f2f5' },
  loading: { display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh', color: '#6b7280' },
  topBar: {
    background: '#fff', padding: '14px 24px', display: 'flex',
    alignItems: 'center', gap: 16, boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
  },
  backBtn: { background: 'none', border: 'none', color: '#1d4ed8', cursor: 'pointer', fontSize: 14 },
  title: { fontSize: 18, fontWeight: 700, color: '#111827', flex: 1 },
  code: { background: '#f3f4f6', padding: '2px 8px', borderRadius: 4, fontFamily: 'monospace', fontSize: 15 },
  statusBadge: { padding: '4px 12px', borderRadius: 12, fontSize: 13, fontWeight: 600 },
  container: { maxWidth: 1400, margin: '0 auto', padding: '24px' },
  statsRow: { display: 'flex', gap: 16, marginBottom: 24, flexWrap: 'wrap' },
  stat: { background: '#fff', borderRadius: 8, padding: '16px 20px', minWidth: 140, flex: '1 1 auto', boxShadow: '0 1px 3px rgba(0,0,0,0.07)' },
  statLabel: { fontSize: 12, color: '#6b7280', marginBottom: 4, fontWeight: 500 },
  statValue: { fontSize: 22, fontWeight: 700, color: '#111827' },
  headerPanel: { background: '#eff6ff', border: '1px solid #bfdbfe', borderRadius: 10, padding: '14px 18px', marginBottom: 16 },
  headerTitle: { fontWeight: 700, fontSize: 14, marginBottom: 10, color: '#1e40af' },
  headerGrid:  { display: 'flex', flexWrap: 'wrap', gap: '8px 24px' },
  headerItem:  { display: 'flex', flexDirection: 'column', minWidth: 160 },
  headerItemLabel: { fontSize: 11, color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: 2 },
  progressSection: { background: '#fff', padding: '16px 20px', borderRadius: 8, marginBottom: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.07)' },
  progressHeader: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
  progressLabel: { fontSize: 14, color: '#374151' },
  stopBtn: { padding: '6px 16px', background: '#dc2626', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontSize: 13, fontWeight: 600 },
  stopBtnDisabled: { padding: '6px 16px', background: '#fca5a5', color: '#fff', border: 'none', borderRadius: 6, cursor: 'not-allowed', fontSize: 13, fontWeight: 600 },
  progressBg: { background: '#e5e7eb', borderRadius: 4, height: 10, overflow: 'hidden' },
  progressFill: { background: '#1d4ed8', height: '100%', borderRadius: 4, transition: 'width 0.5s' },
  controls: { display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12, flexWrap: 'wrap' },
  filterTabs: { display: 'flex', gap: 6 },
  tab: { padding: '6px 14px', border: '1px solid #d1d5db', borderRadius: 20, cursor: 'pointer', fontSize: 13, background: '#fff', color: '#374151' },
  tabActive: { padding: '6px 14px', border: '1px solid #1d4ed8', borderRadius: 20, cursor: 'pointer', fontSize: 13, background: '#dbeafe', color: '#1e40af', fontWeight: 600 },
  rightControls: { display: 'flex', gap: 8, marginLeft: 'auto' },
  searchInput: { padding: '6px 12px', border: '1px solid #d1d5db', borderRadius: 6, fontSize: 13, width: 200 },
  exportBtn: { padding: '6px 14px', background: '#f9fafb', border: '1px solid #d1d5db', borderRadius: 6, cursor: 'pointer', fontSize: 13 },
  recordCount: { fontSize: 13, color: '#6b7280', marginBottom: 8 },
  tableWrap: { background: '#fff', borderRadius: 10, overflow: 'auto', boxShadow: '0 1px 3px rgba(0,0,0,0.1)' },
  table: { width: '100%', borderCollapse: 'collapse', minWidth: 1000 },
  th: { textAlign: 'left', padding: '10px 12px', fontSize: 11, fontWeight: 600, color: '#6b7280', textTransform: 'uppercase', background: '#f9fafb', borderBottom: '1px solid #e5e7eb', whiteSpace: 'nowrap' },
  tr: { borderBottom: '1px solid #f3f4f6' },
  td: { padding: '10px 12px', fontSize: 13, color: '#374151' },
  pos: { color: '#9ca3af', fontFamily: 'monospace', fontSize: 11 },
  missing: { color: '#d1d5db' },
  voterCode: { fontFamily: 'monospace', background: '#f3f4f6', padding: '1px 5px', borderRadius: 3, fontSize: 12 },
  vBadge: { padding: '2px 8px', borderRadius: 10, fontSize: 11, fontWeight: 600 },
  reviewBtn: { background: '#eff6ff', color: '#1d4ed8', border: '1px solid #bfdbfe', borderRadius: 5, padding: '4px 10px', cursor: 'pointer', fontSize: 12 },
  empty: { textAlign: 'center', padding: '40px', color: '#9ca3af' },
  pagination: { display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16, marginTop: 20 },
  pageBtn: { padding: '6px 16px', border: '1px solid #d1d5db', borderRadius: 6, cursor: 'pointer', background: '#fff', fontSize: 13 },
  pageNum: { fontSize: 13, color: '#6b7280' },
};

const sm = {
  overlay: { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 200 },
  modal:   { background: '#fff', borderRadius: 12, padding: 28, width: 440, boxShadow: '0 20px 60px rgba(0,0,0,0.3)' },
  title:   { margin: '0 0 12px', fontSize: 18, fontWeight: 700 },
  info:    { margin: '4px 0', fontSize: 14, color: '#374151' },
  label:   { display: 'block', fontWeight: 600, margin: '16px 0 8px', fontSize: 14 },
  grid:    { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 },
  opt:     { padding: '10px', border: '2px solid #e5e7eb', borderRadius: 8, background: '#fff', cursor: 'pointer', fontSize: 13 },
  optActive:{ padding: '10px', border: '2px solid #1e3a5f', borderRadius: 8, background: '#eff6ff', cursor: 'pointer', fontSize: 13, fontWeight: 700, color: '#1e3a5f' },
  actions: { display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 20 },
  cancelBtn:{ padding: '9px 18px', border: '1px solid #d1d5db', borderRadius: 7, background: '#fff', cursor: 'pointer', fontSize: 14 },
  goBtn:   { padding: '9px 22px', border: 'none', borderRadius: 7, background: '#1e3a5f', color: '#fff', cursor: 'pointer', fontSize: 14, fontWeight: 600 },
  banner:  { display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: '#dbeafe', border: '1px solid #93c5fd', borderRadius: 10, padding: '14px 18px', marginBottom: 16, fontSize: 14 },
  continueBtn: { padding: '9px 20px', background: '#1e3a5f', color: '#fff', border: 'none', borderRadius: 7, cursor: 'pointer', fontWeight: 600, fontSize: 14, whiteSpace: 'nowrap', marginLeft: 16 },
};
