import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getRecord, updateRecord, approveRecord, rejectRecord, reprocessRecord } from '../api/client';

const FIELD_LABELS = {
  name_original:         'Name (नाम)',
  father_name_original:  "Father's Name (बाबुको नाम)",
  husband_name_original: "Husband's Name (श्रीमानको नाम)",
  gender:                'Gender (लिङ्ग)',
  age:                   'Age (उमेर)',
  voter_id:              'Voter ID (मतदाता नं)',
  ward_no:               'Ward No (वडा नं)',
  house_no:              'House No (घर नं)',
};

export default function RecordReviewPage() {
  const { recordId } = useParams();
  const navigate = useNavigate();

  const [record, setRecord] = useState(null);
  const [fields, setFields] = useState({});
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');
  const [msgType, setMsgType] = useState('success');

  useEffect(() => {
    getRecord(recordId)
      .then((res) => {
        const r = res.data;
        setRecord(r);
        setNotes(r.review_notes || '');
        setFields({
          name_original:         r.name_original || '',
          father_name_original:  r.father_name_original || '',
          husband_name_original: r.husband_name_original || '',
          gender:                r.gender || '',
          age:                   r.age ?? '',
          voter_id:              r.voter_id || '',
          ward_no:               r.ward_no || '',
          house_no:              r.house_no || '',
        });
      })
      .catch(() => navigate(-1))
      .finally(() => setLoading(false));
  }, [recordId, navigate]);

  const showMsg = (text, type = 'success') => {
    setMsg(text);
    setMsgType(type);
    setTimeout(() => setMsg(''), 4000);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await updateRecord(recordId, { ...fields, review_notes: notes });
      setRecord(res.data);
      showMsg('Changes saved successfully.');
    } catch {
      showMsg('Failed to save changes.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async () => {
    setSaving(true);
    try {
      // Save field changes first, then approve
      await updateRecord(recordId, fields);
      const res = await approveRecord(recordId, notes);
      setRecord(res.data);
      showMsg('✅ Record approved.');
    } catch {
      showMsg('Failed to approve record.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleReject = async () => {
    if (!notes.trim()) {
      showMsg('Please add a review note before rejecting.', 'error');
      return;
    }
    setSaving(true);
    try {
      const res = await rejectRecord(recordId, notes);
      setRecord(res.data);
      showMsg('❌ Record rejected.');
    } catch {
      showMsg('Failed to reject record.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleReprocess = async () => {
    if (!window.confirm('Reprocess this card? Current OCR data will be overwritten.')) return;
    setSaving(true);
    try {
      await reprocessRecord(recordId);
      showMsg('🔄 Card queued for reprocessing. Refresh in a moment.');
    } catch {
      showMsg('Failed to queue reprocess.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const confColor = (c) => {
    if (!c) return '#6b7280';
    if (c >= 0.8) return '#065f46';
    if (c >= 0.6) return '#92400e';
    return '#991b1b';
  };

  if (loading) return <div style={s.loading}>Loading record...</div>;
  if (!record) return null;

  return (
    <div style={s.page}>
      {/* ── Top Bar ── */}
      <div style={s.topBar}>
        <button style={s.backBtn} onClick={() => navigate(-1)}>← Back</button>
        <h2 style={s.title}>
          Record Review — p{record.page_number} r{record.row_index} c{record.col_index}
        </h2>
        <span style={{
          ...s.statusBadge,
          ...(record.validation_status === 'approved' ? s.approved :
              record.validation_status === 'rejected' ? s.rejected :
              record.validation_status === 'flagged'  ? s.flagged  : s.valid)
        }}>
          {record.validation_status}
        </span>
      </div>

      {msg && (
        <div style={msgType === 'error' ? s.errorBanner : s.successBanner}>{msg}</div>
      )}

      <div style={s.container}>
        <div style={s.layout}>
          {/* ── LEFT: Card Image + OCR ── */}
          <div style={s.leftCol}>
            {/* Card Image */}
            <div style={s.section}>
              <h3 style={s.sectionTitle}>Card Image</h3>
              {record.card_image_url ? (
                <img src={record.card_image_url} alt="Card" style={s.cardImg} />
              ) : (
                <div style={s.noImg}>No card image available</div>
              )}
              <div style={s.metaRow}>
                <span>Serial No: <strong>{record.card_serial_no || '—'}</strong></span>
                <span>Conf: <strong style={{ color: confColor(record.confidence) }}>
                  {record.confidence ? `${(record.confidence * 100).toFixed(1)}%` : '—'}
                </strong></span>
              </div>
              <div style={s.metaRow}>
                <span>OCR: {record.ocr_confidence ? `${(record.ocr_confidence * 100).toFixed(1)}%` : '—'}</span>
                <span>Field score: {record.field_score ? `${(record.field_score * 100).toFixed(1)}%` : '—'}</span>
              </div>
              {record.validation_errors?.length > 0 && (
                <div style={s.errorsBox}>
                  <strong>Validation issues:</strong>
                  <ul style={s.errList}>
                    {record.validation_errors.map((e) => <li key={e}>{e}</li>)}
                  </ul>
                </div>
              )}
            </div>

            {/* Raw OCR text */}
            <div style={s.section}>
              <h3 style={s.sectionTitle}>Raw OCR Text</h3>
              <pre style={s.rawText}>{record.raw_text || 'No OCR text'}</pre>
            </div>
          </div>

          {/* ── RIGHT: Editable Fields + Actions ── */}
          <div style={s.rightCol}>
            <div style={s.section}>
              <h3 style={s.sectionTitle}>Extracted Fields</h3>
              <p style={s.hint}>Edit fields if OCR made mistakes, then Save or Approve.</p>

              {Object.entries(FIELD_LABELS).map(([key, label]) => (
                <div key={key} style={s.fieldRow}>
                  <label style={s.fieldLabel}>{label}</label>
                  <input
                    style={s.fieldInput}
                    value={fields[key] ?? ''}
                    onChange={(e) => setFields(f => ({ ...f, [key]: e.target.value }))}
                    placeholder={`Enter ${label}…`}
                  />
                </div>
              ))}

              <div style={s.fieldRow}>
                <label style={s.fieldLabel}>Review Notes</label>
                <textarea
                  style={s.textarea}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Add notes about this record…"
                  rows={3}
                />
              </div>

              {record.reviewed_by_name && (
                <div style={s.reviewedBy}>
                  Reviewed by <strong>{record.reviewed_by_name}</strong> on{' '}
                  {record.reviewed_at ? new Date(record.reviewed_at).toLocaleString() : '—'}
                </div>
              )}
            </div>

            {/* ── Action Buttons ── */}
            <div style={s.actions}>
              <button style={s.saveBtn} onClick={handleSave} disabled={saving}>
                {saving ? 'Saving…' : '💾 Save Changes'}
              </button>
              <button style={s.approveBtn} onClick={handleApprove} disabled={saving}>
                ✅ Approve
              </button>
              <button style={s.rejectBtn} onClick={handleReject} disabled={saving}>
                ❌ Reject
              </button>
              <button style={s.reprocessBtn} onClick={handleReprocess} disabled={saving}>
                🔄 Reprocess
              </button>
            </div>

            {/* ── Record Metadata ── */}
            <div style={s.section}>
              <h3 style={s.sectionTitle}>Metadata</h3>
              <table style={s.metaTable}>
                <tbody>
                  {[
                    ['Record ID', record.id],
                    ['Processing time', `${record.processing_time_ms}ms`],
                    ['Created', record.created_at ? new Date(record.created_at).toLocaleString() : '—'],
                  ].map(([k, v]) => (
                    <tr key={k}>
                      <td style={s.metaKey}>{k}</td>
                      <td style={s.metaVal}>{v}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

const s = {
  page: { minHeight: '100vh', background: '#f0f2f5' },
  loading: { display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh', color: '#6b7280' },
  topBar: { background: '#fff', padding: '14px 24px', display: 'flex', alignItems: 'center', gap: 14, boxShadow: '0 1px 3px rgba(0,0,0,0.1)' },
  backBtn: { background: 'none', border: 'none', color: '#1d4ed8', cursor: 'pointer', fontSize: 14, whiteSpace: 'nowrap' },
  title: { fontSize: 17, fontWeight: 700, color: '#111827', flex: 1 },
  statusBadge: { padding: '4px 12px', borderRadius: 12, fontSize: 12, fontWeight: 700, textTransform: 'uppercase' },
  approved: { background: '#d1fae5', color: '#065f46' },
  rejected: { background: '#fee2e2', color: '#991b1b' },
  flagged:  { background: '#fef3c7', color: '#92400e' },
  valid:    { background: '#dbeafe', color: '#1e40af' },
  successBanner: { background: '#d1fae5', color: '#065f46', padding: '10px 24px', fontSize: 14, borderBottom: '1px solid #a7f3d0' },
  errorBanner:   { background: '#fee2e2', color: '#991b1b', padding: '10px 24px', fontSize: 14, borderBottom: '1px solid #fca5a5' },
  container: { maxWidth: 1300, margin: '0 auto', padding: '24px' },
  layout: { display: 'flex', gap: 24, alignItems: 'flex-start', flexWrap: 'wrap' },
  leftCol: { flex: '0 0 420px', display: 'flex', flexDirection: 'column', gap: 16 },
  rightCol: { flex: 1, minWidth: 380, display: 'flex', flexDirection: 'column', gap: 16 },
  section: { background: '#fff', borderRadius: 10, padding: '20px', boxShadow: '0 1px 3px rgba(0,0,0,0.07)' },
  sectionTitle: { fontSize: 15, fontWeight: 700, color: '#111827', marginBottom: 14 },
  hint: { fontSize: 12, color: '#6b7280', marginBottom: 14 },
  cardImg: { width: '100%', borderRadius: 6, border: '1px solid #e5e7eb', marginBottom: 10 },
  noImg: { background: '#f9fafb', border: '1px dashed #d1d5db', borderRadius: 6, padding: '32px', textAlign: 'center', color: '#9ca3af', marginBottom: 10 },
  metaRow: { display: 'flex', justifyContent: 'space-between', fontSize: 13, color: '#374151', marginTop: 6 },
  errorsBox: { background: '#fef2f2', border: '1px solid #fecaca', borderRadius: 6, padding: '10px 12px', marginTop: 10, fontSize: 13, color: '#991b1b' },
  errList: { margin: '4px 0 0 16px' },
  rawText: { background: '#f9fafb', border: '1px solid #e5e7eb', borderRadius: 6, padding: '12px', fontSize: 12, whiteSpace: 'pre-wrap', maxHeight: 300, overflow: 'auto', fontFamily: "'Noto Sans Devanagari', monospace", color: '#374151' },
  fieldRow: { marginBottom: 14 },
  fieldLabel: { display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 4 },
  fieldInput: { width: '100%', padding: '8px 12px', border: '1.5px solid #d1d5db', borderRadius: 6, fontSize: 14, fontFamily: "'Noto Sans Devanagari', sans-serif", outline: 'none' },
  textarea: { width: '100%', padding: '8px 12px', border: '1.5px solid #d1d5db', borderRadius: 6, fontSize: 13, outline: 'none', resize: 'vertical' },
  reviewedBy: { fontSize: 12, color: '#6b7280', marginTop: 10, padding: '8px 12px', background: '#f9fafb', borderRadius: 6 },
  actions: { display: 'flex', gap: 10, flexWrap: 'wrap' },
  saveBtn:      { padding: '10px 20px', background: '#374151', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontWeight: 600, fontSize: 14 },
  approveBtn:   { padding: '10px 20px', background: '#16a34a', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontWeight: 600, fontSize: 14 },
  rejectBtn:    { padding: '10px 20px', background: '#dc2626', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontWeight: 600, fontSize: 14 },
  reprocessBtn: { padding: '10px 20px', background: '#f9fafb', color: '#374151', border: '1px solid #d1d5db', borderRadius: 6, cursor: 'pointer', fontWeight: 600, fontSize: 14 },
  metaTable: { width: '100%', borderCollapse: 'collapse' },
  metaKey: { fontSize: 12, color: '#6b7280', padding: '4px 0', width: 140 },
  metaVal: { fontSize: 13, color: '#111827', fontFamily: 'monospace' },
};
