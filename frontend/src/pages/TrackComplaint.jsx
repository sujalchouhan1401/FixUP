import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import {
  Search,
  Clock,
  CheckCircle2,
  AlertCircle,
  Building,
  Calendar,
  Layers,
  ArrowRight,
  Shield,
  FileText,
  RotateCcw,
} from 'lucide-react';
import api from '../services/api';
import StatusBadge from '../components/StatusBadge';
import PriorityBadge from '../components/PriorityBadge';

export default function TrackComplaint() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [complaintIdInput, setComplaintIdInput] = useState(searchParams.get('id') || '');
  const [complaint, setComplaint] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchComplaint = async (idToFetch) => {
    const id = idToFetch?.trim();
    if (!id) return;

    setLoading(true);
    setError(null);
    setComplaint(null);

    try {
      const data = await api.trackComplaint(id);
      setComplaint(data);
      setSearchParams({ id });
    } catch (err) {
      setError(err.message || `No complaint found matching ID '${id}'. Please verify the ID.`);
    } finally {
      setLoading(false);
    }
  };

  // Auto-fetch if query param is in the URL on mount
  useEffect(() => {
    const idFromUrl = searchParams.get('id');
    if (idFromUrl) {
      setComplaintIdInput(idFromUrl);
      fetchComplaint(idFromUrl);
    }
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    fetchComplaint(complaintIdInput);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-8 pb-12">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
          Track Complaint Status
        </h1>
        <p className="mt-1 text-slate-500 text-sm sm:text-base">
          Check live progress and review historical audit updates for any submitted issue using its tracking ID.
        </p>
      </div>

      {/* Search Input Bar */}
      <form onSubmit={handleSubmit} className="relative">
        <div className="flex items-center gap-2 p-2 rounded-2xl bg-white border border-slate-300 focus-within:border-brand-500 focus-within:ring-4 focus-within:ring-brand-500/10 shadow-xs transition-all">
          <div className="pl-3 text-slate-400">
            <Search size={20} />
          </div>
          <input
            type="text"
            value={complaintIdInput}
            onChange={(e) => setComplaintIdInput(e.target.value)}
            placeholder="Enter tracking ID (e.g. FIX-20261129-E1EE)"
            className="flex-1 px-2 py-2 text-sm sm:text-base text-slate-800 placeholder:text-slate-400 outline-hidden font-mono"
          />
          <button
            type="submit"
            disabled={loading || !complaintIdInput.trim()}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:bg-slate-200 disabled:text-slate-400 text-white font-semibold text-sm transition-all shadow-xs cursor-pointer disabled:cursor-not-allowed"
          >
            {loading ? (
              <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <span>Track Ticket</span>
            )}
          </button>
        </div>
      </form>

      {/* Error / Not Found Banner */}
      {error && (
        <div className="p-6 rounded-3xl bg-rose-50 border border-rose-200 text-rose-800 space-y-2">
          <div className="flex items-center gap-2 font-bold text-base">
            <AlertCircle size={20} className="text-rose-600" />
            <span>Complaint Not Found</span>
          </div>
          <p className="text-sm text-rose-700">{error}</p>
          <div className="text-xs text-rose-600 pt-2 border-t border-rose-200/60">
            Hint: Tracking IDs follow the format <code className="font-mono font-bold">FIX-YYYYMMDD-XXXX</code>.
            You can also check the <Link to="/history" className="underline font-semibold">Complaint History</Link> to find your ID.
          </div>
        </div>
      )}

      {/* Complaint Details & Vertical Timeline View */}
      {complaint && (
        <div className="space-y-6">
          {/* Main Card */}
          <div className="bg-white rounded-3xl border border-slate-200/80 p-6 sm:p-8 shadow-xs space-y-6">
            {/* Header with Status */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-100">
              <div>
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
                  Complaint Tracking ID
                </span>
                <span className="text-2xl font-mono font-extrabold text-slate-900">
                  {complaint.complaint_id}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={complaint.current_status} size="md" />
                <PriorityBadge priority={complaint.predicted_priority} />
              </div>
            </div>

            {/* Description Text */}
            <div className="space-y-2">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                Submitted Description
              </span>
              <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/60 text-slate-800 text-sm sm:text-base leading-relaxed">
                "{complaint.complaint_text}"
              </div>
            </div>

            {/* Metadata Pills */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
              <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/60 space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-500">
                  <Layers size={14} className="text-brand-600" />
                  <span>Category</span>
                </div>
                <div className="text-sm font-bold text-slate-900">
                  {complaint.predicted_category}
                </div>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/60 space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-500">
                  <Building size={14} className="text-emerald-600" />
                  <span>Assigned Department</span>
                </div>
                <div className="text-sm font-bold text-slate-900">
                  {complaint.suggested_department}
                </div>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/60 space-y-1">
                <div className="flex items-center gap-1.5 text-xs text-slate-500">
                  <Calendar size={14} className="text-slate-600" />
                  <span>Submission Date</span>
                </div>
                <div className="text-xs font-semibold text-slate-800">
                  {complaint.submission_date || complaint.created_at}
                </div>
              </div>
            </div>
          </div>

          {/* Vertical Status History Timeline */}
          <div className="bg-white rounded-3xl border border-slate-200/80 p-6 sm:p-8 shadow-xs space-y-6">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Status History & Audit Trail</h2>
              <p className="text-xs text-slate-500">
                Official lifecycle transitions recorded in SQLite database
              </p>
            </div>

            {complaint.status_history && complaint.status_history.length > 0 ? (
              <div className="relative pl-6 sm:pl-8 space-y-8 before:absolute before:left-3 sm:before:left-4 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200">
                {complaint.status_history.map((step, idx) => {
                  const isLatest = idx === complaint.status_history.length - 1;
                  return (
                    <div key={step.id || idx} className="relative group">
                      {/* Timeline dot */}
                      <div
                        className={`absolute -left-6 sm:-left-8 top-1 w-6 sm:w-7 h-6 sm:h-7 rounded-full flex items-center justify-center border-2 bg-white ${
                          isLatest
                            ? 'border-brand-600 text-brand-600 ring-4 ring-brand-100'
                            : 'border-slate-300 text-slate-400'
                        }`}
                      >
                        {isLatest ? <CheckCircle2 size={14} /> : <Clock size={12} />}
                      </div>

                      {/* Content Card */}
                      <div className="space-y-1.5">
                        <div className="flex items-center gap-2 flex-wrap">
                          <StatusBadge status={step.new_status} size="sm" />
                          {step.old_status && (
                            <span className="text-xs text-slate-400 font-medium">
                              (changed from <span className="font-semibold text-slate-600">{step.old_status}</span>)
                            </span>
                          )}
                          <span className="text-xs text-slate-400 ml-auto">
                            {step.updated_at}
                          </span>
                        </div>

                        {step.remarks && (
                          <div className="text-xs sm:text-sm text-slate-600 bg-slate-50 p-3 rounded-xl border border-slate-100">
                            {step.remarks}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="py-8 text-center text-slate-400 text-sm">
                No history entries recorded.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
