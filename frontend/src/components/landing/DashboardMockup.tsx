import {
  Briefcase,
  ClipboardCheck,
  FileText,
  LayoutDashboard,
  Plus,
  ScrollText,
  Search,
  Settings,
  Users,
} from 'lucide-react';
import { Logo } from './ui';

const nav = [
  { label: 'Overview', icon: LayoutDashboard, active: true },
  { label: 'Jobs', icon: Briefcase },
  { label: 'Candidates', icon: Users },
  { label: 'Review queue', icon: ClipboardCheck, badge: '9' },
  { label: 'Audit log', icon: ScrollText },
  { label: 'Settings', icon: Settings },
];

const stats = [
  { label: 'Open roles', value: '6', hint: '2 closing this week' },
  { label: 'Candidates interviewed', value: '142', hint: 'Last 30 days' },
  { label: 'Average rubric score', value: '3.8', suffix: '/5', hint: 'Across all roles' },
  { label: 'Awaiting human review', value: '9', hint: 'Oldest: 6 hours' },
];

const competencies = [
  { label: 'System design', value: 82 },
  { label: 'Communication', value: 76 },
  { label: 'Problem solving', value: 71 },
  { label: 'Ownership (culture)', value: 88 },
  { label: 'Collaboration (culture)', value: 79 },
];

const candidates = [
  { name: 'Amara Okafor', role: 'Senior Backend Engineer', score: '4.4', status: 'Advance', tone: 'good' },
  { name: 'Daniel Mekonnen', role: 'Senior Backend Engineer', score: '3.1', status: 'Needs review', tone: 'review' },
  { name: 'Priya Natarajan', role: 'Product Designer', score: '4.1', status: 'Advance', tone: 'good' },
  { name: 'Lucas Ferreira', role: 'Data Analyst', score: '—', status: 'In progress', tone: 'neutral' },
] as const;

const toneClass = {
  good: 'bg-emerald-50 text-emerald-700',
  review: 'bg-amber-50 text-amber-700',
  neutral: 'bg-slate-100 text-slate-600',
};

function initials(name: string) {
  return name
    .split(' ')
    .map((part) => part[0])
    .join('');
}

export function DashboardMockup() {
  return (
    <div className="overflow-hidden rounded-2xl border border-white/70 bg-white shadow-[0_30px_80px_-20px_rgba(14,79,92,0.35)]">
      <div className="flex">
        {/* Sidebar */}
        <aside className="hidden w-52 shrink-0 flex-col border-r border-slate-100 bg-[#FAFCFC] p-4 md:flex">
          <div className="scale-90 origin-left">
            <Logo />
          </div>
          <button className="mt-5 flex items-center justify-center gap-1.5 rounded-lg bg-[#0E4F5C] py-2 text-xs font-semibold text-white">
            <Plus className="h-3.5 w-3.5" /> New job
          </button>
          <div className="mt-3 flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-[11px] text-slate-400">
            <Search className="h-3 w-3" /> Search candidates
          </div>
          <nav className="mt-4 space-y-0.5">
            {nav.map(({ label, icon: Icon, active, badge }) => (
              <div
                key={label}
                className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[12px] ${
                  active ? 'bg-[#E3F6F4] font-semibold text-[#0E4F5C]' : 'text-slate-500'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span className="flex-1">{label}</span>
                {badge && (
                  <span className="rounded-full bg-[#1FB5AD] px-1.5 text-[10px] font-semibold text-white">{badge}</span>
                )}
              </div>
            ))}
          </nav>
          <div className="mt-auto rounded-xl border border-[#D7ECEA] bg-gradient-to-br from-[#E9F8F6] to-white p-3">
            <p className="text-[11px] font-semibold text-[#0E4F5C]">Acme Hiring</p>
            <p className="mt-0.5 text-[10px] text-slate-500">4 members · Admin</p>
          </div>
        </aside>

        {/* Main */}
        <div className="min-w-0 flex-1 p-4 sm:p-5">
          <div className="flex items-center justify-between">
            <p className="text-[12px] text-slate-500">
              Welcome back, <span className="font-semibold text-[#0F1B1F]">Hana</span>
            </p>
            <div className="flex items-center gap-2">
              <span className="hidden rounded-full border border-slate-200 px-2.5 py-1 text-[10px] font-medium text-slate-500 sm:inline">
                Sample data
              </span>
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-[#3DD6D0] to-[#0E4F5C] text-[10px] font-bold text-white">
                HT
              </span>
            </div>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#D7ECEA] bg-gradient-to-r from-[#EFFAF9] to-white px-4 py-3">
            <div>
              <p className="text-[13px] font-semibold text-[#0F1B1F]">Senior Backend Engineer is live</p>
              <p className="text-[11px] text-slate-500">Interview plan built from 7 requirements and 3 culture values</p>
            </div>
            <span className="rounded-lg bg-[#0E4F5C] px-3 py-1.5 text-[11px] font-semibold text-white">Invite candidates</span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2.5 lg:grid-cols-4">
            {stats.map((s) => (
              <div key={s.label} className="rounded-xl border border-slate-100 p-3">
                <p className="text-[10.5px] font-medium text-slate-500">{s.label}</p>
                <p className="mt-1 text-xl font-bold text-[#0F1B1F]">
                  {s.value}
                  {s.suffix && <span className="text-xs font-semibold text-slate-400">{s.suffix}</span>}
                </p>
                <p className="text-[10px] text-[#1FB5AD]">{s.hint}</p>
              </div>
            ))}
          </div>

          <div className="mt-3 grid gap-2.5 lg:grid-cols-5">
            <div className="rounded-xl border border-slate-100 p-3.5 lg:col-span-2">
              <div className="flex items-center justify-between">
                <p className="text-[12px] font-semibold text-[#0F1B1F]">Competency coverage</p>
                <span className="text-[10px] text-slate-400">All roles</span>
              </div>
              <div className="mt-3 space-y-2.5">
                {competencies.map((c) => (
                  <div key={c.label}>
                    <div className="flex justify-between text-[10.5px]">
                      <span className="text-slate-600">{c.label}</span>
                      <span className="font-semibold text-[#0F1B1F]">{c.value}%</span>
                    </div>
                    <div className="mt-1 h-1.5 rounded-full bg-slate-100">
                      <div
                        className="h-1.5 rounded-full bg-gradient-to-r from-[#1FB5AD] to-[#3DD6D0]"
                        style={{ width: `${c.value}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 p-3.5 lg:col-span-3">
              <div className="flex items-center justify-between">
                <p className="text-[12px] font-semibold text-[#0F1B1F]">Recent interviews</p>
                <span className="flex items-center gap-1 text-[10px] text-slate-400">
                  <FileText className="h-3 w-3" /> Evidence attached
                </span>
              </div>
              <div className="mt-2 divide-y divide-slate-100">
                {candidates.map((c) => (
                  <div key={c.name} className="flex items-center gap-2.5 py-2">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#E3F6F4] text-[10px] font-bold text-[#0E4F5C]">
                      {initials(c.name)}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[11.5px] font-semibold text-[#0F1B1F]">{c.name}</p>
                      <p className="truncate text-[10px] text-slate-500">{c.role}</p>
                    </div>
                    <span className="w-8 text-right text-[11.5px] font-bold text-[#0F1B1F]">{c.score}</span>
                    <span className={`w-[78px] rounded-full py-0.5 text-center text-[10px] font-semibold ${toneClass[c.tone]}`}>
                      {c.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
