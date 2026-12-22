import React, { useEffect, useState } from "react";
import { api } from "../api/client";
import { Button, Icon, MetricCard, PageHeader, PageId, PanelTitle } from "../components/Icons";
import { Modal } from "../components/Modal";

export function AdminPage({ page, notify }: { page: PageId; notify: (msg: string) => void }) {
  const [overview, setOverview] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [content, setContent] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [authError, setAuthError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    country: "India",
    role: "Farmer",
    title: "",
    content_type: "Article",
    author: "",
  });

  const load = async () => {
    setAuthError("");
    if (page === "admin") setOverview(await api.adminOverview());
    else if (page === "users") setUsers((await api.adminUsers(q, statusFilter)).users);
    else if (page === "content") setContent((await api.adminContent(q, statusFilter)).content);
    else if (page === "analytics") setAnalytics((await api.adminAnalytics()).rows);
  };

  useEffect(() => {
    setQ("");
    setStatusFilter("All");
  }, [page]);

  useEffect(() => {
    load().catch((err: any) => setAuthError(err.message || "Administrator access required"));
  }, [page, q, statusFilter]);

  const downloadCsv = async () => {
    try {
      await api.downloadAdminCsv();
      notify("Exporting platform CSV report");
    } catch (err: any) {
      notify(err.message || "Unable to export CSV");
    }
  };

  if (authError) {
    return (
      <>
        <PageHeader page={page} />
        <div className="rm-banner error">
          {authError}. Please sign in with an Administrator account.
        </div>
      </>
    );
  }

  if (page === "admin") {
    if (!overview) {
      return (
        <>
          <PageHeader page="admin" />
          <section className="panel" style={{ padding: 24 }}>
            <p>Loading platform metrics...</p>
          </section>
        </>
      );
    }
    const k = overview.kpis;
    const sys = overview.system_health || [];
    return (
      <>
        <PageHeader
          page="admin"
          action={
            <Button variant="secondary" onClick={downloadCsv}>
              Download report
            </Button>
          }
        />
        <div className="metrics-grid">
          <MetricCard
            icon="people"
            label="Total users"
            value={k.total_farmers}
            note={`${k.local_users} registered accounts`}
          />
          <MetricCard
            icon="spark"
            label="Active accounts"
            value={k.active_today}
            note={k.active_rate_note || "Live status"}
          />
          <MetricCard
            icon="pin"
            label="Countries"
            value={k.countries}
            note={`${k.local_scans ?? 0} AI scans recorded`}
          />
          <MetricCard
            icon="farm"
            label="Farms managed"
            value={k.farms_managed}
            note={`${k.local_farms} synced farms`}
          />
        </div>
        <div className="dashboard-grid">
          <section className="panel wide">
            <PanelTitle title="Platform growth" link="Last 12 months ⌄" />
            <div className="big-chart admin-chart">
              <svg viewBox="0 0 600 190" preserveAspectRatio="none">
                <path
                  className="area"
                  d="M0 170 C70 150 100 160 150 130 S230 140 275 105 S360 115 420 65 S520 60 600 18 L600 190 L0 190Z"
                />
                <path
                  className="line"
                  d="M0 170 C70 150 100 160 150 130 S230 140 275 105 S360 115 420 65 S520 60 600 18"
                />
              </svg>
            </div>
          </section>
          <section className="panel system-health">
            <PanelTitle title="System health" link="Export CSV" onClick={downloadCsv} />
            {sys.map((s: any) => (
              <div key={s.service}>
                <span>
                  <i />
                  {s.service}
                </span>
                <b>{s.uptime}</b>
              </div>
            ))}
          </section>
        </div>
      </>
    );
  }

  const submitModal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (page === "users") {
      await api.adminCreateUser({
        full_name: form.full_name,
        email: form.email,
        country: form.country,
        role: form.role,
      });
      notify(`User "${form.full_name}" added`);
    } else if (page === "content") {
      await api.adminCreateContent({
        title: form.title,
        content_type: form.content_type,
        author: form.author,
      });
      notify(`Content "${form.title}" created`);
    }
    setModalOpen(false);
    setForm({ ...form, full_name: "", email: "", title: "" });
    load();
  };

  const heads =
    page === "users"
      ? ["User", "Country", "Role", "Joined", "Status"]
      : page === "content"
        ? ["Content", "Type", "Author", "Updated", "Status"]
        : ["Country", "Active users", "Growth", "AI scans", "Engagement"];

  return (
    <>
      <PageHeader
        page={page}
        action={
          <Button
            icon="plus"
            onClick={() => (page === "analytics" ? downloadCsv() : setModalOpen(true))}
          >
            {page === "users"
              ? "Add user"
              : page === "content"
                ? "Create content"
                : "Export report"}
          </Button>
        }
      />
      <div className="metrics-grid">
        <MetricCard
          icon="people"
          label={
            page === "users" ? "Total users" : page === "content" ? "Content items" : "Countries"
          }
          value={
            page === "users"
              ? String(users.length)
              : page === "content"
                ? String(content.length)
                : String(analytics.length)
          }
          note="Live database records"
        />
        <MetricCard
          icon="check"
          label={
            page === "users" ? "Active" : page === "content" ? "Published" : "Total active users"
          }
          value={
            page === "users"
              ? String(users.filter((u) => u.status === "Active").length)
              : page === "content"
                ? String(content.filter((c) => c.status === "Published").length)
                : String(analytics.reduce((s, r) => s + (parseInt(r.active_users) || 0), 0))
          }
          note="Current status"
        />
        <MetricCard
          icon="bell"
          label="Needs review"
          value={String(
            page === "users"
              ? users.filter((u) => u.status !== "Active").length
              : content.filter((c) => c.status !== "Published").length,
          )}
          note="Open queue"
        />
        <MetricCard
          icon="chart"
          label="Total AI scans"
          value={
            page === "analytics"
              ? String(analytics.reduce((s, r) => s + (parseInt(r.ai_scans) || 0), 0))
              : String(users.length + content.length)
          }
          note="Across records"
        />
      </div>

      <div className="toolbar">
        <div className="search-box">
          <Icon name="search" size={17} />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search records..." />
        </div>
        {(page === "users" || page === "content") && (
          <select
            className="rm-inline-select"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="All">All statuses</option>
            <option value={page === "users" ? "Active" : "Published"}>
              {page === "users" ? "Active" : "Published"}
            </option>
            <option value="Review">Review</option>
            {page === "content" && <option value="Draft">Draft</option>}
          </select>
        )}
      </div>

      <section className="panel admin-table">
        <table>
          <thead>
            <tr>
              {heads.map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {page === "users" &&
              users.map((u) => (
                <tr key={u.id}>
                  <td>
                    <b>{u.full_name}</b>
                  </td>
                  <td>{u.country}</td>
                  <td>{u.role}</td>
                  <td>{u.joined_label}</td>
                  <td>
                    <button
                      className="status-pill"
                      title="Click to toggle status"
                      onClick={async () => {
                        await api.adminUpdateUser(
                          u.id,
                          u.status === "Active" ? "Review" : "Active",
                        );
                        load();
                      }}
                    >
                      {u.status}
                    </button>
                  </td>
                </tr>
              ))}
            {page === "content" &&
              content.map((c) => (
                <tr key={c.id}>
                  <td>
                    <b>{c.title}</b>
                  </td>
                  <td>{c.content_type}</td>
                  <td>{c.author}</td>
                  <td>{c.updated_label}</td>
                  <td>
                    <button
                      className="status-pill"
                      title="Click to toggle Published/Review"
                      onClick={async () => {
                        await api.adminUpdateContent(
                          c.id,
                          c.status === "Published" ? "Review" : "Published",
                        );
                        load();
                      }}
                    >
                      {c.status}
                    </button>
                  </td>
                </tr>
              ))}
            {page === "analytics" &&
              analytics.map((r) => (
                <tr key={r.country}>
                  <td>
                    <b>{r.country}</b>
                  </td>
                  <td>{r.active_users}</td>
                  <td>{r.growth}</td>
                  <td>{r.ai_scans}</td>
                  <td>
                    <span className="status-pill">{r.engagement}</span>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </section>

      <Modal
        open={modalOpen}
        title={page === "users" ? "Add platform user" : "Create knowledge content"}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={submitModal}>
          {page === "users" ? (
            <>
              <label className="field">
                <span>Full name</span>
                <input
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  required
                />
              </label>
              <label className="field">
                <span>Email</span>
                <input
                  type="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  required
                />
              </label>
              <div className="two-col">
                <label className="field">
                  <span>Country</span>
                  <input
                    value={form.country}
                    onChange={(e) => setForm({ ...form, country: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Role</span>
                  <select
                    value={form.role}
                    onChange={(e) => setForm({ ...form, role: e.target.value })}
                  >
                    <option value="Farmer">Farmer</option>
                    <option value="Expert">Expert</option>
                    <option value="Organization">Organization</option>
                  </select>
                </label>
              </div>
            </>
          ) : (
            <>
              <label className="field">
                <span>Title</span>
                <input
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  required
                />
              </label>
              <div className="two-col">
                <label className="field">
                  <span>Type</span>
                  <select
                    value={form.content_type}
                    onChange={(e) => setForm({ ...form, content_type: e.target.value })}
                  >
                    <option value="Article">Article</option>
                    <option value="Crop guide">Crop guide</option>
                    <option value="Tutorial">Tutorial</option>
                  </select>
                </label>
                <label className="field">
                  <span>Author</span>
                  <input
                    value={form.author}
                    onChange={(e) => setForm({ ...form, author: e.target.value })}
                  />
                </label>
              </div>
            </>
          )}
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
