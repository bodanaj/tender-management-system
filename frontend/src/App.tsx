import { useMemo, useState } from "react";
import AuthGate from "./AuthGate";
import {
  Activity, ArrowDownUp, Bell, Bookmark, BriefcaseBusiness, CalendarDays,
  CheckCircle2, ChevronDown, ChevronLeft, ChevronRight, CircleHelp,
  ClipboardList, Clock3, Download, ExternalLink, FileText, Filter, LayoutDashboard,
  Menu, MoreHorizontal, Plus, Search, Settings, ShieldCheck, SlidersHorizontal,
  Sparkles, Users, X
} from "lucide-react";

type Tender = {
  id: string; title: string; department: string; state: string; category: string;
  value: string; deadline: string; status: "Open" | "Closing Soon" | "New";
  portal: string;
};

const tenders: Tender[] = [
  { id:"CG-2026-1042", title:"Supply of Medical Equipment for District Hospitals", department:"Directorate of Health Services", state:"Chhattisgarh", category:"Medical & Healthcare", value:"₹ 2.45 Cr", deadline:"08 Jan 2027", status:"Closing Soon", portal:"https://eproc.cgstate.gov.in/" },
  { id:"MH-2026-8831", title:"Road resurfacing and urban infrastructure works", department:"Public Works Department", state:"Maharashtra", category:"Civil Works", value:"₹ 8.20 Cr", deadline:"14 Jan 2027", status:"Open", portal:"https://mahatenders.gov.in/" },
  { id:"RJ-2026-2270", title:"Solar rooftop installation for government buildings", department:"Rajasthan Renewable Energy Corporation", state:"Rajasthan", category:"Energy & Power", value:"₹ 1.16 Cr", deadline:"11 Jan 2027", status:"New", portal:"https://eproc.rajasthan.gov.in/" },
  { id:"KA-2026-5194", title:"Annual IT hardware and networking support", department:"Department of Information Technology", state:"Karnataka", category:"IT & Electronics", value:"₹ 76.5 L", deadline:"19 Jan 2027", status:"Open", portal:"https://kppp.karnataka.gov.in/" },
  { id:"UP-2026-6612", title:"School furniture supply and installation", department:"Basic Education Department", state:"Uttar Pradesh", category:"Goods & Supplies", value:"₹ 92 L", deadline:"22 Jan 2027", status:"Open", portal:"https://etender.up.nic.in/" },
];

const navGroups = [
  { label:"WORKSPACE", items:[["Overview",LayoutDashboard],["All Tenders",ClipboardList],["My Tenders",Bookmark],["Applications",BriefcaseBusiness]] },
  { label:"MANAGE", items:[["Documents",FileText],["Deadline Calendar",CalendarDays],["Team Members",Users]] },
] as const;

