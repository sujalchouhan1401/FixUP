import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  PlusCircle,
  Search,
  CheckCircle2,
  Clock,
  Layers,
  Sparkles,
  TrendingUp,
  AlertCircle,
  ArrowRight,
  Flame,
  Shield,
  Activity,
  RefreshCw,
  ThumbsUp,
} from 'lucide-react';
import api from '../services/api';
import StatusBadge from '../components/StatusBadge';
import PriorityBadge from '../components/PriorityBadge';

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const fetchSummary = async (showRefreshIndicator = false) => {
    if (showRefreshIndicator) setIsRefreshing(true);
    try {
      setError(null);
      const data = await api.getDashboardSummary();
      setSummary(data);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchSummary();
  }, []);

  return (
    <div className="space-y-8 pb-12">
      {/* Hero Welcome Banner */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 via-indigo-950 to-brand-950 text-white p-6 sm:p-10 shadow-xl shadow-brand-950/20 border border-slate-800">
        {/* Decorative background glows */}
        <div className="absolute top-0 right-0 -mt-12 -mr-12 w-96 h-96 rounded-full bg-brand-500/20 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/3 -mb-16 w-80 h-80 rounded-full bg-emerald-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/15 text-brand-200 text-xs font-semibold tracking-wide">
            <Sparkles size={14} className="text-brand-300" />
            <span>Smart Campus Operations • Public Student Portal</span>
          </div>

          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-white leading-tight">
            FixUp: Campus Issue Prioritization
          </h1>

          <p className="text-slate-300 text-base sm:text-lg leading-relaxed max-w-2xl">
            Voice campus issues directly without logins or account barriers. Our Machine Learning
            models instantly classify complaints, estimate priority levels, and suggest the right
            department for swift resolution.
          </p>

          {/* Quick Action CTAs */}
          <div className="pt-3 flex flex-wrap items-center gap-3">
            <Link
              to="/submit"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold text-sm shadow-lg shadow-brand-500/30 hover:shadow-brand-500/40 active:scale-95 transition-all"
            >
              <PlusCircle size={18} />
              <span>Submit a Complaint</span>
            </Link>

            <Link
              to="/community"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white/15 hover:bg-white/20 text-white font-semibold text-sm border border-white/25 backdrop-blur-md active:scale-95 transition-all"
            >
              <ThumbsUp size={18} />
              <span>Community Voice</span>
            </Link>

            <Link
              to="/track"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white/10 hover:bg-white/15 text-white font-semibold text-sm border border-white/20 backdrop-blur-md active:scale-95 transition-all"
            >
              <Search size={18} />
              <span>Track Existing Ticket</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Error State Banner */}
      {error && (
        <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start gap-3">
          <AlertCircle className="shrink-0 mt-0.5" size={20} />
          <div className="flex-1">
            <h3 className="font-semibold text-sm">Failed to connect to backend</h3>
            <p className="text-xs text-rose-600 mt-0.5">{error}</p>
          </div>
          <button
            onClick={() => fetchSummary(true)}
            className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-rose-100 hover:bg-rose-200 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && (
        <div className="space-y-6 animate-pulse">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-32 bg-slate-200/70 rounded-2xl" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 h-72 bg-slate-200/70 rounded-2xl" />
            <div className="h-72 bg-slate-200/70 rounded-2xl" />
          </div>
        </div>
      )}

      {/* Actual Data Metrics */}
      {!loading && summary && (
        <>
          {/* Top 3 Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
            {/* Total Complaints */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs hover:shadow-md transition-shadow relative overflow-hidden group">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-slate-500">Total Submitted</span>
                <div className="w-10 h-10 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Layers size={20} />
                </div>
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-extrabold text-slate-900 tracking-tight">
                  {summary.total_complaints}
                </span>
                <span className="text-xs text-slate-400">Total campus tickets</span>
              </div>
            </div>

            {/* Pending Complaints */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs hover:shadow-md transition-shadow relative overflow-hidden group">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-slate-500">Pending Review & Action</span>
                <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Clock size={20} />
                </div>
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-extrabold text-amber-600 tracking-tight">
                  {summary.pending_complaints}
                </span>
                <span className="text-xs text-slate-400">Submitted / In progress</span>
              </div>
            </div>

            {/* Resolved Complaints */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs hover:shadow-md transition-shadow relative overflow-hidden group">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-slate-500">Resolved Complaints</span>
                <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <CheckCircle2 size={20} />
                </div>
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-3xl font-extrabold text-emerald-600 tracking-tight">
                  {summary.resolved_complaints}
                </span>
                <span className="text-xs text-slate-400">Successfully closed</span>
              </div>
            </div>
          </div>

          {/* Analytics Breakdown Row: Categories & Priority Distribution */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Category-Wise Breakdown */}
            <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">Category-Wise Breakdown</h2>
                  <p className="text-xs text-slate-500">
                    Complaints mapped across campus facilities by ML pipeline
                  </p>
                </div>
                <button
                  onClick={() => fetchSummary(true)}
                  disabled={isRefreshing}
                  className="p-2 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
                  title="Refresh statistics"
                >
                  <RefreshCw size={16} className={isRefreshing ? 'animate-spin' : ''} />
                </button>
              </div>

              {Object.keys(summary.category_wise_counts || {}).length === 0 ? (
                <div className="py-12 text-center text-slate-400 text-sm">
                  No category data recorded yet. Submit your first complaint above!
                </div>
              ) : (
                <div className="space-y-3 pt-2">
                  {Object.entries(summary.category_wise_counts).map(([cat, count]) => {
                    const percentage = summary.total_complaints > 0
                      ? Math.round((count / summary.total_complaints) * 100)
                      : 0;

                    return (
                      <div key={cat} className="space-y-1">
                        <div className="flex items-center justify-between text-xs sm:text-sm">
                          <span className="font-medium text-slate-700">{cat}</span>
                          <span className="font-semibold text-slate-900">
                            {count} <span className="text-slate-400 font-normal">({percentage}%)</span>
                          </span>
                        </div>
                        <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                          <div
                            className="bg-brand-600 h-full rounded-full transition-all duration-500"
                            style={{ width: `${percentage}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Priority-Wise Distribution */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-xs space-y-4 flex flex-col justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Priority Levels</h2>
                <p className="text-xs text-slate-500">
                  ML Logistic Regression urgency evaluation
                </p>

                <div className="mt-6 space-y-4">
                  {/* High */}
                  <div className="p-3.5 rounded-xl bg-rose-50/70 border border-rose-100 flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-lg bg-rose-600 text-white flex items-center justify-center">
                        <Flame size={16} />
                      </div>
                      <div>
                        <div className="font-bold text-sm text-slate-900">High Urgency</div>
                        <div className="text-xs text-rose-600 font-medium">Immediate hazards / outages</div>
                      </div>
                    </div>
                    <span className="text-xl font-extrabold text-rose-700">
                      {summary.priority_wise_counts?.High || 0}
                    </span>
                  </div>

                  {/* Medium */}
                  <div className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-100 flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-lg bg-amber-500 text-white flex items-center justify-center">
                        <Activity size={16} />
                      </div>
                      <div>
                        <div className="font-bold text-sm text-slate-900">Medium Urgency</div>
                        <div className="text-xs text-amber-600 font-medium">Classroom / facility bugs</div>
                      </div>
                    </div>
                    <span className="text-xl font-extrabold text-amber-700">
                      {summary.priority_wise_counts?.Medium || 0}
                    </span>
                  </div>

                  {/* Low */}
                  <div className="p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-100 flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-lg bg-emerald-600 text-white flex items-center justify-center">
                        <CheckCircle2 size={16} />
                      </div>
                      <div>
                        <div className="font-bold text-sm text-slate-900">Low Urgency</div>
                        <div className="text-xs text-emerald-600 font-medium">General feedback / requests</div>
                      </div>
                    </div>
                    <span className="text-xl font-extrabold text-emerald-700">
                      {summary.priority_wise_counts?.Low || 0}
                    </span>
                  </div>
                </div>
              </div>

              <div className="pt-4 border-t border-slate-100 text-[11px] text-slate-400">
                AI predictions assist facility triage. Final review is conducted by campus administration.
              </div>
            </div>
          </div>

          {/* Recent Complaints Section */}
          <section className="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Recently Submitted Complaints</h2>
                <p className="text-xs text-slate-500">Live feed from SQLite database</p>
              </div>
              <Link
                to="/history"
                className="text-xs font-semibold text-brand-600 hover:text-brand-700 flex items-center gap-1 transition-colors"
              >
                <span>View Full History</span>
                <ArrowRight size={14} />
              </Link>
            </div>

            {summary.recent_complaints && summary.recent_complaints.length > 0 ? (
              <div className="divide-y divide-slate-100">
                {summary.recent_complaints.map((item) => (
                  <div
                    key={item.complaint_id}
                    className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50/80 transition-colors"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                          {item.complaint_id}
                        </span>
                        <PriorityBadge priority={item.priority} size="sm" short />
                        <StatusBadge status={item.current_status} size="sm" />
                      </div>
                      <div className="text-sm font-semibold text-slate-800">
                        {item.category}
                        <span className="font-normal text-slate-400"> → {item.suggested_department}</span>
                      </div>
                      <div className="text-xs text-slate-400">
                        Submitted: {item.submission_date}
                      </div>
                    </div>

                    <div className="shrink-0 flex items-center gap-2">
                      <Link
                        to={`/track?id=${encodeURIComponent(item.complaint_id)}`}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-brand-600 hover:text-brand-700 bg-brand-50 hover:bg-brand-100 border border-brand-200 transition-colors"
                      >
                        <Search size={13} />
                        <span>Track Status</span>
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="py-12 text-center text-slate-400 text-sm">
                No recent complaints found.
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
