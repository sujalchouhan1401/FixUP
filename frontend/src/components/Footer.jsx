import React from 'react';
import { Sparkles, ShieldCheck, Heart } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white/60 py-8 text-sm text-slate-500">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-center sm:text-left">
        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded-lg bg-brand-600 flex items-center justify-center text-white">
            <Sparkles size={13} />
          </div>
          <span className="font-bold text-slate-900">FixUp</span>
          <span className="text-slate-400">•</span>
          <span>Campus Complaint Prioritization Platform</span>
        </div>

        <div className="flex items-center gap-4 text-xs text-slate-500">
          <span className="flex items-center gap-1.5">
            <ShieldCheck size={14} className="text-emerald-600" />
            No Student Login Required (Public Prototype)
          </span>
          <span className="hidden md:inline text-slate-300">|</span>
          <span className="hidden md:inline">Powered by Scikit-Learn TF-IDF & Flask</span>
        </div>
      </div>
    </footer>
  );
}
