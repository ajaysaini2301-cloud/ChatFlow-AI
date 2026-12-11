import React from "react";
import {
  LayoutGrid, Building2, Settings, Search, Bell, ChevronDown, Calendar, Plus,
  ArrowRight, Bot, Users, MessageSquare, Stethoscope, ShoppingCart,
  GraduationCap, Clock, MoreVertical, Crown, ArrowUp,
} from "lucide-react";

// ---------- Hardcoded data ----------
const nav = [
  { label: "Dashboard", icon: LayoutGrid, active: true },
  { label: "Businesses", icon: Building2 },
  { label: "Settings", icon: Settings },
];

const stats = [
  { label: "Total Businesses", value: "12", note: "+2 this month", icon: Building2, bg: "#e3ebff", fg: "#4f6df5" },
  { label: "Active Chatbots", value: "8", note: "8 bots running", icon: Bot, bg: "#d9f5e8", fg: "#10a768" },
  { label: "Total Messages", value: "1,248", note: "+18.5% this month", icon: MessageSquare, bg: "#ffe1e6", fg: "#f0476a" },
  { label: "Total Contacts", value: "326", note: "+12.8% this month", icon: Users, bg: "#ffeccf", fg: "#f59a1c" },
];

const bots = [
  { name: "Clinic Assistant", biz: "ABC Clinic", icon: Stethoscope, bg: "#e3ebff", fg: "#4f6df5", connected: true },
  { name: "Store Assistant", biz: "XYZ Store", icon: ShoppingCart, bg: "#d9f5e8", fg: "#10a768", connected: true },
  { name: "Edu Assistant", biz: "Bright Academy", icon: GraduationCap, bg: "#eceef3", fg: "#1f2937", connected: false },
  { name: "Test Bot", biz: "Demo Business", icon: MessageSquare, bg: "#dde8ff", fg: "#3b5bdb", connected: true },
];

const activity = [
  { title: "New business added", desc: "ABC Clinic was registered successfully.", time: "2 minutes ago", icon: Building2, bg: "#d9f5e8", fg: "#10a768" },
  { title: "Chatbot configured", desc: "Store Assistant configuration updated.", time: "15 minutes ago", icon: Bot, bg: "#e6e3fb", fg: "#5b4bdb" },
  { title: "New message received", desc: "From a customer to Clinic Assistant.", time: "1 hour ago", icon: MessageSquare, bg: "#dde8ff", fg: "#3b6df0" },
  { title: "New contact added", desc: "Contact added from WhatsApp.", time: "2 hours ago", icon: Users, bg: "#ffeccf", fg: "#f59a1c" },
  { title: "Business settings updated", desc: "XYZ Store settings were changed.", time: "3 hours ago", icon: Settings, bg: "#ffe1e6", fg: "#f0476a" },
];

// ---------- Small helpers ----------
const IconBox = ({ icon: Icon, bg, fg, size = 48, iconSize = 24, round = 12 }) => (
  <div className="cf-iconbox" style={{ background: bg, color: fg, width: size, height: size, borderRadius: round }}>
    <Icon size={iconSize} />
  </div>
);

