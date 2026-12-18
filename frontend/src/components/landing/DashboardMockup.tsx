import {
  Briefcase,
  ClipboardCheck,
  FileText,
  LayoutDashboard,
  Lock,
  Plus,
  ScrollText,
  Search,
  Settings,
  Sparkles,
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
  { label: 'Interviews completed', value: '142', hint: 'Last 30 days' },
  { label: 'Avg. rubric score', value: '3.8', suffix: '/5', hint: 'Across all roles' },
  { label: 'Awaiting review', value: '9', hint: 'Oldest 6h ago' },
];

const competencies = [
  { label: 'System design', value: 82 },
  { label: 'Communication', value: 76 },
  { label: 'Problem solving', value: 71 },
  { label: 'Ownership', value: 88, culture: true },
  { label: 'Collaboration', value: 79, culture: true },
];

const candidates = [
  { name: 'Amara Okafor', role: 'Senior Backend Engineer', score: '4.4', status: 'Advance', tone: 'good' },
  { name: 'Daniel Mekonnen', role: 'Senior Backend Engineer', score: '3.1', status: 'Review', tone: 'review' },
  { name: 'Priya Natarajan', role: 'Product Designer', score: '4.1', status: 'Advance', tone: 'good' },
  { name: 'Lucas Ferreira', role: 'Data Analyst', score: '—', status: 'Live', tone: 'live' },
] as const;

const toneClass = {
  good: 'bg-emerald-50 text-emerald-700 ring-emerald-600/15',
  review: 'bg-amber-50 text-amber-700 ring-amber-600/15',
  live: 'bg-brand-mist text-brand-text ring-brand/20',
};

const initials = (name: string) =>
  name
    .split(' ')
    .map((part) => part[0])
    .join('');

