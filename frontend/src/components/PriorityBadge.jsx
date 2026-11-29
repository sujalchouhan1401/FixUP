import React from 'react';
import { AlertTriangle, Flame, Info } from 'lucide-react';

const priorityConfig = {
  'High': {
    bg: 'bg-rose-50 text-rose-700 border-rose-200',
    icon: Flame,
    label: 'High Priority',
  },
  'Medium': {
    bg: 'bg-amber-50 text-amber-700 border-amber-200',
    icon: AlertTriangle,
    label: 'Medium Priority',
  },
  'Low': {
    bg: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    icon: Info,
    label: 'Low Priority',
  },
};

export default function PriorityBadge({ priority, short = false, size = 'md' }) {
  const config = priorityConfig[priority] || {
    bg: 'bg-slate-100 text-slate-700 border-slate-200',
    icon: Info,
    label: priority || 'Normal',
  };

  const Icon = config.icon;
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs sm:text-sm';
  const iconSize = size === 'sm' ? 12 : 14;

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-semibold rounded-md border ${config.bg} ${sizeClasses}`}
    >
      <Icon size={iconSize} className="shrink-0" />
      {short ? priority : config.label}
    </span>
  );
}