// ---------- Page ----------
export default function Dashboard() {
  return (
    <div className="cf-app">
      <style>{css}</style>

      {/* Sidebar */}
      <aside className="cf-sidebar">
        <div className="cf-brand">
          <div className="cf-logo"><MessageSquare size={24} color="#fff" /></div>
          <div>
            <div className="cf-brand-name">ChatFlow AI</div>
            <div className="cf-muted">Universal AI Platform</div>
          </div>
        </div>

        <nav className="cf-nav">
          {nav.map(({ label, icon: Icon, active }) => (
            <a key={label} href="#" className={"cf-nav-item" + (active ? " active" : "")}>
              <Icon size={22} /> {label}
            </a>
          ))}
        </nav>

        <div className="cf-sidebar-bottom">
          <div className="cf-plan">
            <div className="cf-plan-row">
              <Crown size={28} color="#f59a1c" fill="#f59a1c" />
              <div>
                <strong>Free Plan</strong>
                <div className="cf-muted small">Upgrade for more features</div>
              </div>
            </div>
            <button className="cf-btn cf-btn-block">Upgrade Plan</button>
          </div>
          <div className="cf-user">
            <div className="cf-avatar">A</div>
            <div style={{ flex: 1 }}>
              <strong>Admin User</strong>
              <div className="cf-muted small">admin@example.com</div>
            </div>
            <MoreVertical size={18} color="#6b7280" />
          </div>
        </div>
      </aside>

      {/* Main */}
      <div className="cf-main">
        <header className="cf-topbar">
          <div className="cf-search">
            <Search size={20} color="#6b7280" />
            <input placeholder="Search businesses, chatbots..." />
          </div>
          <div className="cf-top-right">
            <div className="cf-bell">
              <Bell size={24} />
              <span className="cf-dot" />
            </div>
            <div className="cf-avatar">A</div>
            <strong>Admin</strong>
            <ChevronDown size={18} />
          </div>
        </header>

        <main className="cf-content">
          {/* Welcome banner */}
          <section className="cf-banner">
            <div>
              <h1>Good morning, Admin! <span>👋</span></h1>
              <p>Here's what's happening with your chatbot platform today.</p>
            </div>
            <div className="cf-banner-right">
              <div className="cf-date"><Calendar size={16} /> Thursday, 30 October 2026</div>
              <button className="cf-btn"><Plus size={20} /> Add Business</button>
            </div>
          </section>

          {/* Stat cards */}
          <section className="cf-stats">
            {stats.map((s) => (
              <div key={s.label} className="cf-card cf-stat">
                <IconBox icon={s.icon} bg={s.bg} fg={s.fg} size={70} iconSize={34} round={16} />
                <div className="cf-stat-body">
                  <div className="cf-stat-label">{s.label}</div>
                  <div className="cf-stat-value">{s.value}</div>
                  <div className="cf-up"><ArrowUp size={14} /> {s.note}</div>
                </div>
                <button className="cf-arrow" aria-label={"Open " + s.label}><ArrowRight size={16} /></button>
              </div>
            ))}
          </section>

          {/* Bottom panels */}
          <section className="cf-panels">
            <div className="cf-card cf-panel">
              <div className="cf-panel-head">
                <h2><Bot size={26} color="#4f46e5" /> Chatbot Status</h2>
                <a href="#" className="cf-link">View all <ArrowRight size={14} /></a>
              </div>
              {bots.map((b) => (
                <div key={b.name} className="cf-row">
                  <IconBox icon={b.icon} bg={b.bg} fg={b.fg} size={64} iconSize={30} round={14} />
                  <div style={{ flex: 1 }}>
                    <div className="cf-row-title">{b.name}</div>
                    <div className="cf-muted">{b.biz}</div>
                  </div>
                  <span className={"cf-badge " + (b.connected ? "ok" : "off")}>
                    <i /> {b.connected ? "Connected" : "Disconnected"}
                  </span>
                  <MoreVertical size={18} color="#6b7280" />
                </div>
              ))}
            </div>

            <div className="cf-card cf-panel">
              <div className="cf-panel-head">
                <h2><Clock size={26} color="#4f46e5" /> Recent Activity</h2>
                <a href="#" className="cf-link">View all <ArrowRight size={14} /></a>
              </div>
              {activity.map((a) => (
                <div key={a.title} className="cf-row cf-activity">
                  <IconBox icon={a.icon} bg={a.bg} fg={a.fg} size={46} iconSize={22} round={23} />
                  <div style={{ flex: 1 }}>
                    <div className="cf-row-title">{a.title}</div>
                    <div className="cf-muted">{a.desc}</div>
                  </div>
                  <div className="cf-muted small">{a.time}</div>
                </div>
              ))}
            </div>
          </section>
        </main>
      </div>
    </div>
  );
}

