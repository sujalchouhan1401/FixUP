import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Send,
  Sparkles,
  Copy,
  Check,
  CheckCircle2,
  AlertCircle,
  Building,
  Calendar,
  Layers,
  RotateCcw,
  Search,
  Info,
  ThumbsUp,
  AlertTriangle,
  HelpCircle,
  X,
  FilePlus,
  ArrowRight,
} from 'lucide-react';
import api from '../services/api';
import PriorityBadge from '../components/PriorityBadge';
import StatusBadge from '../components/StatusBadge';

export default function SubmitComplaint() {
  const navigate = useNavigate();
  const [complaintText, setComplaintText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [copied, setCopied] = useState(false);

  // Clarity checker state
  const [clarityData, setClarityData] = useState(null);
  const [checkingClarity, setCheckingClarity] = useState(false);
  const clarityTimerRef = useRef(null);

  // Duplicate detection state
  const [duplicateModalOpen, setDuplicateModalOpen] = useState(false);
  const [similarComplaints, setSimilarComplaints] = useState([]);
  const [supportingId, setSupportingId] = useState(null);

  const maxLength = 1000;
  const currentLength = complaintText.length;

  // Debounced clarity analysis as user types
  useEffect(() => {
    const trimmed = complaintText.trim();
    if (!trimmed || trimmed.length < 5) {
      setClarityData(null);
      return;
    }

    if (clarityTimerRef.current) {
      clearTimeout(clarityTimerRef.current);
    }

    clarityTimerRef.current = setTimeout(async () => {
      setCheckingClarity(true);
      try {
        const data = await api.checkClarity(trimmed);
        setClarityData(data);
      } catch (err) {
        // Non-blocking fail silently for background clarity check
      } finally {
        setCheckingClarity(false);
      }
    }, 600);

    return () => {
      if (clarityTimerRef.current) clearTimeout(clarityTimerRef.current);
    };
  }, [complaintText]);

  // Direct save execution
  const executeSubmission = async (textToSubmit) => {
    setSubmitting(true);
    setError(null);
    setResult(null);

    try {
      const data = await api.submitComplaint(textToSubmit);
      setResult(data);
    } catch (err) {
      setError(err.message || 'Failed to submit complaint. Please ensure the backend is running.');
    } finally {
      setSubmitting(false);
    }
  };

  // Form submit handler with duplicate check
  const handleSubmit = async (e) => {
    e.preventDefault();
    const trimmed = complaintText.trim();
    if (!trimmed) {
      setError('Please describe your issue before submitting.');
      return;
    }

    if (trimmed.length < 10) {
      setError('Please provide a bit more detail (at least 10 characters) so our AI can accurately classify it.');
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      // Step 1: Check for duplicates before creating new record
      const dupResult = await api.checkDuplicates(trimmed, 0.35);
      if (dupResult && dupResult.duplicates_found && dupResult.similar_complaints.length > 0) {
        setSimilarComplaints(dupResult.similar_complaints);
        setDuplicateModalOpen(true);
        setSubmitting(false);
        return;
      }

      // Step 2: No duplicates, proceed to submit
      await executeSubmission(trimmed);
    } catch (err) {
      // If duplicate check encounters an error, proceed to submit directly
      await executeSubmission(trimmed);
    }
  };

  // User chooses "Support Existing Complaint"
  const handleSupportExisting = async (existingComplaintId) => {
    setSupportingId(existingComplaintId);
    try {
      await api.voteComplaint(existingComplaintId);
    } catch (err) {
      // Ignore if already voted or similar
    } finally {
      setSupportingId(null);
      setDuplicateModalOpen(false);
      navigate(`/track?id=${encodeURIComponent(existingComplaintId)}`);
    }
  };

  // User chooses "Submit as New Complaint" anyway
  const handleProceedWithNewSubmission = async () => {
    setDuplicateModalOpen(false);
    await executeSubmission(complaintText.trim());
  };

  const handleCopyId = () => {
    if (!result?.complaint_id) return;
    navigator.clipboard.writeText(result.complaint_id);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleReset = () => {
    setComplaintText('');
    setResult(null);
    setError(null);
    setClarityData(null);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-8 pb-12">
      {/* Header */}
      <div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-50 border border-brand-200 text-brand-700 text-xs font-semibold mb-3">
          <Sparkles size={13} />
          <span>No Login Required • AI-Powered Campus Submission</span>
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
          Submit a Campus Complaint
        </h1>
        <p className="mt-1 text-slate-500 text-sm sm:text-base">
          Describe any campus grievance in natural language. Our NLP model will classify its
          category, urgency, and route it to the relevant department.
        </p>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start gap-3 text-sm animate-shake">
          <AlertCircle className="shrink-0 mt-0.5" size={18} />
          <div className="flex-1 font-medium">{error}</div>
        </div>
      )}

      {/* Submission Success & AI Result View */}
      {result ? (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border-2 border-emerald-500/30 p-6 sm:p-8 shadow-xl shadow-emerald-500/5 relative overflow-hidden">
            {/* Top accent badge */}
            <div className="flex items-center justify-between pb-6 border-b border-slate-100 flex-wrap gap-3">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-2xl bg-emerald-100 text-emerald-700 flex items-center justify-center">
                  <CheckCircle2 size={26} />
                </div>
                <div>
                  <h2 className="text-xl font-bold text-slate-900">Complaint Submitted Successfully!</h2>
                  <p className="text-xs text-slate-500">Record saved to campus database</p>
                </div>
              </div>
              <StatusBadge status={result.current_status} size="md" />
            </div>

            {/* Tracking ID Box */}
            <div className="mt-6 p-4 sm:p-5 rounded-2xl bg-slate-50 border border-slate-200/80 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
                  Your Unique Tracking ID
                </span>
                <span className="text-2xl font-mono font-extrabold text-slate-900 select-all">
                  {result.complaint_id}
                </span>
              </div>

              <button
                onClick={handleCopyId}
                className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs sm:text-sm font-semibold transition-all shadow-xs ${
                  copied
                    ? 'bg-emerald-600 text-white'
                    : 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-300'
                }`}
              >
                {copied ? <Check size={16} /> : <Copy size={16} />}
                <span>{copied ? 'Copied to Clipboard!' : 'Copy ID'}</span>
              </button>
            </div>

            {/* AI Prediction Breakdown Cards */}
            <div className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
              {/* Category */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/60 space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium">
                  <Layers size={14} className="text-brand-600" />
                  <span>Predicted Category</span>
                </div>
                <div className="text-base font-bold text-slate-900">
                  {result.predicted_category}
                </div>
              </div>

              {/* Priority */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/60 space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium">
                  <Sparkles size={14} className="text-amber-600" />
                  <span>Predicted Priority</span>
                </div>
                <div>
                  <PriorityBadge priority={result.predicted_priority} />
                </div>
              </div>

              {/* Department */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/60 space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium">
                  <Building size={14} className="text-emerald-600" />
                  <span>Suggested Department</span>
                </div>
                <div className="text-sm font-bold text-slate-900">
                  {result.suggested_department}
                </div>
              </div>
            </div>

            {/* Submission Date & Text Recap */}
            <div className="mt-6 pt-4 border-t border-slate-100 text-xs text-slate-500 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <span className="flex items-center gap-1.5">
                <Calendar size={14} />
                <span>Submitted at: <strong>{result.created_at}</strong></span>
              </span>

              <div className="inline-flex items-center gap-1 text-[11px] text-brand-700 bg-brand-50 px-2 py-0.5 rounded border border-brand-200">
                <Info size={12} />
                <span>AI Recommendation verified by facility teams</span>
              </div>
            </div>

            {/* Actions */}
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                to={`/track?id=${encodeURIComponent(result.complaint_id)}`}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-md shadow-brand-600/20 transition-all active:scale-95"
              >
                <Search size={16} />
                <span>Track This Complaint</span>
              </Link>

              <button
                onClick={handleReset}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-sm transition-colors"
              >
                <RotateCcw size={16} />
                <span>Submit Another Complaint</span>
              </button>
            </div>
          </div>
        </div>
      ) : (
        /* Submission Form */
        <form onSubmit={handleSubmit} className="bg-white rounded-3xl border border-slate-200/80 p-6 sm:p-8 shadow-xs space-y-6">
          {/* Helpful Guidance Callout */}
          <div className="p-4 rounded-2xl bg-brand-50/60 border border-brand-100 text-xs sm:text-sm text-brand-900 flex items-start gap-3">
            <Sparkles className="shrink-0 text-brand-600 mt-0.5" size={18} />
            <div className="space-y-1">
              <span className="font-bold">Tips for faster resolution:</span>
              <p className="text-brand-800/90 text-xs leading-relaxed">
                Include specific details like building or hostel wing, room or bus number, equipment ID,
                and whether it poses an immediate safety hazard (e.g. water leak near electrical sockets, gas smell, broken lock).
              </p>
            </div>
          </div>

          {/* Textarea */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label htmlFor="complaint-text" className="block text-sm font-bold text-slate-800">
                Complaint Description <span className="text-rose-500">*</span>
              </label>

              {/* Clarity Indicator Badge */}
              {clarityData && (
                <div className="flex items-center gap-1.5 text-xs">
                  <span className="text-slate-400 font-medium">AI Clarity:</span>
                  <span
                    className={`px-2.5 py-0.5 rounded-full font-bold border flex items-center gap-1 ${
                      clarityData.clarity_status === 'Clear'
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : clarityData.clarity_status === 'Needs more details'
                        ? 'bg-amber-50 text-amber-700 border-amber-200'
                        : 'bg-rose-50 text-rose-700 border-rose-200'
                    }`}
                  >
                    {clarityData.clarity_status === 'Clear' && <CheckCircle2 size={12} />}
                    {clarityData.clarity_status === 'Needs more details' && <AlertTriangle size={12} />}
                    {clarityData.clarity_status === 'Too vague' && <AlertCircle size={12} />}
                    <span>{clarityData.clarity_status}</span>
                  </span>
                </div>
              )}
            </div>

            <textarea
              id="complaint-text"
              rows={6}
              value={complaintText}
              onChange={(e) => setComplaintText(e.target.value)}
              placeholder="e.g. The hostel Wi-Fi router on Block B 3rd floor has been dropping connection repeatedly since morning, preventing students from submitting assignments..."
              disabled={submitting}
              maxLength={maxLength}
              className="w-full p-4 rounded-2xl border border-slate-300 focus:border-brand-500 focus:ring-4 focus:ring-brand-500/10 outline-hidden text-sm sm:text-base leading-relaxed text-slate-800 transition-all placeholder:text-slate-400 disabled:bg-slate-50 disabled:text-slate-400"
            />

            {/* Character Counter & Helper */}
            <div className="flex items-center justify-between text-xs text-slate-400 px-1">
              <span>Plain natural language</span>
              <span className={currentLength > maxLength - 50 ? 'text-amber-600 font-bold' : ''}>
                {currentLength} / {maxLength}
              </span>
            </div>
          </div>

          {/* AI Clarity Suggestions Box */}
          {clarityData && clarityData.suggestions && clarityData.suggestions.length > 0 && (
            <div
              className={`p-4 rounded-2xl border text-xs sm:text-sm space-y-2 transition-all ${
                clarityData.clarity_status === 'Clear'
                  ? 'bg-emerald-50/50 border-emerald-100 text-emerald-900'
                  : clarityData.clarity_status === 'Needs more details'
                  ? 'bg-amber-50/70 border-amber-200 text-amber-900'
                  : 'bg-rose-50/70 border-rose-200 text-rose-900'
              }`}
            >
              <div className="flex items-center gap-2 font-bold text-xs uppercase tracking-wider">
                <HelpCircle size={14} />
                <span>AI Suggestions to improve this complaint:</span>
              </div>
              <ul className="list-disc list-inside space-y-1 pl-1 text-xs sm:text-sm leading-relaxed">
                {clarityData.suggestions.map((sug, idx) => (
                  <li key={idx}>{sug}</li>
                ))}
              </ul>
              <div className="text-[11px] text-slate-500 pt-1">
                Note: You can still submit this complaint as-is if you prefer.
              </div>
            </div>
          )}

          {/* Submit Button */}
          <div className="pt-2 flex items-center justify-between flex-wrap gap-4">
            <button
              type="submit"
              disabled={submitting || !complaintText.trim()}
              className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:bg-slate-200 disabled:text-slate-400 text-white font-semibold text-sm shadow-md shadow-brand-600/20 hover:shadow-brand-600/30 active:scale-95 transition-all cursor-pointer disabled:cursor-not-allowed"
            >
              {submitting ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Checking Duplicates & Classifying...</span>
                </>
              ) : (
                <>
                  <Send size={16} />
                  <span>Submit Complaint</span>
                </>
              )}
            </button>

            <span className="text-xs text-slate-400">
              Automated classification with Scikit-learn TF-IDF
            </span>
          </div>
        </form>
      )}

      {/* Duplicate Complaint Detection Dialog / Modal */}
      {duplicateModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fadeIn">
          <div className="bg-white rounded-3xl border border-slate-200 shadow-2xl max-w-2xl w-full p-6 sm:p-8 space-y-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-amber-100 text-amber-700 flex items-center justify-center shrink-0">
                  <AlertTriangle size={20} />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-slate-900">Similar Complaints Found</h3>
                  <p className="text-xs text-slate-500">
                    Other students have already reported an issue matching your description.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setDuplicateModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 p-1 rounded-lg"
              >
                <X size={20} />
              </button>
            </div>

            <div className="space-y-3">
              {similarComplaints.map((dup) => (
                <div
                  key={dup.complaint_id}
                  className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-3"
                >
                  <div className="flex items-center justify-between gap-2 flex-wrap text-xs">
                    <span className="font-mono font-bold px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-800">
                      {dup.complaint_id}
                    </span>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded-full border border-brand-200 text-[11px]">
                        {Math.round(dup.similarity_score * 100)}% Match
                      </span>
                      <PriorityBadge priority={dup.predicted_priority} size="sm" short />
                      <StatusBadge status={dup.current_status} size="sm" />
                    </div>
                  </div>

                  <p className="text-xs sm:text-sm text-slate-700 line-clamp-2">
                    "{dup.complaint_text}"
                  </p>

                  <div className="flex items-center justify-between pt-2 border-t border-slate-200/60 flex-wrap gap-2 text-xs">
                    <span className="text-slate-500">
                      {dup.predicted_category} → <strong>{dup.suggested_department}</strong>
                    </span>
                    <button
                      type="button"
                      onClick={() => handleSupportExisting(dup.complaint_id)}
                      disabled={supportingId === dup.complaint_id}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-xs shadow-xs transition-colors"
                    >
                      <ThumbsUp size={13} />
                      <span>
                        {supportingId === dup.complaint_id ? 'Supporting...' : `Support This Complaint (${dup.upvotes_count})`}
                      </span>
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Modal Actions */}
            <div className="pt-2 flex flex-col sm:flex-row items-center justify-between gap-3 border-t border-slate-100">
              <span className="text-xs text-slate-500 text-center sm:text-left">
                Supporting an existing complaint raises community visibility without duplicating tickets.
              </span>
              <button
                type="button"
                onClick={handleProceedWithNewSubmission}
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-900 text-white font-semibold text-xs sm:text-sm transition-colors cursor-pointer"
              >
                <FilePlus size={16} />
                <span>Submit as New Complaint</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