export function DashboardMockup() {
  return (
    <div
      role="img"
      aria-label="Recruiter dashboard with sample data: open roles, completed interviews, average rubric score, a review queue, competency coverage and recent candidates."
      className="overflow-hidden rounded-2xl bg-white shadow-[0_40px_100px_-30px_rgba(8,54,64,0.55),0_0_0_1px_rgba(255,255,255,0.6)]"
    >
      <div aria-hidden className="select-none">
        {/* Browser chrome */}
        <div className="flex items-center gap-3 border-b border-slate-100 bg-[#FBFCFC] px-4 py-2.5">
          <div className="flex gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-slate-200" />
            <span className="h-2.5 w-2.5 rounded-full bg-slate-200" />
            <span className="h-2.5 w-2.5 rounded-full bg-slate-200" />
          </div>
          <div className="mx-auto flex items-center gap-1.5 rounded-md bg-white px-3 py-1 text-[10.5px] text-slate-400 ring-1 ring-slate-100">
            <Lock className="h-2.5 w-2.5" /> app.interviewme.ai/acme
          </div>
          <span className="w-10" />
        </div>

        <div className="flex">
          {/* Sidebar */}
          <aside className="hidden w-52 shrink-0 flex-col border-r border-slate-100 bg-[#FBFCFC] p-4 md:flex">
            <div className="origin-left scale-90">
              <Logo />
            </div>
            <div className="mt-5 flex items-center justify-center gap-1.5 rounded-lg bg-brand-deep py-2 text-[11.5px] font-semibold text-white">
              <Plus className="h-3.5 w-3.5" /> New job
            </div>
            <div className="mt-2.5 flex items-center gap-2 rounded-lg bg-white px-2.5 py-1.5 text-[11px] text-slate-400 ring-1 ring-slate-200/70">
              <Search className="h-3 w-3" /> Search
              <span className="ml-auto rounded bg-slate-100 px-1 text-[9px] font-medium">⌘K</span>
            </div>
            <div className="mt-4 space-y-0.5">
              {nav.map(({ label, icon: Icon, active, badge }) => (
                <div
                  key={label}
                  className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[11.5px] ${
                    active ? 'bg-brand-mist font-semibold text-brand-deep' : 'text-slate-500'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span className="flex-1">{label}</span>
                  {badge && (
                    <span className="rounded-full bg-brand-deep px-1.5 text-[9.5px] font-semibold tabular-nums text-white">
                      {badge}
                    </span>
                  )}
                </div>
              ))}
            </div>
            <div className="mt-auto flex items-center gap-2 rounded-xl bg-white p-2.5 ring-1 ring-slate-100">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-amber-400 to-orange-500 text-[10px] font-bold text-white">
                A
              </span>
              <div>
                <p className="text-[11px] font-semibold text-brand-ink">Acme Hiring</p>
                <p className="text-[9.5px] text-slate-500">4 members</p>
              </div>
            </div>
          </aside>

          {/* Main */}
          <div className="min-w-0 flex-1 p-4 sm:p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[10.5px] text-slate-500">Good morning, Hana</p>
                <p className="text-[15px] font-bold tracking-tight text-brand-ink">Hiring overview</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="hidden rounded-full bg-slate-50 px-2.5 py-1 text-[9.5px] font-medium text-slate-500 ring-1 ring-slate-200/70 sm:inline">
                  Sample data
                </span>
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-brand-bright to-brand-deep text-[10px] font-bold text-white">
                  HT
                </span>
              </div>
            </div>

            <div className="mt-3.5 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-gradient-to-r from-brand-deep to-[#0F6470] px-4 py-3">
              <div className="flex items-center gap-3">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/10">
                  <Sparkles className="h-4 w-4 text-brand-bright" />
                </span>
                <div>
                  <p className="text-[12px] font-semibold text-white">Senior Backend Engineer is live</p>
                  <p className="text-[10.5px] text-white/65">Plan built from 7 requirements and 3 culture values</p>
                </div>
              </div>
              <span className="rounded-lg bg-white px-3 py-1.5 text-[10.5px] font-semibold text-brand-deep">
                Invite candidates
              </span>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2.5 lg:grid-cols-4">
              {stats.map((s) => (
                <div key={s.label} className="rounded-xl p-3 ring-1 ring-slate-100">
                  <p className="text-[10px] font-medium text-slate-500">{s.label}</p>
                  <p className="mt-1 text-[22px] font-bold leading-none tracking-tight tabular-nums text-brand-ink">
                    {s.value}
                    {s.suffix && <span className="text-[11px] font-semibold text-slate-400">{s.suffix}</span>}
                  </p>
                  <p className="mt-1.5 text-[9.5px] font-medium text-brand-text">{s.hint}</p>
                </div>
              ))}
            </div>

            <div className="mt-3 grid gap-2.5 lg:grid-cols-5">
              <div className="rounded-xl p-3.5 ring-1 ring-slate-100 lg:col-span-2">
                <div className="flex items-center justify-between">
                  <p className="text-[11.5px] font-semibold text-brand-ink">Competency coverage</p>
                  <span className="text-[9.5px] text-slate-400">All roles</span>
                </div>
                <div className="mt-3 space-y-2.5">
                  {competencies.map((c) => (
                    <div key={c.label}>
                      <div className="flex justify-between text-[10px]">
                        <span className="text-slate-600">
                          {c.label}
                          {c.culture && <span className="ml-1 text-brand-text">· culture</span>}
                        </span>
                        <span className="font-semibold tabular-nums text-brand-ink">{c.value}%</span>
                      </div>
                      <div className="mt-1 h-1.5 rounded-full bg-slate-100">
                        <div
                          className="h-1.5 rounded-full bg-gradient-to-r from-brand to-brand-bright"
                          style={{ width: `${c.value}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl p-3.5 ring-1 ring-slate-100 lg:col-span-3">
                <div className="flex items-center justify-between">
                  <p className="text-[11.5px] font-semibold text-brand-ink">Recent interviews</p>
                  <span className="flex items-center gap-1 text-[9.5px] text-slate-400">
                    <FileText className="h-3 w-3" /> Evidence attached
                  </span>
                </div>
                <div className="mt-1.5 divide-y divide-slate-100">
                  {candidates.map((c) => (
                    <div key={c.name} className="flex items-center gap-2.5 py-2">
                      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-mist text-[9.5px] font-bold text-brand-deep">
                        {initials(c.name)}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-[11px] font-semibold text-brand-ink">{c.name}</p>
                        <p className="truncate text-[9.5px] text-slate-500">{c.role}</p>
                      </div>
                      <span className="w-8 text-right text-[11px] font-bold tabular-nums text-brand-ink">{c.score}</span>
                      <span
                        className={`inline-flex w-[62px] items-center justify-center gap-1 rounded-full py-0.5 text-[9.5px] font-semibold ring-1 ring-inset ${toneClass[c.tone]}`}
                      >
                        {c.tone === 'live' && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-brand" />}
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
    </div>
  );
}
