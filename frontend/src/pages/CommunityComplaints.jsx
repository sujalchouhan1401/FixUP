import React, { useState, useEffect, useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  ThumbsUp,
  Search,
  Filter,
  RefreshCw,
  AlertCircle,
  ExternalLink,
  Flame,
  Building,
  Calendar,
  RotateCcw,
  Sparkles,
  CheckCircle,
} from 'lucide-react';
import api from '../services/api';
import StatusBadge from '../components/StatusBadge';
import PriorityBadge from '../components/PriorityBadge';

export default function CommunityComplaints() {
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [votingMap, setVotingMap] = useState({}); // complaint_id -> boolean
  const [voteFeedback, setVoteFeedback] = useState(null); // toast message

  // Filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('ALL');
  const [selectedStatus, setSelectedStatus] = useState('ALL');
  const [activeTab, setActiveTab] = useState('ALL'); // 'ALL', 'High', 'Medium', 'Low'

  const fetchCommunityComplaints = async (showRefresh = false) => {
    if (showRefresh) setIsRefreshing(true);
    try {
      setError(null);
      const res = await api.getCommunityComplaints();
      const list = Array.isArray(res) ? res : (res?.complaints || []);
      setComplaints(list);
    } catch (err) {
      setError(err.message || 'Failed to load community complaints.');
    } finally {
      setLoading(false);
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchCommunityComplaints();
  }, []);

  // Compute categories list for dropdown
  const categoriesList = useMemo(() => {
    const set = new Set();
    complaints.forEach((c) => {
      if (c.category || c.predicted_category) {
        set.add(c.category || c.predicted_category);
      }
    });
    return Array.from(set).sort();
  }, [complaints]);

  // Handle voting / unvoting with optimistic UI update
  const handleToggleVote = async (complaint) => {
    const complaintId = complaint.complaint_id;
    if (complaint.current_status === 'Resolved' || complaint.current_status === 'Rejected') {
      return;
    }
    if (votingMap[complaintId]) return;

    const previouslyVoted = Boolean(complaint.has_voted);
    const prevCount = complaint.upvotes_count || 0;
    const newCount = previouslyVoted ? Math.max(0, prevCount - 1) : prevCount + 1;

    // Optimistic state update
    setComplaints((prev) =>
      prev.map((c) =>
        c.complaint_id === complaintId
          ? { ...c, has_voted: !previouslyVoted, upvotes_count: newCount }
          : c
      )
    );

    setVotingMap((prev) => ({ ...prev, [complaintId]: true }));

    try {
      if (previouslyVoted) {
        const res = await api.unvoteComplaint(complaintId);
        setComplaints((prev) =>
          prev.map((c) =>
            c.complaint_id === complaintId
              ? { ...c, has_voted: false, upvotes_count: res.upvotes_count }
              : c
          )
        );
        showToast('Upvote removed.');
      } else {
        const res = await api.voteComplaint(complaintId);
        setComplaints((prev) =>
          prev.map((c) =>
            c.complaint_id === complaintId
              ? { ...c, has_voted: true, upvotes_count: res.upvotes_count }
              : c
          )
        );
        showToast('Upvote recorded! Thanks for your input.');
      }
    } catch (err) {
      // Revert on error
      setComplaints((prev) =>
        prev.map((c) =>
          c.complaint_id === complaintId
            ? { ...c, has_voted: previouslyVoted, upvotes_count: prevCount }
            : c
        )
      );
      showToast(err.message || 'Failed to update vote. Please try again.', true);
    } finally {
      setVotingMap((prev) => ({ ...prev, [complaintId]: false }));
    }
  };

  const showToast = (message, isError = false) => {
    setVoteFeedback({ message, isError });
    setTimeout(() => {
      setVoteFeedback(null);
    }, 3500);
  };

  // Filter complaints based on search query, category, status, and tab
  const filteredComplaints = useMemo(() => {
    return complaints.filter((c) => {
      const q = searchQuery.toLowerCase().trim();
      const id = (c.complaint_id || '').toLowerCase();
      const text = (c.complaint_text || '').toLowerCase();
      const cat = (c.category || c.predicted_category || '').toLowerCase();
      const dept = (c.suggested_department || '').toLowerCase();

      // Search match
      const matchesSearch =
        !q ||
        id.includes(q) ||
        text.includes(q) ||
        cat.includes(q) ||
        dept.includes(q);

      // Category match
      const matchesCategory =
        selectedCategory === 'ALL' ||
        (c.category || c.predicted_category) === selectedCategory;

      // Status match
      const matchesStatus =
        selectedStatus === 'ALL' || c.current_status === selectedStatus;

      // Tab match
      const priorityCap = (c.priority || c.predicted_priority || '').trim();
      const matchesTab =
        activeTab === 'ALL' ||
        priorityCap.toLowerCase() === activeTab.toLowerCase();

      return matchesSearch && matchesCategory && matchesStatus && matchesTab;
    });
  }, [complaints, searchQuery, selectedCategory, selectedStatus, activeTab]);

  // Group filtered complaints by priority
  const highPriorityList = useMemo(
    () =>
      filteredComplaints.filter(
        (c) => (c.priority || c.predicted_priority || '').toLowerCase() === 'high'
      ),
    [filteredComplaints]
  );

  const mediumPriorityList = useMemo(
    () =>
      filteredComplaints.filter(
        (c) => (c.priority || c.predicted_priority || '').toLowerCase() === 'medium'
      ),
    [filteredComplaints]
  );

  const lowPriorityList = useMemo(
    () =>
      filteredComplaints.filter(
        (c) => (c.priority || c.predicted_priority || '').toLowerCase() === 'low'
      ),
    [filteredComplaints]
  );

  const resetFilters = () => {
    setSearchQuery('');
    setSelectedCategory('ALL');
    setSelectedStatus('ALL');
    setActiveTab('ALL');
  };

  // Card component for rendering a single complaint
  const ComplaintCard = ({ complaint }) => {
    const isVoted = Boolean(complaint.has_voted);
    const isVoting = Boolean(votingMap[complaint.complaint_id]);
    const isClosed =
      complaint.current_status === 'Resolved' ||
      complaint.current_status === 'Rejected';

    return (
      <div className="bg-white rounded-2xl border border-slate-200/90 hover:border-slate-300 shadow-xs hover:shadow-md transition-all p-5 flex flex-col justify-between group">
        <div className="space-y-3">
          {/* Top meta row */}
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-2">
              <span className="font-mono text-xs sm:text-sm font-bold text-slate-900 bg-slate-100 px-2 py-0.5 rounded-lg border border-slate-200">
                {complaint.complaint_id}
              </span>
              {complaint.priority_group_rank && (
                <span className="text-[11px] font-semibold text-brand-700 bg-brand-50 border border-brand-200 px-2 py-0.5 rounded-full flex items-center gap-1">
                  <Flame size={12} className="text-brand-600" />
                  {complaint.priority_group_rank}
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <PriorityBadge
                priority={complaint.priority || complaint.predicted_priority}
                size="sm"
                short
              />
              <StatusBadge status={complaint.current_status} size="sm" />
            </div>
          </div>

          {/* Complaint Text */}
          <p className="text-slate-800 text-sm leading-relaxed line-clamp-3">
            {complaint.complaint_text}
          </p>

          {/* Department and Category */}
          <div className="flex items-center gap-3 text-xs text-slate-500 pt-1 flex-wrap">
            <span className="inline-flex items-center gap-1 bg-slate-50 px-2 py-1 rounded-md border border-slate-100 font-medium text-slate-700">
              <Building size={13} className="text-slate-400" />
              {complaint.suggested_department}
            </span>
            <span className="inline-flex items-center gap-1 text-slate-500">
              <span className="w-1.5 h-1.5 rounded-full bg-slate-300" />
              {complaint.category || complaint.predicted_category}
            </span>
            <span className="inline-flex items-center gap-1 text-slate-400 text-[11px]">
              <Calendar size={12} />
              {complaint.submission_date || complaint.created_at}
            </span>
          </div>
        </div>

        {/* Action Row */}
        <div className="mt-5 pt-3.5 border-t border-slate-100 flex items-center justify-between gap-3">
          {/* Upvote Button */}
          <button
            onClick={() => handleToggleVote(complaint)}
            disabled={isClosed || isVoting}
            title={
              isClosed
                ? `Voting closed (${complaint.current_status})`
                : isVoted
                ? 'Click to remove your upvote'
                : 'Click to upvote this issue'
            }
            className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold transition-all cursor-pointer ${
              isClosed
                ? 'bg-slate-100 text-slate-400 border border-slate-200 cursor-not-allowed opacity-75'
                : isVoted
                ? 'bg-brand-600 text-white shadow-xs shadow-brand-500/30 hover:bg-brand-700 active:scale-95'
                : 'bg-slate-100 hover:bg-brand-50 text-slate-700 hover:text-brand-700 border border-slate-200/80 hover:border-brand-300 active:scale-95'
            }`}
          >
            <ThumbsUp
              size={15}
              className={`${
                isVoted ? 'fill-current text-white' : 'text-slate-500 group-hover:text-brand-600'
              } ${isVoting ? 'animate-bounce' : ''}`}
            />
            <span>
              {complaint.upvotes_count ?? 0}{' '}
              {(complaint.upvotes_count ?? 0) === 1 ? 'Vote' : 'Votes'}
            </span>
            {isVoted && !isClosed && (
              <span className="text-[10px] bg-white/20 text-white px-1.5 py-0.5 rounded-md uppercase font-bold tracking-wider">
                Voted
              </span>
            )}
          </button>

          {/* Track Link */}
          <Link
            to={`/track?id=${encodeURIComponent(complaint.complaint_id)}`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-brand-600 transition-colors"
          >
            <span>Track Issue</span>
            <ExternalLink size={13} />
          </Link>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Toast Notification */}
      {voteFeedback && (
        <div
          className={`fixed bottom-6 right-6 z-50 px-4 py-3 rounded-xl shadow-lg border flex items-center gap-2.5 transition-all text-xs sm:text-sm font-semibold ${
            voteFeedback.isError
              ? 'bg-rose-50 text-rose-800 border-rose-200'
              : 'bg-emerald-50 text-emerald-900 border-emerald-200'
          }`}
        >
          {voteFeedback.isError ? (
            <AlertCircle size={16} className="text-rose-600 shrink-0" />
          ) : (
            <CheckCircle size={16} className="text-emerald-600 shrink-0" />
          )}
          <span>{voteFeedback.message}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
              Community Voice
            </h1>
            <span className="text-xs font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-brand-100 text-brand-800 border border-brand-200">
              Smart Prioritization
            </span>
          </div>
          <p className="mt-1 text-slate-500 text-sm">
            Upvote campus issues to amplify student concerns and influence resolution priorities.
          </p>
        </div>

        <button
          onClick={() => fetchCommunityComplaints(true)}
          disabled={isRefreshing}
          className="self-start sm:self-auto inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white hover:bg-slate-100 text-slate-700 text-sm font-semibold border border-slate-200 shadow-xs transition-colors cursor-pointer"
        >
          <RefreshCw size={15} className={isRefreshing ? 'animate-spin' : ''} />
          <span>Refresh Feed</span>
        </button>
      </div>

      {/* AI Smart Priority Explainer Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-brand-50 via-indigo-50/60 to-purple-50/40 p-4 sm:p-5 border border-brand-200/80 shadow-xs flex items-start gap-3.5">
        <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center shrink-0 mt-0.5 shadow-sm">
          <Sparkles size={18} />
        </div>
        <div className="space-y-1 text-xs sm:text-sm text-slate-700">
          <div className="font-bold text-slate-900 flex items-center gap-2">
            <span>How Smart Priority Ranking Works</span>
          </div>
          <p className="text-slate-600 leading-relaxed">
            Our AI model determines the objective urgency tier (<strong>High</strong>,{' '}
            <strong>Medium</strong>, or <strong>Low</strong>). Student upvotes dynamically rank
            complaints <em>within</em> each tier so urgent issues are never superseded, while the
            most community-backed problems rise to the top of their group.
          </p>
        </div>
      </div>

      {/* Error state */}
      {error && (
        <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start gap-3">
          <AlertCircle className="shrink-0 mt-0.5" size={18} />
          <div className="flex-1 text-sm">{error}</div>
          <button
            onClick={() => fetchCommunityComplaints(true)}
            className="text-xs font-semibold px-3 py-1 bg-rose-100 rounded-lg hover:bg-rose-200 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {/* Filters Toolbar */}
      <div className="bg-white p-4 sm:p-5 rounded-2xl border border-slate-200/80 shadow-xs space-y-4">
        {/* Priority Tabs */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 sm:pb-0">
          <button
            onClick={() => setActiveTab('ALL')}
            className={`px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap cursor-pointer ${
              activeTab === 'ALL'
                ? 'bg-slate-900 text-white shadow-xs'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200/80'
            }`}
          >
            All Tiers ({complaints.length})
          </button>
          <button
            onClick={() => setActiveTab('High')}
            className={`px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap cursor-pointer ${
              activeTab === 'High'
                ? 'bg-rose-600 text-white shadow-xs'
                : 'bg-rose-50 text-rose-700 hover:bg-rose-100'
            }`}
          >
            High Urgency ({complaints.filter((c) => (c.priority || c.predicted_priority || '').toLowerCase() === 'high').length})
          </button>
          <button
            onClick={() => setActiveTab('Medium')}
            className={`px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap cursor-pointer ${
              activeTab === 'Medium'
                ? 'bg-amber-600 text-white shadow-xs'
                : 'bg-amber-50 text-amber-700 hover:bg-amber-100'
            }`}
          >
            Medium Urgency ({complaints.filter((c) => (c.priority || c.predicted_priority || '').toLowerCase() === 'medium').length})
          </button>
          <button
            onClick={() => setActiveTab('Low')}
            className={`px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap cursor-pointer ${
              activeTab === 'Low'
                ? 'bg-emerald-600 text-white shadow-xs'
                : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
            }`}
          >
            Low Urgency ({complaints.filter((c) => (c.priority || c.predicted_priority || '').toLowerCase() === 'low').length})
          </button>
        </div>

        {/* Search & Select dropdowns */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 border-t border-slate-100">
          <div className="relative">
            <Search size={16} className="absolute left-3.5 top-3 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search keyword, ID, department..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-xs sm:text-sm focus:border-brand-500 focus:ring-2 focus:ring-brand-500/10 outline-hidden"
            />
          </div>

          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs sm:text-sm bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-500/10 outline-hidden text-slate-700"
          >
            <option value="ALL">All Categories</option>
            {categoriesList.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <select
            value={selectedStatus}
            onChange={(e) => setSelectedStatus(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs sm:text-sm bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-500/10 outline-hidden text-slate-700"
          >
            <option value="ALL">All Statuses</option>
            <option value="Submitted">Submitted</option>
            <option value="Under Review">Under Review</option>
            <option value="In Progress">In Progress</option>
            <option value="Resolved">Resolved</option>
            <option value="Rejected">Rejected</option>
          </select>
        </div>

        {/* Reset info */}
        {(searchQuery || selectedCategory !== 'ALL' || selectedStatus !== 'ALL' || activeTab !== 'ALL') && (
          <div className="flex items-center justify-between text-xs text-slate-500 pt-2 border-t border-slate-100">
            <span>Showing {filteredComplaints.length} of {complaints.length} complaints</span>
            <button
              onClick={resetFilters}
              className="inline-flex items-center gap-1 text-brand-600 hover:text-brand-700 font-semibold cursor-pointer"
            >
              <RotateCcw size={13} />
              <span>Reset Filters</span>
            </button>
          </div>
        )}
      </div>

      {/* Main Content Area */}
      {loading ? (
        <div className="p-16 bg-white rounded-2xl border border-slate-200 text-center space-y-3">
          <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs text-slate-400">Loading community issues...</p>
        </div>
      ) : filteredComplaints.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-16 text-center space-y-3">
          <div className="w-12 h-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mx-auto">
            <ThumbsUp size={24} />
          </div>
          <h3 className="font-bold text-slate-800 text-base">No complaints found</h3>
          <p className="text-xs text-slate-400 max-w-sm mx-auto">
            {searchQuery || selectedCategory !== 'ALL' || selectedStatus !== 'ALL' || activeTab !== 'ALL'
              ? 'No tickets match your filter criteria. Try adjusting or clearing filters.'
              : 'No complaints are currently available for community review.'}
          </p>
        </div>
      ) : (
        <div className="space-y-8">
          {/* High Priority Group */}
          {(activeTab === 'ALL' || activeTab === 'High') && highPriorityList.length > 0 && (
            <section className="space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-rose-200">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-rose-500 animate-pulse" />
                  <h2 className="text-lg font-bold text-rose-950 flex items-center gap-2">
                    <span>High Urgency Issues</span>
                    <span className="text-xs bg-rose-100 text-rose-800 font-semibold px-2 py-0.5 rounded-full">
                      {highPriorityList.length}
                    </span>
                  </h2>
                </div>
                <span className="text-xs text-slate-500 hidden sm:inline">
                  Sorted by student upvotes (Ranked within High Priority)
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {highPriorityList.map((complaint) => (
                  <ComplaintCard key={complaint.complaint_id} complaint={complaint} />
                ))}
              </div>
            </section>
          )}

          {/* Medium Priority Group */}
          {(activeTab === 'ALL' || activeTab === 'Medium') && mediumPriorityList.length > 0 && (
            <section className="space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-amber-200">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-amber-500" />
                  <h2 className="text-lg font-bold text-amber-950 flex items-center gap-2">
                    <span>Medium Urgency Issues</span>
                    <span className="text-xs bg-amber-100 text-amber-800 font-semibold px-2 py-0.5 rounded-full">
                      {mediumPriorityList.length}
                    </span>
                  </h2>
                </div>
                <span className="text-xs text-slate-500 hidden sm:inline">
                  Sorted by student upvotes (Ranked within Medium Priority)
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {mediumPriorityList.map((complaint) => (
                  <ComplaintCard key={complaint.complaint_id} complaint={complaint} />
                ))}
              </div>
            </section>
          )}

          {/* Low Priority Group */}
          {(activeTab === 'ALL' || activeTab === 'Low') && lowPriorityList.length > 0 && (
            <section className="space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-emerald-200">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-emerald-500" />
                  <h2 className="text-lg font-bold text-emerald-950 flex items-center gap-2">
                    <span>Low Urgency Issues</span>
                    <span className="text-xs bg-emerald-100 text-emerald-800 font-semibold px-2 py-0.5 rounded-full">
                      {lowPriorityList.length}
                    </span>
                  </h2>
                </div>
                <span className="text-xs text-slate-500 hidden sm:inline">
                  Sorted by student upvotes (Ranked within Low Priority)
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {lowPriorityList.map((complaint) => (
                  <ComplaintCard key={complaint.complaint_id} complaint={complaint} />
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