function Dashboard() {
  const [active, setActive] = useState("Overview");
  const [query, setQuery] = useState("");
  const [stateFilter, setStateFilter] = useState("All States");
  const [saved, setSaved] = useState<string[]>([]);
  const [selected, setSelected] = useState<Tender | null>(null);
  const [mobileNav, setMobileNav] = useState(false);
  const [showFilters, setShowFilters] = useState(false);

  const visible = useMemo(() => tenders.filter(t =>
    (active !== "My Tenders" || saved.includes(t.id)) &&
    (stateFilter === "All States" || t.state === stateFilter) &&
    (t.title + t.department + t.id + t.category).toLowerCase().includes(query.toLowerCase())
  ), [active, saved, stateFilter, query]);

  const toggleSaved = (id: string) => setSaved(old => old.includes(id) ? old.filter(x => x !== id) : [...old, id]);

  return <div className="app-shell">
    <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
      <div className="brand"><div className="brand-mark"><ShieldCheck size={22}/></div><div><b>StateTender</b><span>PROCUREMENT INTELLIGENCE</span></div><button className="mobile-close" onClick={() => setMobileNav(false)}><X/></button></div>
      <div className="workspace-label">WORKSPACE <ChevronDown size={14}/></div>
      {navGroups.map(group => <div className="nav-group" key={group.label}><div className="nav-heading">{group.label}</div>{group.items.map(([label, Icon]) => <button key={label} className={`nav-item ${active === label ? "active" : ""}`} onClick={() => {setActive(label);setMobileNav(false);}}><Icon size={18}/><span>{label}</span>{label === "My Tenders" && saved.length > 0 && <small>{saved.length}</small>}</button>)}</div>)}
      <div className="sidebar-bottom"><div className="help-card"><div className="help-icon"><CircleHelp size={17}/></div><b>Need a hand?</b><p>Explore the help centre for guidance on managing tenders.</p><button onClick={() => alert("Help centre will be connected in a later release.")}>Visit Help Centre <ExternalLink size={13}/></button></div><button className="nav-item"><Settings size={18}/> Settings</button><div className="profile"><div className="avatar">JD</div><div><b>Workspace Admin</b><span>Administrator</span></div><MoreHorizontal size={19}/></div></div>
    </aside>
    {mobileNav && <button className="scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)}/>}
    <main className="main-area">
      <header className="topbar"><div className="topbar-left"><button className="mobile-menu" onClick={() => setMobileNav(true)}><Menu/></button><span>Workspace</span><ChevronRight size={15}/><b>{active}</b></div><div className="topbar-right"><div className="system-status"><span/> Systems operational</div><button className="icon-button" aria-label="Notifications"><Bell size={19}/><i/></button><div className="avatar top-avatar">JD</div></div></header>
      <div className="content">
        <div className="page-heading"><div><div className="eyebrow"><Sparkles size={14}/> PROCUREMENT OVERVIEW</div><h1>{active === "Overview" ? "Good morning, Admin" : active}</h1><p>Discover opportunities and stay ahead of every deadline.</p></div><button className="primary-button" onClick={() => setActive("All Tenders")}><Plus size={17}/> Explore tenders</button></div>
        <div className="notice"><div className="notice-icon"><Activity size={18}/></div><div><b>Welcome to your tender workspace</b><span>This preview contains illustrative sample records. Live government portal data and account services are not connected yet.</span></div><button onClick={e => (e.currentTarget.parentElement as HTMLElement).remove()} aria-label="Dismiss"><X size={17}/></button></div>
        <section className="stats-grid">
          <Stat icon={ClipboardList} label="Total opportunities" value="1,284" change="+12.8%" tone="blue" note="vs. previous month"/>
          <Stat icon={Bookmark} label="Saved tenders" value={String(saved.length + 24)} change="+4 this week" tone="violet" note="Across your workspace"/>
          <Stat icon={Clock3} label="Closing this week" value="18" change="Needs attention" tone="orange" note="Upcoming deadlines"/>
          <Stat icon={CheckCircle2} label="Applications tracked" value="36" change="+6.2%" tone="green" note="Across all states"/>
        </section>
        <section className="insight-row"><div className="insight-card"><div className="insight-top"><div><span className="card-kicker">OPPORTUNITY PULSE</span><h3>Market activity</h3></div><span className="period-select">Last 30 days <ChevronDown size={14}/></span></div><div className="chart"><div className="chart-y"><span>400</span><span>300</span><span>200</span><span>100</span><span>0</span></div><div className="chart-main"><div className="chart-grid">{[0,1,2,3,4].map(x=><i key={x}/>)}</div><svg viewBox="0 0 600 150" preserveAspectRatio="none" role="img" aria-label="Illustrative tender activity trend"><defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#3979e8" stopOpacity=".22"/><stop offset="100%" stopColor="#3979e8" stopOpacity="0"/></linearGradient></defs><path d="M0 112 C35 105 45 80 80 90 S130 118 160 82 S210 60 240 74 S290 92 320 52 S370 68 400 44 S450 62 480 30 S540 46 600 12 L600 150 L0 150Z" fill="url(#area)"/><path d="M0 112 C35 105 45 80 80 90 S130 118 160 82 S210 60 240 74 S290 92 320 52 S370 68 400 44 S450 62 480 30 S540 46 600 12" fill="none" stroke="#3979e8" strokeWidth="3" vectorEffect="non-scaling-stroke"/></svg><div className="chart-x"><span>01 Dec</span><span>07 Dec</span><span>14 Dec</span><span>21 Dec</span><span>29 Dec</span></div></div></div><div className="chart-legend"><span><i/> Published opportunities</span><small>Illustrative trend · Sample data</small></div></div>
          <div className="deadline-card"><div className="insight-top"><div><span className="card-kicker">STAY ON TRACK</span><h3>Upcoming deadlines</h3></div><CalendarDays size={19} className="muted-icon"/></div><div className="deadline-number">18 <span>tenders closing soon</span></div><div className="deadline-progress"><i/></div><div className="deadline-meta"><span>Next 7 days</span><b>6 urgent</b></div><div className="deadline-footer"><div className="mini-avatars"><i>CG</i><i>MH</i><i>RJ</i><i>+3</i></div><span>Across 6 states</span><button onClick={() => setActive("Deadline Calendar")}>View calendar <ChevronRight size={14}/></button></div></div></section>
        <section className="tenders-section"><div className="section-heading"><div><span className="card-kicker">DISCOVER & TRACK</span><h2>{active === "My Tenders" ? "Your saved tenders" : "Latest opportunities"}</h2><p>Relevant procurement opportunities from across India.</p></div><button className="text-button" onClick={() => setActive("All Tenders")}>View all tenders <ChevronRight size={16}/></button></div>
          <div className="toolbar"><div className="search-box"><Search size={17}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search by keyword, tender ID or department..."/><kbd>⌘ K</kbd></div><div className="toolbar-actions"><label className="select-wrap"><select value={stateFilter} onChange={e=>setStateFilter(e.target.value)}><option>All States</option>{["Chhattisgarh","Maharashtra","Rajasthan","Karnataka","Uttar Pradesh"].map(s=><option key={s}>{s}</option>)}</select><ChevronDown size={14}/></label><button className={`filter-button ${showFilters?"selected":""}`} onClick={()=>setShowFilters(!showFilters)}><SlidersHorizontal size={16}/> Filters</button></div></div>
          {showFilters && <div className="filter-note"><Filter size={15}/> Showing sample opportunities. Advanced filters will be available when live tender sources are connected.</div>}
          <div className="table-wrap"><table><thead><tr><th>TENDER / DEPARTMENT</th><th>LOCATION</th><th>ESTIMATED VALUE</th><th>SUBMISSION DEADLINE</th><th>STATUS</th><th/></tr></thead><tbody>{visible.map(t=><tr key={t.id}><td><button className="tender-title" onClick={()=>setSelected(t)}>{t.title}</button><span className="tender-meta">{t.id} <i/> {t.department}</span></td><td><span className="location">{t.state}</span></td><td><b className="value">{t.value}</b></td><td><span className="date-value">{t.deadline}</span></td><td><span className={`status status-${t.status.toLowerCase().replace(" ","-")}`}><i/>{t.status}</span></td><td><button className={`save-button ${saved.includes(t.id)?"is-saved":""}`} onClick={()=>toggleSaved(t.id)} aria-label="Save tender"><Bookmark size={17}/></button></td></tr>)}</tbody></table>{visible.length===0 && <div className="empty-state"><Search size={24}/><b>No matching tenders</b><span>Try another keyword or change the state filter.</span></div>}</div>
          <div className="table-footer"><span>Showing <b>{visible.length}</b> of <b>{active==="My Tenders"?saved.length:1284}</b> opportunities <span className="sample-tag">SAMPLE VIEW</span></span><div className="pagination"><button disabled><ChevronLeft size={16}/></button><button className="page-active">1</button><button>2</button><button>3</button><span>…</span><button>24</button><button><ChevronRight size={16}/></button></div></div>
        </section>
        <footer className="footer"><span>© 2026 StateTender Workspace</span><span>Built for transparent procurement <i/> Secure workspace</span></footer>
      </div>
    </main>
    {selected && <div className="modal-backdrop" onClick={()=>setSelected(null)}><div className="detail-modal" onClick={e=>e.stopPropagation()}><div className="modal-head"><span className="card-kicker">TENDER DETAILS · {selected.id}</span><button onClick={()=>setSelected(null)}><X/></button></div><h2>{selected.title}</h2><p>{selected.department}</p><div className="detail-grid"><div><small>State</small><b>{selected.state}</b></div><div><small>Estimated value</small><b>{selected.value}</b></div><div><small>Category</small><b>{selected.category}</b></div><div><small>Submission deadline</small><b>{selected.deadline}</b></div></div><div className="modal-warning">Sample record only. Verify all tender details and eligibility on the official portal before taking action.</div><div className="modal-actions"><button className="secondary-button" onClick={()=>toggleSaved(selected.id)}><Bookmark size={16}/>{saved.includes(selected.id)?"Remove saved":"Save tender"}</button><a className="primary-button" href={selected.portal} target="_blank" rel="noreferrer">Open official portal <ExternalLink size={15}/></a></div></div></div>}
  </div>;
}

function Stat({icon:Icon,label,value,change,tone,note}: {icon:typeof ClipboardList;label:string;value:string;change:string;tone:string;note:string}) {
  return <div className="stat-card"><div className="stat-top"><span>{label}</span><div className={`stat-icon ${tone}`}><Icon size={18}/></div></div><div className="stat-value">{value}</div><div className="stat-bottom"><b className={tone}>{change}</b><span>{note}</span></div></div>;
}

export default function App() { return <AuthGate><Dashboard /></AuthGate>; }