// ---------- Styles ----------
const css = `
.cf-app{display:flex;min-height:100vh;background:#f7f7fc;color:#111827;font-family:"Plus Jakarta Sans",Inter,system-ui,-apple-system,"Segoe UI",sans-serif}
.cf-app *{box-sizing:border-box}
.cf-muted{color:#6b7280}.small{font-size:13px}
.cf-iconbox{display:flex;align-items:center;justify-content:center;flex-shrink:0}

.cf-sidebar{width:310px;background:#fff;border-right:1px solid #eef0f6;display:flex;flex-direction:column;padding:12px 0 0;flex-shrink:0}
.cf-brand{display:flex;gap:12px;align-items:center;padding:6px 24px 28px}
.cf-logo{width:50px;height:50px;border-radius:14px;background:linear-gradient(135deg,#6d5df6,#4338ca);display:flex;align-items:center;justify-content:center}
.cf-brand-name{font-size:22px;font-weight:800}
.cf-nav{display:flex;flex-direction:column;gap:6px;padding:0 24px 0 12px}
.cf-nav-item{display:flex;align-items:center;gap:16px;padding:18px 24px;border-radius:14px;color:#4b5563;font-weight:600;font-size:18px;text-decoration:none}
.cf-nav-item.active{background:#e9eafd;color:#4338ca}
.cf-sidebar-bottom{margin-top:auto}
.cf-plan{margin:0 24px 20px;background:#f6f4f1;border-radius:14px;padding:16px}
.cf-plan-row{display:flex;gap:12px;align-items:center;margin-bottom:12px}
.cf-user{display:flex;align-items:center;gap:12px;padding:22px 24px;border-top:1px solid #eef0f6}
.cf-avatar{width:46px;height:46px;border-radius:50%;background:#a99cf5;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;flex-shrink:0}

.cf-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:#4338ca;color:#fff;border:0;border-radius:12px;padding:0 24px;height:48px;font-size:16px;font-weight:700;cursor:pointer;font-family:inherit}
.cf-btn:hover{background:#3730a3}
.cf-btn:focus-visible,.cf-arrow:focus-visible{outline:3px solid #a5b4fc;outline-offset:2px}
.cf-btn-block{width:100%;height:42px;font-size:15px}

.cf-main{flex:1;min-width:0}
.cf-topbar{height:72px;background:#fff;border-bottom:1px solid #eef0f6;display:flex;align-items:center;justify-content:space-between;padding:0 24px}
.cf-search{display:flex;align-items:center;gap:12px;background:#f3f4f9;border-radius:12px;padding:0 18px;height:46px;width:min(510px,50%)}
.cf-search input{flex:1;border:0;background:transparent;outline:none;font-size:16px;font-family:inherit}
.cf-top-right{display:flex;align-items:center;gap:12px}
.cf-bell{position:relative;margin-right:20px;display:flex}
.cf-dot{position:absolute;top:-2px;right:-1px;width:9px;height:9px;border-radius:50%;background:#ef4444}

.cf-content{padding:22px 24px 32px;display:flex;flex-direction:column;gap:22px}
.cf-banner{display:flex;justify-content:space-between;align-items:flex-start;background:linear-gradient(100deg,#ebeafc,#e4e2fa);border-radius:20px;padding:32px 36px;gap:24px;flex-wrap:wrap}
.cf-banner h1{margin:0 0 6px;font-size:36px;font-weight:800}
.cf-banner p{margin:0;font-size:20px;color:#4b5563}
.cf-banner-right{display:flex;flex-direction:column;align-items:flex-end;gap:14px}
.cf-date{display:flex;align-items:center;gap:8px;color:#4b5563}
.cf-banner-right .cf-btn{height:58px;padding:0 28px;font-size:18px}

.cf-card{background:#fff;border-radius:18px;box-shadow:0 2px 10px rgba(80,80,140,.06)}
.cf-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:22px}
.cf-stat{display:flex;align-items:flex-start;gap:16px;padding:20px;position:relative}
.cf-stat-label{font-size:16px;font-weight:600;color:#374151}
.cf-stat-value{font-size:38px;font-weight:800;line-height:1.3}
.cf-up{display:flex;align-items:center;gap:4px;color:#10a768;font-weight:600;font-size:15px;margin-top:8px}
.cf-arrow{position:absolute;right:20px;top:78px;width:32px;height:32px;border-radius:50%;border:0;background:#eceef6;color:#374151;display:flex;align-items:center;justify-content:center;cursor:pointer}

.cf-panels{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:22px}
.cf-panel{padding:20px 28px 12px}
.cf-panel-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}
.cf-panel-head h2{margin:0;display:flex;align-items:center;gap:12px;font-size:22px;font-weight:700}
.cf-link{display:flex;align-items:center;gap:6px;color:#4338ca;font-weight:600;text-decoration:none}
.cf-row{display:flex;align-items:center;gap:16px;padding:12px 0;border-top:1px solid #f0f1f6}
.cf-row-title{font-size:18px;font-weight:700}
.cf-activity .cf-row-title{font-size:16px}
.cf-badge{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;border-radius:8px;font-weight:600;font-size:15px}
.cf-badge i{width:8px;height:8px;border-radius:50%;background:currentColor}
.cf-badge.ok{background:#d9f5e8;color:#0f9d5f}
.cf-badge.off{background:#eaecf5;color:#4b5563}

@media (max-width:900px){.cf-sidebar{display:none}.cf-panels{grid-template-columns:1fr}}
`;