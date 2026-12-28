import React, { useEffect, useRef, useState } from "react";
import {
  api,
  API_BASE,
  CalendarActivityItem,
  CommunityPostItem,
  ConversationItem,
  CropItem,
  DiseaseScanItem,
  FarmItem,
  LiveSoilTelemetry,
  setAuthToken,
  SoilSampleItem,
  UserProfile,
  WeatherData,
} from "../api/client";
import {
  Button,
  Icon,
  IconName,
  MetricCard,
  PageHeader,
  PageId,
  PanelTitle,
} from "../components/Icons";
import { Modal } from "../components/Modal";

export function DashboardHome({
  go,
  notify,
}: {
  go: (p: PageId) => void;
  notify: (msg: string) => void;
}) {
  const [data, setData] = useState<any>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("irrigate");
  const [fieldName, setFieldName] = useState("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [time, setTime] = useState("5:30 PM");

  const load = () =>
    api
      .dashboard()
      .then(setData)
      .catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const submitActivity = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await api.createActivity({
      title,
      category,
      field_name: fieldName || data?.weather_banner?.field || "Main Field",
      activity_date: date,
      activity_time: time,
    });
    setTitle("");
    setModalOpen(false);
    notify("Activity added to your farming calendar");
    load();
  };

  if (!data) {
    return (
      <>
        <PageHeader page="dashboard" titleOverride="Loading your farm..." />
        <section className="panel" style={{ padding: 24 }}>
          <p>Loading your live farm dashboard...</p>
        </section>
      </>
    );
  }

  const wb = data.weather_banner;
  const kpis = data.kpis;
  const hb = data.health_breakdown;
  const markets = data.market_highlights || [];
  const activities = data.recent_activities || [];

  return (
    <>
      <PageHeader
        page="dashboard"
        titleOverride={`Good day, ${data.greeting_name || "Farmer"}`}
        action={
          <Button icon="plus" onClick={() => setModalOpen(true)}>
            Add activity
          </Button>
        }
      />
      <div className="weather-banner">
        <div>
          <span className="eyebrow light">
            TODAY · {wb.field}
            {wb.source ? ` · ${wb.source.toUpperCase()}` : ""}
          </span>
          <strong>{wb.temp_c}°</strong>
          <p>
            {wb.condition} · Feels like {wb.feels_like_c}°
          </p>
        </div>
        <div className="weather-details">
          {[
            ["droplet", "Humidity", `${wb.humidity_pct}%`],
            ["wind", "Wind", `${wb.wind_kmh} km/h`],
            ["cloud", "Rainfall", `${wb.rain_chance_pct}%`],
          ].map(([i, l, v]) => (
            <div key={l}>
              <Icon name={i as IconName} />
              <span>
                {l}
                <b>{v}</b>
              </span>
            </div>
          ))}
        </div>
        <div className="weather-advice">
          <Icon name="spark" />
          <p>
            <b>{wb.advice_title}</b>
            <span>{wb.advice_window}</span>
          </p>
          <button onClick={() => go("weather")}>
            View forecast <Icon name="arrow" size={15} />
          </button>
        </div>
      </div>

      <div className="metrics-grid">
        <MetricCard
          icon="farm"
          label="Total farm area"
          value={`${kpis.total_area_ha} ha`}
          note={`Across ${kpis.farms_count} farms`}
        />
        <MetricCard
          icon="sprout"
          label="Active crops"
          value={String(kpis.active_crops_count)}
          note={`${kpis.healthy_crops_count} in healthy condition`}
          tone="green"
        />
        <MetricCard
          icon="chart"
          label="Expected harvest"
          value={`${kpis.expected_harvest_t} t`}
          note={kpis.harvest_delta}
          tone="blue"
        />
        <MetricCard
          icon="scan"
          label="Crop health"
          value={`${kpis.crop_health_pct}%`}
          note={kpis.health_note || "Excellent overall"}
          tone="yellow"
        />
      </div>

      <div className="dashboard-grid">
        <section className="panel crop-health">
          <PanelTitle
            title="Crop health overview"
            link="View all crops"
            onClick={() => go("crops")}
          />
          <div className="health-chart">
            <div className="donut">
              <span>
                <b>{hb.overall_pct}%</b>Healthy
              </span>
            </div>
            <div className="legend">
              <span>
                <i className="healthy" />
                Healthy <b>{hb.healthy_ha} ha</b>
              </span>
              <span>
                <i className="watch" />
                Needs attention <b>{hb.attention_ha} ha</b>
              </span>
              <span>
                <i className="risk" />
                At risk <b>{hb.risk_ha} ha</b>
              </span>
            </div>
          </div>
        </section>

        <section className="panel prices">
          <PanelTitle title="Market prices" link="View markets" onClick={() => go("markets")} />
          {markets.map((m: any) => {
            const pctStr =
              m.change_pct >= 0
                ? `+${m.change_pct.toFixed(1)}%`
                : `−${Math.abs(m.change_pct).toFixed(1)}%`;
            return (
              <div className="price-row" key={m.crop_name}>
                <span className="crop-thumb">
                  <Icon name="sprout" />
                </span>
                <p>
                  <b>{m.crop_name}</b>
                  <small>{m.market_name}</small>
                </p>
                <strong>
                  {m.price_display}
                  <i className={m.change_pct < 0 ? "down" : ""}>{pctStr}</i>
                </strong>
              </div>
            );
          })}
        </section>

        <section className="panel activity-panel">
          <PanelTitle title="Recent activity" link="View calendar" onClick={() => go("calendar")} />
          {activities.length ? (
            activities.map((a: any, idx: number) => (
              <div className="activity" key={a.id || idx}>
                <span>
                  <Icon
                    name={
                      a.category === "scan-event"
                        ? "scan"
                        : a.category === "fertilize"
                          ? "sprout"
                          : "droplet"
                    }
                  />
                </span>
                <p>
                  <b>{a.title}</b>
                  <small>{a.subtitle}</small>
                </p>
              </div>
            ))
          ) : (
            <p style={{ color: "var(--muted)", marginTop: 12 }}>
              No activities logged yet. Add a field activity to track tasks here.
            </p>
          )}
        </section>

        <section className="panel ai-recommend">
          <div className="recommend-orb">
            <Icon name="spark" />
          </div>
          <span className="tag">MITRA RECOMMENDS</span>
          <h3>{data.recommendation?.title || "Monitor your fields"}</h3>
          <p>
            {data.recommendation?.body ||
              "Keep your farm and crop records updated to receive tailored recommendations."}
          </p>
          <button onClick={() => go("assistant")}>
            Ask Mitra for details <Icon name="arrow" size={15} />
          </button>
        </section>
      </div>

      <Modal open={modalOpen} title="Add field activity" onClose={() => setModalOpen(false)}>
        <form onSubmit={submitActivity}>
          <label className="field">
            <span>Activity title</span>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Evening drip irrigation"
              required
            />
          </label>
          <div className="two-col">
            <label className="field">
              <span>Category</span>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="irrigate">Irrigation</option>
                <option value="fertilize">Fertilizer</option>
                <option value="scan-event">Crop scan</option>
                <option value="harvest">Harvest</option>
              </select>
            </label>
            <label className="field">
              <span>Field</span>
              <input value={fieldName} onChange={(e) => setFieldName(e.target.value)} />
            </label>
          </div>
          <div className="two-col">
            <label className="field">
              <span>Date</span>
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </label>
            <label className="field">
              <span>Time</span>
              <input value={time} onChange={(e) => setTime(e.target.value)} />
            </label>
          </div>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save activity</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

export function GenericModule({
  page,
  go,
  user,
  onSelectCrop,
  notify,
  onNotificationsChanged,
}: {
  page: PageId;
  go: (p: PageId) => void;
  user?: UserProfile | null;
  onSelectCrop: (id: number) => void;
  notify: (msg: string) => void;
  onNotificationsChanged: () => void;
}) {
  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [farms, setFarms] = useState<FarmItem[]>([]);
  const [totalHarvestT, setTotalHarvestT] = useState(0);
  const [crops, setCrops] = useState<CropItem[]>([]);
  const [liveAgro, setLiveAgro] = useState<any>(null);
  const [schemes, setSchemes] = useState<any[]>([]);
  const [schemeStats, setSchemeStats] = useState({ apps: 0, approved: 0 });
  const [articles, setArticles] = useState<any[]>([]);
  const [notifs, setNotifs] = useState<any[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const [addModal, setAddModal] = useState(false);
  const [readArticle, setReadArticle] = useState<any | null>(null);
  const [formState, setFormState] = useState<any>({
    name: "",
    location: user?.district || "",
    area_ha: "5.0",
    farming_type: user?.farming_type || "Mixed farming",
    field_name: "",
    growth_stage: "Vegetative",
    expected_harvest_date: "",
  });

  const load = async () => {
    if (page === "farms") {
      const r = await api.farms(q, statusFilter);
      setFarms(r.farms);
      setTotalHarvestT(r.total_harvest_t ?? 0);
    } else if (page === "crops") {
      const r = await api.crops(q, statusFilter);
      setCrops(r.crops);
      setLiveAgro(r.live_agro || null);
    } else if (page === "schemes") {
      const r = await api.schemes(q);
      setSchemes(r.schemes);
      setSchemeStats({ apps: r.applications_count, approved: r.approved_count });
    } else if (page === "knowledge") {
      const r = await api.knowledge(q);
      setArticles(r.articles);
    } else if (page === "notifications") {
      const r = await api.notifications();
      setNotifs(r.notifications);
      setUnreadCount(r.unread_count);
    }
  };

  useEffect(() => {
    setQ("");
    setStatusFilter("All");
  }, [page]);

  useEffect(() => {
    load().catch(() => {});
  }, [page, q, statusFilter]);

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (page === "farms") {
      await api.createFarm({
        name: formState.name,
        location: formState.location || user?.district || user?.country || "Home Location",
        state: user?.state || "",
        area_ha: parseFloat(formState.area_ha) || 5.0,
        farming_type: formState.farming_type,
      });
      notify(`Farm "${formState.name}" added`);
    } else if (page === "crops") {
      await api.createCrop({
        name: formState.name,
        field_name: formState.field_name || farms[0]?.name || "Main Field",
        area_ha: parseFloat(formState.area_ha) || 4.0,
        growth_stage: formState.growth_stage,
        expected_harvest_date: formState.expected_harvest_date || "Upcoming harvest",
      });
      notify(`Crop "${formState.name}" added`);
    }
    setAddModal(false);
    setFormState({ ...formState, name: "" });
    load();
  };

  const totalFarmArea = farms.reduce((s, f) => s + f.area_ha, 0).toFixed(1);
  const healthyCrops = crops.filter((c) => c.health_status === "Healthy");
  const attnCrops = crops.filter((c) => c.health_status !== "Healthy");
  const locationCount = new Set(farms.map((f) => f.location).filter(Boolean)).size;

  const metrics: [IconName, string, string, string][] =
    page === "farms"
      ? [
          ["farm", "Total farms", String(farms.length), `${totalFarmArea} hectares`],
          [
            "pin",
            "Locations",
            String(locationCount),
            user?.state || user?.country || "Your locations",
          ],
          [
            "sprout",
            "Active fields",
            String(farms.reduce((s, f) => s + f.active_fields, 0)),
            "Tracked operations",
          ],
          ["chart", "Season yield", `${totalHarvestT} t`, "Projected from active crops"],
        ]
      : page === "crops"
        ? [
            ["sprout", "Active crops", String(crops.length), "Across all fields"],
            [
              "check",
              "Healthy",
              String(healthyCrops.length),
              `${healthyCrops.reduce((s, c) => s + c.area_ha, 0).toFixed(1)} hectares`,
            ],
            [
              "bell",
              "Need attention",
              String(attnCrops.length),
              `${attnCrops.reduce((s, c) => s + c.area_ha, 0).toFixed(1)} hectares`,
            ],
            [
              "calendar",
              "Next harvest",
              crops.length ? `${crops[0].days_to_harvest} days` : "—",
              crops[0]?.name || "No crops added yet",
            ],
          ]
        : page === "schemes"
          ? [
              [
                "shield",
                "Eligible schemes",
                String(schemes.length),
                user?.country || "All regions",
              ],
              [
                "chart",
                "Categories",
                String(new Set(schemes.map((s) => s.category)).size),
                "Active programs",
              ],
              [
                "book",
                "Applications",
                String(schemeStats.apps),
                `${schemeStats.approved} approved`,
              ],
              [
                "bell",
                "Pending review",
                String(Math.max(0, schemeStats.apps - schemeStats.approved)),
                "Submitted",
              ],
            ]
          : page === "knowledge"
            ? [
                ["book", "Expert articles", String(articles.length), "Verified resources"],
                [
                  "people",
                  "Categories",
                  String(new Set(articles.map((a) => a.category)).size),
                  "Topics covered",
                ],
                ["spark", "Languages", "4", user?.preferred_language || "English"],
                ["bell", "News updates", "Live", "Updated continuously"],
              ]
            : [
                [
                  "bell",
                  "Unread",
                  String(unreadCount),
                  `${notifs.filter((n) => !n.is_read && n.priority === "high").length} high priority`,
                ],
                [
                  "cloud",
                  "Weather alerts",
                  String(notifs.filter((n) => n.category.includes("Weather")).length),
                  "Weather advisories",
                ],
                [
                  "scan",
                  "Crop alerts",
                  String(notifs.filter((n) => n.category.includes("Crop")).length),
                  "Field notifications",
                ],
                ["chart", "Total alerts", String(notifs.length), "All notifications"],
              ];

  const headerAction =
    page === "farms" ? (
      <Button icon="plus" onClick={() => setAddModal(true)}>
        Add farm
      </Button>
    ) : page === "crops" ? (
      <Button icon="plus" onClick={() => setAddModal(true)}>
        Add crop
      </Button>
    ) : page === "notifications" ? (
      <Button
        variant="secondary"
        onClick={async () => {
          await api.markAllRead();
          onNotificationsChanged();
          load();
          notify("All notifications marked read");
        }}
      >
        Mark all read
      </Button>
    ) : undefined;

  return (
    <>
      <PageHeader
        page={page}
        subtitleOverride={
          page === "crops" && liveAgro?.weather_source
            ? `Track every crop from planting through harvest · ${liveAgro.weather_source} (Soil moisture ${liveAgro.soil_moisture_pct ?? "--"}%)`
            : undefined
        }
        action={headerAction}
      />
      <div className="metrics-grid">
        {metrics.map(([i, l, v, n]) => (
          <MetricCard key={l} icon={i} label={l} value={v} note={n} />
        ))}
      </div>

      {page !== "notifications" && (
        <div className="toolbar">
          <div className="search-box">
            <Icon name="search" size={17} />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={`Search ${page.replace("-", " ")}...`}
            />
          </div>
          {(page === "farms" || page === "crops") && (
            <select
              className="rm-inline-select"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="All">All statuses</option>
              <option value={page === "farms" ? "Active" : "Healthy"}>
                {page === "farms" ? "Active" : "Healthy"}
              </option>
              <option value="Attention">Attention</option>
            </select>
          )}
        </div>
      )}

      <section className="panel list-panel">
        {page === "farms" &&
          farms.map((f, i) => (
            <article key={f.id}>
              <div className={`list-visual v${i % 3}`}>
                <Icon name="farm" size={28} />
              </div>
              <div>
                <h3>{f.name}</h3>
                <p>
                  {f.location} · {f.area_ha} ha · {f.farming_type}
                </p>
                <div className="progress-track">
                  <span style={{ width: `${f.progress_pct}%` }} />
                </div>
              </div>
              <span className="status-pill">{f.status}</span>
              <Icon name="arrow" />
            </article>
          ))}

        {page === "crops" &&
          crops.map((c, i) => (
            <article
              key={c.id}
              onClick={() => {
                onSelectCrop(c.id);
                go("crop-details");
              }}
            >
              <div className={`list-visual v${i % 3}`}>
                <Icon name="sprout" size={28} />
              </div>
              <div>
                <h3>{c.name}</h3>
                <p>
                  {c.growth_stage} · {c.growth_pct}% growth · {c.field_name} ({c.area_ha} ha) · Est.{" "}
                  {c.adjusted_yield_t_ha ?? c.expected_yield_t_ha} t/ha
                </p>
                <div className="progress-track">
                  <span style={{ width: `${c.growth_pct}%` }} />
                </div>
              </div>
              <span className="status-pill">{c.health_status}</span>
              <Icon name="arrow" />
            </article>
          ))}

        {page === "schemes" &&
          schemes.map((s, i) => (
            <article key={s.id}>
              <div className={`list-visual v${i % 3}`}>
                <Icon name="shield" size={28} />
              </div>
              <div>
                <h3>{s.title}</h3>
                <p>
                  {s.provider} · {s.benefit_summary} · {s.deadline_label}
                </p>
                <div className="progress-track">
                  <span style={{ width: s.application_status ? "100%" : "65%" }} />
                </div>
              </div>
              {s.application_status ? (
                <span className="status-pill">{s.application_status}</span>
              ) : (
                <Button
                  variant="secondary"
                  onClick={async () => {
                    await api.applyScheme(s.id);
                    notify(`Application submitted for ${s.title}`);
                    load();
                  }}
                >
                  Apply
                </Button>
              )}
              <Icon name="arrow" />
            </article>
          ))}

        {page === "knowledge" &&
          articles.map((a, i) => (
            <article key={a.id} onClick={() => setReadArticle(a)}>
              <div className={`list-visual v${i % 3}`}>
                <Icon name="book" size={28} />
              </div>
              <div>
                <h3>{a.title}</h3>
                <p>
                  {a.read_time} · {a.category} · By {a.author}
                </p>
                <div className="progress-track">
                  <span style={{ width: `${85 - i * 12}%` }} />
                </div>
              </div>
              <span className="status-pill">{a.content_type}</span>
              <Icon name="arrow" />
            </article>
          ))}

        {page === "notifications" &&
          notifs.map((n, i) => (
            <article
              key={n.id}
              onClick={async () => {
                if (!n.is_read) {
                  await api.markRead(n.id);
                  onNotificationsChanged();
                  load();
                }
              }}
            >
              <div className={`list-visual v${i % 3}`}>
                <Icon name="bell" size={28} />
              </div>
              <div>
                <h3>{n.title}</h3>
                <p>
                  {n.category} · {n.time_label} — {n.message}
                </p>
                <div className="progress-track">
                  <span style={{ width: n.is_read ? "100%" : "35%" }} />
                </div>
              </div>
              <span className="status-pill">
                {n.is_read ? "Read" : n.priority === "high" ? "High priority" : "Unread"}
              </span>
              <Icon name="arrow" />
            </article>
          ))}
      </section>

      <Modal
        open={addModal}
        title={page === "farms" ? "Add new farm" : "Add new crop"}
        onClose={() => setAddModal(false)}
      >
        <form onSubmit={handleAddSubmit}>
          <label className="field">
            <span>{page === "farms" ? "Farm name" : "Crop name"}</span>
            <input
              value={formState.name}
              onChange={(e) => setFormState({ ...formState, name: e.target.value })}
              placeholder={page === "farms" ? "e.g. Lakeview Acres" : "e.g. Turmeric"}
              required
            />
          </label>
          <div className="two-col">
            <label className="field">
              <span>{page === "farms" ? "District / Location" : "Field name"}</span>
              <input
                value={page === "farms" ? formState.location : formState.field_name}
                onChange={(e) =>
                  setFormState(
                    page === "farms"
                      ? { ...formState, location: e.target.value }
                      : { ...formState, field_name: e.target.value },
                  )
                }
              />
            </label>
            <label className="field">
              <span>Area (hectares)</span>
              <input
                type="number"
                step="0.1"
                value={formState.area_ha}
                onChange={(e) => setFormState({ ...formState, area_ha: e.target.value })}
              />
            </label>
          </div>
          {page === "farms" ? (
            <label className="field">
              <span>Farming type</span>
              <select
                value={formState.farming_type}
                onChange={(e) => setFormState({ ...formState, farming_type: e.target.value })}
              >
                <option value="Mixed farming">Mixed farming</option>
                <option value="Crop farming">Crop farming</option>
                <option value="Organic farming">Organic farming</option>
              </select>
            </label>
          ) : (
            <div className="two-col">
              <label className="field">
                <span>Growth stage</span>
                <input
                  value={formState.growth_stage}
                  onChange={(e) => setFormState({ ...formState, growth_stage: e.target.value })}
                />
              </label>
              <label className="field">
                <span>Expected harvest</span>
                <input
                  value={formState.expected_harvest_date}
                  onChange={(e) =>
                    setFormState({ ...formState, expected_harvest_date: e.target.value })
                  }
                />
              </label>
            </div>
          )}
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setAddModal(false)}>
              Cancel
            </Button>
            <Button type="submit">Save</Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!readArticle}
        title={readArticle?.title || ""}
        onClose={() => setReadArticle(null)}
      >
        {readArticle && (
          <div>
            <p style={{ color: "var(--muted)", fontSize: 12, marginBottom: 12 }}>
              {readArticle.category} · {readArticle.read_time} · By {readArticle.author}
            </p>
            <p style={{ lineHeight: 1.75, marginBottom: 12 }}>{readArticle.summary}</p>
            <p style={{ lineHeight: 1.75 }}>{readArticle.body}</p>
          </div>
        )}
      </Modal>
    </>
  );
}

export function WeatherPage({
  user,
  notify,
}: {
  user?: UserProfile | null;
  notify: (msg: string) => void;
}) {
  const defaultLoc =
    [user?.district, user?.country].filter(Boolean).join(", ") || "Warangal, India";
  const [locations, setLocations] = useState<string[]>([]);
  const [selectedLoc, setSelectedLoc] = useState(defaultLoc);
  const [customCity, setCustomCity] = useState("");
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [show7Day, setShow7Day] = useState(false);

  useEffect(() => {
    const userCity = [user?.district, user?.country].filter(Boolean).join(", ");
    if (userCity && !selectedLoc) setSelectedLoc(userCity);
  }, [user]);

  useEffect(() => {
    api
      .weather(selectedLoc)
      .then((r) => {
        if (r.locations?.length) setLocations(r.locations);
        if (r.weather) setWeather(r.weather);
      })
      .catch(() => {});
  }, [selectedLoc]);

  const searchCity = (e: React.FormEvent) => {
    e.preventDefault();
    if (!customCity.trim()) return;
    setSelectedLoc(customCity.trim());
    setCustomCity("");
  };

  if (!weather) {
    return (
      <>
        <PageHeader page="weather" />
        <section className="panel" style={{ padding: 24 }}>
          <p>Loading live weather forecast for {selectedLoc}...</p>
        </section>
      </>
    );
  }

  const w = weather;

  const addAdvisoryToCalendar = async () => {
    await api.createActivity({
      title: w.advisory_title || "Irrigation schedule",
      category: "irrigate",
      field_name: user?.primary_farm_name || user?.district || "Primary Field",
      activity_date: new Date().toISOString().slice(0, 10),
      activity_time: "5:30 PM",
      notes: w.advisory_body,
    });
    notify("Added weather advisory to your calendar");
  };

  return (
    <>
      <PageHeader
        page="weather"
        subtitleOverride={
          w.source
            ? `Hyperlocal forecast & 7-day weather predictor · ${w.source}${w.updated_at ? ` (${w.updated_at})` : ""}`
            : undefined
        }
        action={
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <form onSubmit={searchCity} style={{ display: "flex", gap: 6 }}>
              <input
                className="rm-inline-select"
                style={{ minWidth: 150, fontWeight: 500 }}
                value={customCity}
                onChange={(e) => setCustomCity(e.target.value)}
                placeholder="Check any city..."
              />
              <Button type="submit" variant="secondary">
                Go
              </Button>
            </form>
            <select
              className="location-button"
              value={selectedLoc}
              onChange={(e) => setSelectedLoc(e.target.value)}
            >
              {locations.map((loc) => (
                <option key={loc} value={loc}>
                  {loc}
                </option>
              ))}
            </select>
          </div>
        }
      />
      <section className="weather-main">
        <div>
          <span>{w.date_label}</span>
          <strong>{w.temp_c}°</strong>
          <h3>{w.condition}</h3>
          <p>
            Feels like {w.feels_like_c}° · High {w.high_c}° / Low {w.low_c}°
          </p>
          <div className="sun-line">
            <span />
            <i>Sunrise {w.sunrise}</i>
            <i>Sunset {w.sunset}</i>
          </div>
        </div>
        <div className="farm-score">
          <span>FARMING CONDITIONS</span>
          <div className="score-ring">
            {w.farming_score}
            <small>/100</small>
          </div>
          <b>{w.condition_rating}</b>
          <p>Ideal for irrigation and field work</p>
        </div>
      </section>

      <div className="weather-metrics">
        {[
          ["droplet", "Humidity", `${w.humidity_pct}%`, "Comfortable"],
          ["wind", "Wind speed", `${w.wind_kmh} km/h`, w.wind_dir],
          ["cloud", "Rain chance", `${w.rain_chance_pct}%`, w.rain_mm],
          ["spark", "UV index", w.uv_index, w.uv_note],
        ].map(([i, a, b, c]) => (
          <article key={a}>
            <Icon name={i as IconName} />
            <span>
              {a}
              <b>{b}</b>
              <small>{c}</small>
            </span>
          </article>
        ))}
      </div>

      <section className="panel forecast">
        <PanelTitle
          title={show7Day ? "7-day forecast" : "Hourly forecast"}
          link={show7Day ? "Hourly forecast" : "7-day forecast"}
          onClick={() => setShow7Day(!show7Day)}
        />
        <div>
          {!show7Day
            ? w.hourly.map((h, i) => (
                <span key={h.time} className={i === 0 ? "active" : ""}>
                  <small>{h.time}</small>
                  <Icon name={(h.icon as IconName) || "spark"} />
                  <b>{h.temp}</b>
                  <i>{h.rain}</i>
                </span>
              ))
            : w.forecast_7d.map((d, i) => (
                <span key={d.day} className={i === 0 ? "active" : ""}>
                  <small>{d.day}</small>
                  <Icon name={parseInt(d.rain) > 40 ? "cloud" : "spark"} />
                  <b>
                    {d.high}° / {d.low}°
                  </b>
                  <i>{d.rain}</i>
                </span>
              ))}
        </div>
      </section>

      <section className="panel agri-alert">
        <Icon name="spark" />
        <div>
          <span>
            MITRA FARMING ADVISORY
            {w.et0_mm !== undefined
              ? ` · ET0 ${w.et0_mm} mm/day · SOIL MOISTURE ${w.soil_moisture_pct ?? "--"}%`
              : ""}
            {w.agro ? ` · NASA SOLAR ${w.agro.avg_solar_mj_m2} MJ/m²` : ""}
          </span>
          <h3>{w.advisory_title}</h3>
          <p>{w.advisory_body}</p>
        </div>
        <Button variant="secondary" onClick={addAdvisoryToCalendar}>
          Add to calendar
        </Button>
      </section>
    </>
  );
}

export function DiseasePage({
  notify,
  appLanguage,
  onLanguageChange,
}: {
  notify: (msg: string) => void;
  appLanguage?: string;
  onLanguageChange?: (lang: any) => void;
}) {
  const [cropType, setCropType] = useState("Cotton");
  const [language, setLanguage] = useState(appLanguage || "English");
  const [notes, setNotes] = useState("");

  useEffect(() => {
    if (appLanguage && appLanguage !== language) {
      setLanguage(appLanguage);
    }
  }, [appLanguage]);
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<DiseaseScanItem | null>(null);
  const [scans, setScans] = useState<DiseaseScanItem[]>([]);
  const [stats, setStats] = useState({
    total_scans: 0,
    healthy_count: 0,
    attention_count: 0,
    avg_confidence_pct: 0,
  });
  const [aiProvider, setAiProvider] = useState<string>("");
  const [historyOpen, setHistoryOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const loadScans = () =>
    api
      .diseaseScans()
      .then((r) => {
        setScans(r.scans);
        if (r.stats) setStats(r.stats);
        if (r.ai_provider) setAiProvider(r.ai_provider);
      })
      .catch(() => {});

  useEffect(() => {
    loadScans();
  }, []);

  const runAnalysis = async (pickedFile?: File | null) => {
    setLoading(true);
    try {
      const res = await api.analyzeDisease(cropType, pickedFile ?? file, language, notes);
      setResult(res.scan);
      loadScans();
      if (res.ai_provider) setAiProvider(res.ai_provider);
      notify(`Scan complete: ${res.scan.disease_name}`);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setLoading(false);
    }
  };

  const deleteScan = async (scanId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.deleteDiseaseScan(scanId);
      if (result?.id === scanId) setResult(null);
      notify("Scan report deleted");
      loadScans();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Could not delete report");
    }
  };

  const scheduleTreatment = async () => {
    if (!result) return;
    try {
      await api.createActivity({
        title: `Treat ${result.crop_type}: ${result.disease_name}`.slice(0, 56),
        category: "scan-event",
        field_name: result.crop_type,
        activity_date: new Date().toISOString().slice(0, 10),
        activity_time: "5:30 PM",
        notes: result.treatment,
      });
      notify("Treatment scheduled on your farming calendar");
    } catch {
      notify("Could not schedule treatment");
    }
  };

  return (
    <>
      <PageHeader
        page="disease"
        action={
          <Button variant="secondary" onClick={() => setHistoryOpen(true)}>
            View previous reports ({stats.total_scans || scans.length})
          </Button>
        }
      />
      <div className="metrics-grid" style={{ marginBottom: 16 }}>
        <MetricCard
          icon="scan"
          label="Total scans"
          value={String(stats.total_scans)}
          note={aiProvider || "Vision ready"}
        />
        <MetricCard
          icon="check"
          label="Healthy"
          value={String(stats.healthy_count)}
          note="No pathogen detected"
        />
        <MetricCard
          icon="bell"
          label="Needs attention"
          value={String(stats.attention_count)}
          note="Review treatment plan"
        />
        <MetricCard
          icon="chart"
          label="Avg confidence"
          value={stats.total_scans ? `${stats.avg_confidence_pct}%` : "—"}
          note="Across scan history"
        />
      </div>
      <div className="disease-layout">
        <section className="panel scan-panel">
          <div className="scan-head">
            <span className="step-badge">1</span>
            <div>
              <h3>Upload a crop photo</h3>
              <p>For best results, use a clear close-up of the affected area.</p>
            </div>
          </div>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            style={{ display: "none" }}
            onChange={(e) => {
              const f = e.target.files?.[0] || null;
              setFile(f);
              if (f) runAnalysis(f);
            }}
          />
          <div
            className={`upload-zone ${result || file ? "analyzed" : ""}`}
            onClick={() => fileRef.current?.click()}
          >
            {result || file ? (
              <>
                <div className="diagnostic-leaf">
                  <Icon name="leaf" size={100} />
                  <span />
                </div>
                <b>{file?.name || result?.image_filename}</b>
                <small>
                  {result?.file_size_label || "Ready"} · Analyzed for {cropType}
                </small>
              </>
            ) : (
              <>
                <span>
                  <Icon name="scan" size={28} />
                </span>
                <b>Drop your image here</b>
                <p>or click to browse your device</p>
                <small>JPG, PNG or HEIC · Max 10 MB</small>
              </>
            )}
          </div>
          <label className="field" style={{ marginTop: 12 }}>
            <span>Optional symptom notes</span>
            <input
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Yellow spots spreading after rain..."
            />
          </label>
          <div className="scan-actions">
            <label className="field">
              <span>Crop type</span>
              <select value={cropType} onChange={(e) => setCropType(e.target.value)}>
                <option value="Cotton">Cotton</option>
                <option value="Rice">Rice</option>
                <option value="Maize">Maize</option>
                <option value="Wheat">Wheat</option>
                <option value="Vegetables">Vegetables</option>
              </select>
            </label>
            <label className="field">
              <span>Language</span>
              <select
                value={language}
                onChange={(e) => {
                  const next = e.target.value;
                  setLanguage(next);
                  onLanguageChange?.(next);
                }}
              >
                <option value="English">English</option>
                <option value="తెలుగు">తెలుగు</option>
                <option value="हिन्दी">हिन्दी</option>
                <option value="தமிழ்">தமிழ்</option>
                <option value="ಕನ್ನಡ">ಕನ್ನಡ</option>
                <option value="मराठी">मराठी</option>
                <option value="Kiswahili">Kiswahili</option>
              </select>
            </label>
            <Button onClick={() => runAnalysis()} icon="spark" disabled={loading}>
              {loading ? "Analyzing..." : "Analyze with Mitra AI"}
            </Button>
          </div>
        </section>

        <section className={`panel result-panel ${result ? "visible" : ""}`}>
          {result ? (
            <>
              <span className="tag">
                ANALYSIS COMPLETE · {result.crop_type.toUpperCase()}
                {aiProvider ? ` · ${aiProvider.toUpperCase()}` : ""}
              </span>
              <div className="result-title">
                <div>
                  <h2>{result.disease_name}</h2>
                  <p>
                    {result.disease_category} · {result.severity} severity
                  </p>
                </div>
                <div className="confidence">
                  <b>{result.confidence_pct}%</b>
                  <span>Confidence</span>
                </div>
              </div>
              <div className="severity">
                <span />
                <div>
                  <b>{result.severity} attention needed</b>
                  <p>{result.status_summary}</p>
                </div>
              </div>
              {[
                ["Symptoms", result.symptoms],
                ["Recommended treatment", result.treatment],
                ["Prevention", result.prevention],
              ].map(([a, b]) => (
                <div className="result-block" key={a}>
                  <b>{a}</b>
                  <p>{b}</p>
                </div>
              ))}
              <div style={{ marginTop: 14, display: "flex", gap: 8 }}>
                <Button variant="secondary" onClick={scheduleTreatment} icon="calendar">
                  Schedule treatment
                </Button>
              </div>
            </>
          ) : (
            <div className="empty-result">
              <Icon name="spark" size={34} />
              <h3>Your diagnosis will appear here</h3>
              <p>Upload a photo and let Mitra AI analyze crop health in seconds.</p>
            </div>
          )}
        </section>
      </div>

      <Modal
        open={historyOpen}
        title="Previous disease scan reports"
        onClose={() => setHistoryOpen(false)}
      >
        <div className="list-panel" style={{ padding: 0 }}>
          {scans.map((s) => (
            <article
              key={s.id}
              onClick={() => {
                setResult(s);
                setCropType(s.crop_type);
                setHistoryOpen(false);
              }}
            >
              <div className="list-visual">
                <Icon name="scan" size={24} />
              </div>
              <div style={{ flex: 1 }}>
                <h3>{s.disease_name}</h3>
                <p>
                  {s.crop_type} · {s.image_filename} · {s.confidence_pct}% confidence
                </p>
              </div>
              <span className="status-pill">{s.severity}</span>
              <button
                type="button"
                className="chat-del-btn"
                title="Delete report"
                onClick={(e) => deleteScan(s.id, e)}
              >
                ×
              </button>
            </article>
          ))}
        </div>
      </Modal>
    </>
  );
}

export function MarketsPage({
  user,
  notify,
}: {
  user?: UserProfile | null;
  notify: (msg: string) => void;
}) {
  const countryToCurrency: Record<string, string> = {
    India: "INR",
    Kenya: "KES",
    Brazil: "BRL",
    "United States": "USD",
  };
  const initialCountry = user?.country && countryToCurrency[user.country] ? user.country : "India";
  const [country, setCountry] = useState(initialCountry);
  const [currency, setCurrency] = useState(countryToCurrency[initialCountry] || "INR");
  const [selectedState, setSelectedState] = useState(user?.state || "");
  const [selectedDistrict, setSelectedDistrict] = useState(user?.district || "");
  const [category, setCategory] = useState("All");
  const [query, setQuery] = useState("");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [selectedCropId, setSelectedCropId] = useState<number | null>(null);
  const [alertOpen, setAlertOpen] = useState(false);
  const [alertCrop, setAlertCrop] = useState(user?.main_crops?.[0] || "");
  const [alertMarket, setAlertMarket] = useState("");
  const [targetPrice, setTargetPrice] = useState("3400");

  const load = (st = selectedState, dist = selectedDistrict, cat = category, q = query) => {
    setLoading(true);
    return api
      .markets(country, currency, st, dist, cat === "All" ? "" : cat, q)
      .then((res) => {
        setData(res);
        if (country === "India" && !st && res?.selected_state) {
          setSelectedState(res.selected_state);
        }
        if (res?.prices?.length) {
          setSelectedCropId((prev) =>
            res.prices.some((p: any) => p.id === prev) ? prev : res.prices[0].id,
          );
          if (!alertCrop) setAlertCrop(res.prices[0].crop_name);
        } else {
          setSelectedCropId(null);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load(selectedState, selectedDistrict, category, query);
  }, [country, currency, selectedState, selectedDistrict, category]);

  useEffect(() => {
    const t = setTimeout(() => {
      load(selectedState, selectedDistrict, category, query);
    }, 240);
    return () => clearTimeout(t);
  }, [query]);

  const prices: any[] = data?.prices || [];
  const topMovers: any[] = data?.top_movers || prices.slice(0, 6);
  const locationsMeta = data?.locations || null;
  const statesList: string[] = locationsMeta?.states || [];
  const districtOptions: { district: string; market_name: string }[] =
    selectedState && selectedState !== "All India"
      ? locationsMeta?.districts_by_state?.[selectedState] || []
      : [];
  const categories: string[] = data?.categories || [
    "All",
    "Cereals",
    "Pulses",
    "Oilseeds",
    "Cash Crops",
    "Spices",
    "Vegetables",
    "Fruits",
  ];
  const kpis = data?.kpis || {
    market_index: "—",
    index_note: "Loading...",
    crops_tracked: 0,
    nearby_markets: 0,
    alerts_count: 0,
    triggered_count: 0,
  };
  const sym = data?.currency_symbol || "₹";
  const activeCrop = prices.find((p) => p.id === selectedCropId) || prices[0] || null;

  const chartSeries: number[] =
    activeCrop?.trend_series?.length >= 2 ? activeCrop.trend_series : [];
  const chartMin = chartSeries.length ? Math.floor(Math.min(...chartSeries) * 0.96) : 0;
  const chartMax = chartSeries.length ? Math.ceil(Math.max(...chartSeries) * 1.04) : 100;
  const chartSpan = Math.max(1, chartMax - chartMin);
  const chartPoints = chartSeries.map((val, idx) => {
    const x = chartSeries.length === 1 ? 300 : (idx / (chartSeries.length - 1)) * 600;
    const y = 175 - ((val - chartMin) / chartSpan) * 155;
    return { x, y };
  });
  const linePath = chartPoints
    .map((pt, i) => `${i === 0 ? "M" : "L"}${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`)
    .join(" ");
  const areaPath = chartPoints.length ? `${linePath} L600 190 L0 190 Z` : "";

  const openAlertFor = (crop?: any) => {
    if (crop) {
      setAlertCrop(crop.crop_name);
      setAlertMarket(crop.market_name || "");
      setTargetPrice(String(Math.round((crop.price || 3400) * 1.05)));
    }
    setAlertOpen(true);
  };

  const saveAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createPriceAlert({
      crop_name: alertCrop,
      market_name: alertMarket,
      target_price: parseFloat(targetPrice) || 3400,
    });
    setAlertOpen(false);
    notify(`Price alert set for ${alertCrop}`);
    load();
  };

  const renderSparkline = (series: number[], negative: boolean) => {
    if (!series || series.length < 2) return <span className="microtrend">—</span>;
    const lo = Math.min(...series);
    const hi = Math.max(...series);
    const span = Math.max(1, hi - lo);
    const pts = series
      .map((v, i) => {
        const x = (i / (series.length - 1)) * 58;
        const y = 18 - ((v - lo) / span) * 14;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
    return (
      <svg width="60" height="22" viewBox="0 0 60 22" aria-hidden="true">
        <polyline
          fill="none"
          stroke={negative ? "#dc2626" : "#16a34a"}
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={pts}
        />
      </svg>
    );
  };

  return (
    <>
      <PageHeader
        page="markets"
        subtitleOverride={
          data?.market_source
            ? `${data.market_source}${data.selected_state ? ` · ${data.selected_state}${data.selected_district ? ` (${data.selected_district})` : ""}` : ""} · FX: ${data.fx_source || "Live"}`
            : undefined
        }
        action={
          <div className="market-selects" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <select
              className="rm-inline-select"
              value={country}
              onChange={(e) => {
                const next = e.target.value;
                setCountry(next);
                setCurrency(countryToCurrency[next] || "INR");
                if (next !== "India") {
                  setSelectedState("");
                  setSelectedDistrict("");
                }
              }}
            >
              <option value="India">India</option>
              <option value="Kenya">Kenya</option>
              <option value="Brazil">Brazil</option>
              <option value="United States">United States</option>
            </select>
            {country === "India" && (
              <>
                <select
                  className="rm-inline-select"
                  value={selectedState || "Telangana"}
                  onChange={(e) => {
                    setSelectedState(e.target.value);
                    setSelectedDistrict("");
                  }}
                >
                  <option value="All India">All India</option>
                  {statesList.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
                {selectedState && selectedState !== "All India" && (
                  <select
                    className="rm-inline-select"
                    value={selectedDistrict}
                    onChange={(e) => setSelectedDistrict(e.target.value)}
                  >
                    <option value="">All districts</option>
                    {districtOptions.map((d) => (
                      <option key={d.district} value={d.district}>
                        {d.district}
                      </option>
                    ))}
                  </select>
                )}
              </>
            )}
            <select
              className="rm-inline-select"
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
            >
              <option value="INR">INR ₹</option>
              <option value="USD">USD $</option>
              <option value="KES">KES KSh</option>
              <option value="BRL">BRL R$</option>
            </select>
          </div>
        }
      />

      <div className="metrics-grid">
        <MetricCard
          icon="chart"
          label="Market index"
          value={kpis.market_index}
          note={kpis.index_note}
        />
        <MetricCard
          icon="sprout"
          label="Crops tracked"
          value={String(kpis.crops_tracked)}
          note={
            country === "India"
              ? `${selectedState || "India"}${selectedDistrict ? ` · ${selectedDistrict}` : ""}`
              : `Across ${kpis.nearby_markets} markets`
          }
        />
        <MetricCard
          icon="pin"
          label="Markets"
          value={String(kpis.nearby_markets)}
          note={data?.market_source || "Regional feed"}
        />
        <MetricCard
          icon="bell"
          label="Price alerts"
          value={String(kpis.alerts_count)}
          note={`${kpis.triggered_count} triggered today`}
        />
      </div>

      {country === "India" && (
        <section className="panel" style={{ marginBottom: 16, padding: "14px 18px" }}>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 10,
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {categories.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategory(cat)}
                  style={{
                    padding: "6px 12px",
                    borderRadius: 999,
                    border: category === cat ? "1px solid #16a34a" : "1px solid #d1d5db",
                    background: category === cat ? "#16a34a" : "#ffffff",
                    color: category === cat ? "#ffffff" : "#374151",
                    fontSize: 13,
                    fontWeight: 500,
                    cursor: "pointer",
                  }}
                >
                  {cat}
                </button>
              ))}
            </div>
            <input
              type="search"
              placeholder="Search crop, variety, district, mandi..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{
                minWidth: 230,
                padding: "7px 12px",
                borderRadius: 8,
                border: "1px solid #d1d5db",
                fontSize: 13,
              }}
            />
          </div>
        </section>
      )}

      <div className="dashboard-grid markets-grid">
        <section className="panel wide">
          <PanelTitle
            title={
              activeCrop ? `${activeCrop.crop_name} · ${activeCrop.market_name}` : "Price movement"
            }
            link="Set price alert"
            onClick={() => openAlertFor(activeCrop)}
          />
          {activeCrop && (
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: 14,
                fontSize: 13,
                color: "#4b5563",
                marginBottom: 10,
              }}
            >
              <span>
                Modal: <strong>{activeCrop.price_display}</strong> / {activeCrop.unit || "quintal"}
              </span>
              {activeCrop.min_price_display && activeCrop.max_price_display && (
                <span>
                  Range:{" "}
                  <strong>
                    {activeCrop.min_price_display} – {activeCrop.max_price_display}
                  </strong>
                </span>
              )}
              {activeCrop.msp_display && (
                <span>
                  MSP:{" "}
                  <strong style={{ color: activeCrop.above_msp ? "#15803d" : "#b45309" }}>
                    {activeCrop.msp_display} ({activeCrop.above_msp ? "Above MSP" : "Below MSP"})
                  </strong>
                </span>
              )}
              {activeCrop.variety && <span>Variety: {activeCrop.variety}</span>}
              {activeCrop.arrival_date && <span>Updated: {activeCrop.arrival_date}</span>}
            </div>
          )}
          <div className="big-chart">
            <div className="chart-labels">
              <span>
                {sym}
                {chartMax.toLocaleString()}
              </span>
              <span>
                {sym}
                {Math.round(chartMin + chartSpan * 0.66).toLocaleString()}
              </span>
              <span>
                {sym}
                {Math.round(chartMin + chartSpan * 0.33).toLocaleString()}
              </span>
              <span>
                {sym}
                {chartMin.toLocaleString()}
              </span>
            </div>
            <svg viewBox="0 0 600 190" preserveAspectRatio="none">
              <defs>
                <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#16a34a" stopOpacity=".24" />
                  <stop offset="1" stopColor="#16a34a" stopOpacity="0" />
                </linearGradient>
              </defs>
              {areaPath && <path className="area" d={areaPath} />}
              {linePath && <path className="line" d={linePath} />}
            </svg>
          </div>
        </section>

        <section className="panel">
          <PanelTitle
            title="Top movers"
            link="Add alert"
            onClick={() => openAlertFor(activeCrop)}
          />
          {topMovers.map((p: any) => (
            <div
              className="price-row"
              key={p.id}
              onClick={() => setSelectedCropId(p.id)}
              style={{
                cursor: "pointer",
                background: p.id === activeCrop?.id ? "#f0fdf4" : undefined,
                borderRadius: 8,
                padding: "6px 8px",
              }}
            >
              <span className="crop-thumb">
                <Icon name="sprout" />
              </span>
              <p>
                <b>{p.crop_name}</b>
                <small>
                  {p.district ? `${p.district}, ` : ""}
                  {p.state || "per quintal"}
                </small>
              </p>
              <strong>
                {p.price_display}
                <i className={p.change_pct < 0 ? "down" : ""}>{p.change_display}</i>
              </strong>
            </div>
          ))}
        </section>
      </div>

      <section className="panel market-table">
        <PanelTitle
          title={
            loading
              ? "Loading market prices..."
              : `Market prices (${prices.length} crops${country === "India" ? ` · ${selectedState || "India"}` : ""})`
          }
          link="Set alert"
          onClick={() => openAlertFor(activeCrop)}
        />
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Crop & Variety</th>
                <th>Category</th>
                <th>Market / Location</th>
                <th>Min – Max</th>
                <th>Modal Price</th>
                <th>MSP</th>
                <th>Change</th>
                <th>Trend</th>
              </tr>
            </thead>
            <tbody>
              {prices.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: "center", padding: 24, color: "#6b7280" }}>
                    No crops matched your current filter. Try another category or search term.
                  </td>
                </tr>
              ) : (
                prices.map((p: any) => (
                  <tr
                    key={p.id}
                    onClick={() => setSelectedCropId(p.id)}
                    style={{
                      cursor: "pointer",
                      background: p.id === activeCrop?.id ? "#f0fdf4" : undefined,
                    }}
                  >
                    <td>
                      <strong>{p.crop_name}</strong>
                      <div style={{ fontSize: 11, color: "#6b7280" }}>
                        {p.variety || "Standard"} · {p.grade || "FAQ"}
                      </div>
                    </td>
                    <td>{p.category || "—"}</td>
                    <td>
                      <div>{p.market_name}</div>
                      <div style={{ fontSize: 11, color: "#6b7280" }}>
                        {[p.district, p.state].filter(Boolean).join(", ")}
                        {p.arrival_date ? ` · ${p.arrival_date}` : ""}
                      </div>
                    </td>
                    <td style={{ whiteSpace: "nowrap", fontSize: 12 }}>
                      {p.min_price_display && p.max_price_display
                        ? `${p.min_price_display} – ${p.max_price_display}`
                        : "—"}
                    </td>
                    <td>
                      <strong>{p.price_display}</strong>
                    </td>
                    <td style={{ fontSize: 12, whiteSpace: "nowrap" }}>
                      {p.msp_display ? (
                        <span
                          style={{ color: p.above_msp ? "#15803d" : "#b45309", fontWeight: 500 }}
                        >
                          {p.msp_display}
                        </span>
                      ) : (
                        <span style={{ color: "#9ca3af" }}>—</span>
                      )}
                    </td>
                    <td className={p.change_pct < 0 ? "negative" : "positive"}>
                      {p.change_display}
                    </td>
                    <td>{renderSparkline(p.trend_series, p.change_pct < 0)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      <Modal open={alertOpen} title="Create market price alert" onClose={() => setAlertOpen(false)}>
        <form onSubmit={saveAlert}>
          <label className="field">
            <span>Crop</span>
            <select value={alertCrop} onChange={(e) => setAlertCrop(e.target.value)}>
              {(prices.length
                ? Array.from(new Set(prices.map((p: any) => p.crop_name)))
                : ["Paddy (Rice)", "Basmati Rice", "Cotton", "Soybean", "Maize (Corn)"]
              ).map((name: string) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Market (optional)</span>
            <input
              type="text"
              value={alertMarket}
              placeholder="e.g. Guntur Mirchi & APMC Yard"
              onChange={(e) => setAlertMarket(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Target price ({sym} / quintal)</span>
            <input
              type="number"
              value={targetPrice}
              onChange={(e) => setTargetPrice(e.target.value)}
              required
            />
          </label>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setAlertOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create alert</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

export function AssistantPage({
  notify,
  appLanguage,
  onLanguageChange,
}: {
  notify: (msg: string) => void;
  appLanguage?: string;
  onLanguageChange?: (lang: any) => void;
}) {
  const [convs, setConvs] = useState<ConversationItem[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [text, setText] = useState("");
  const [language, setLanguage] = useState(appLanguage || "English");
  const [aiProvider, setAiProvider] = useState("Farm context enabled");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [speakingId, setSpeakingId] = useState<number | string | null>(null);
  const [attachedImage, setAttachedImage] = useState<File | null>(null);
  const imageInputRef = useRef<HTMLInputElement | null>(null);
  const ttsAudioRef = useRef<HTMLAudioElement | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (appLanguage && appLanguage !== language) {
      setLanguage(appLanguage);
    }
  }, [appLanguage]);

  const langToLocale: Record<string, string> = {
    English: "en-IN",
    తెలుగు: "te-IN",
    हिन्दी: "hi-IN",
    தமிழ்: "ta-IN",
    ಕನ್ನಡ: "kn-IN",
    मराठी: "mr-IN",
    Kiswahili: "sw-KE",
  };

  useEffect(() => {
    api
      .conversations()
      .then((r) => {
        setConvs(r.conversations);
        if (r.conversations.length) setActiveId(r.conversations[0].id);
        if (r.ai_provider) setAiProvider(r.ai_provider);
      })
      .catch(() => {});
  }, []);

  const activeConv = convs.find((c) => c.id === activeId) || convs[0];

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConv?.messages?.length, sending]);

  const newConv = async () => {
    const res = await api.createConversation("New farm advisory", language);
    setConvs((prev) => [res.conversation, ...prev]);
    setActiveId(res.conversation.id);
    if (res.ai_provider) setAiProvider(res.ai_provider);
    notify("Started a new Mitra AI conversation");
  };

  const removeConv = async (convId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.deleteConversation(convId);
      setConvs((prev) => {
        const next = prev.filter((c) => c.id !== convId);
        if (activeId === convId) setActiveId(next[0]?.id ?? null);
        return next;
      });
      notify("Conversation deleted");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Could not delete conversation");
    }
  };

  const send = async (overrideText?: string) => {
    const msg = (overrideText ?? text).trim();
    if ((!msg && !attachedImage) || sending) return;

    let targetId = activeConv?.id;
    if (!targetId) {
      const created = await api.createConversation("New farm advisory", language);
      setConvs([created.conversation]);
      setActiveId(created.conversation.id);
      targetId = created.conversation.id;
    }

    const fileToSend = overrideText ? null : attachedImage;
    setSending(true);
    setText("");
    if (!overrideText) setAttachedImage(null);
    try {
      const res = fileToSend
        ? await api.sendChatMediaMessage(
            targetId,
            msg || "Analyze this crop photo and advise me.",
            language,
            fileToSend,
          )
        : await api.sendChatMessage(targetId, msg, language);
      setConvs((prev) => prev.map((c) => (c.id === targetId ? res.conversation : c)));
      if (res.ai_provider) setAiProvider(res.ai_provider);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Could not send message");
    } finally {
      setSending(false);
    }
  };

  const toggleVoiceInput = () => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) {
      notify("Voice input is not supported in this browser");
      return;
    }
    if (listening) {
      setListening(false);
      return;
    }
    const recognition = new SR();
    recognition.lang = langToLocale[language] || "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    setListening(true);
    recognition.onresult = (event: any) => {
      const transcript = event?.results?.[0]?.[0]?.transcript || "";
      if (transcript) {
        setText((prev) => (prev ? `${prev} ${transcript}` : transcript));
      }
      setListening(false);
    };
    recognition.onerror = () => {
      setListening(false);
      notify("Could not capture voice — please check microphone permission");
    };
    recognition.onend = () => setListening(false);
    recognition.start();
  };

  const speakMessage = (id: number | string, content: string) => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    if (ttsAudioRef.current) {
      ttsAudioRef.current.pause();
      ttsAudioRef.current.currentTime = 0;
      ttsAudioRef.current = null;
    }
    if (speakingId === id) {
      setSpeakingId(null);
      return;
    }

    const spokenText = content
      .replace(/\*\*/g, "")
      .replace(/[•📌🌤️💧🌱📈💰🛡️🏛️🌾📷ℹ️]/gu, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 480);

    const locale = langToLocale[language] || "en-IN";
    const langPrefix = locale.split("-")[0].toLowerCase();

    const playServerTts = () => {
      const ttsUrl = `${API_BASE}/api/v1/assistant/tts?lang=${encodeURIComponent(langPrefix)}&text=${encodeURIComponent(spokenText)}`;
      const audio = new Audio(ttsUrl);
      ttsAudioRef.current = audio;
      setSpeakingId(id);
      audio.onended = () => {
        setSpeakingId(null);
        if (ttsAudioRef.current === audio) ttsAudioRef.current = null;
      };
      audio.onerror = () => {
        setSpeakingId(null);
        if (ttsAudioRef.current === audio) ttsAudioRef.current = null;
        notify(`Voice playback unavailable for ${language}`);
      };
      audio.play().catch(() => {
        setSpeakingId(null);
        notify(`Click Listen again to enable ${language} audio`);
      });
    };

    // Prefer a matching native voice installed on the device; otherwise stream real regional MP3 TTS
    if ("speechSynthesis" in window) {
      const voices = window.speechSynthesis.getVoices();
      const matchedVoice =
        voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase()) ||
        voices.find((v) => v.lang.toLowerCase().startsWith(langPrefix));
      if (matchedVoice) {
        const utter = new SpeechSynthesisUtterance(spokenText);
        utter.lang = matchedVoice.lang;
        utter.voice = matchedVoice;
        utter.onend = () => setSpeakingId(null);
        utter.onerror = () => playServerTts();
        setSpeakingId(id);
        window.speechSynthesis.speak(utter);
        return;
      }
    }

    playServerTts();
  };

  const saveReplyToCalendar = async (content: string) => {
    try {
      await api.createActivity({
        title: content.split(/[.!?\n]/)[0].slice(0, 48) || "Mitra AI task",
        category: "irrigate",
        field_name: "Main Field",
        activity_date: new Date().toISOString().slice(0, 10),
        activity_time: "5:30 PM",
        notes: content,
      });
      notify("Saved advisory to your farming calendar");
    } catch {
      notify("Could not save task");
    }
  };

  const quickPrompts = [
    "What needs attention today?",
    "When should I irrigate & spray?",
    "Fertilizer dose for my crops",
    "Check market prices & sell timing",
    "Eligible government schemes",
    "Organic pest control advice",
  ];

  return (
    <>
      <PageHeader
        page="assistant"
        action={
          <select
            className="language"
            value={language}
            onChange={(e) => {
              const next = e.target.value;
              setLanguage(next);
              onLanguageChange?.(next);
            }}
          >
            <option value="English">English</option>
            <option value="తెలుగు">తెలుగు</option>
            <option value="हिन्दी">हिन्दी</option>
            <option value="தமிழ்">தமிழ்</option>
            <option value="ಕನ್ನಡ">ಕನ್ನಡ</option>
            <option value="मराठी">मराठी</option>
            <option value="Kiswahili">Kiswahili</option>
          </select>
        }
      />
      <div className="chat-layout">
        <aside className="panel chat-history">
          <Button icon="plus" onClick={newConv}>
            New conversation
          </Button>
          <small>TODAY</small>
          {convs
            .filter((c) => c.bucket === "TODAY")
            .map((c) => (
              <button
                key={c.id}
                className={activeConv?.id === c.id ? "active chat-hist-item" : "chat-hist-item"}
                onClick={() => setActiveId(c.id)}
              >
                <Icon name="spark" size={16} />
                <span className="chat-hist-title">{c.title}</span>
                <span
                  className="chat-del-btn"
                  title="Delete conversation"
                  onClick={(e) => removeConv(c.id, e)}
                >
                  ×
                </span>
              </button>
            ))}
          <small>PREVIOUS</small>
          {convs
            .filter((c) => c.bucket !== "TODAY")
            .map((c) => (
              <button
                key={c.id}
                className={activeConv?.id === c.id ? "active chat-hist-item" : "chat-hist-item"}
                onClick={() => setActiveId(c.id)}
              >
                <Icon name="spark" size={16} />
                <span className="chat-hist-title">{c.title}</span>
                <span
                  className="chat-del-btn"
                  title="Delete conversation"
                  onClick={(e) => removeConv(c.id, e)}
                >
                  ×
                </span>
              </button>
            ))}
        </aside>

        <section className="panel chat-main">
          <div className="chat-title">
            <div className="ai-avatar">
              <Icon name="spark" />
            </div>
            <div>
              <b>Mitra AI · Gemini Farmer Copilot</b>
              <span>
                <i />{" "}
                {sending ? "Analyzing farm data..." : `Online · ${aiProvider} · Voice & Vision`}
              </span>
            </div>
          </div>
          <div className="messages">
            {(activeConv?.messages || []).map((m, i) => (
              <div
                key={m.id || i}
                className={m.role === "user" ? "message user-message" : "message ai-message"}
              >
                {m.role !== "user" && (
                  <div className="ai-avatar">
                    <Icon name="spark" size={16} />
                  </div>
                )}
                <div>
                  <p style={{ whiteSpace: "pre-line" }}>
                    {m.content
                      .split(/(\*\*[^*]+\*\*)/g)
                      .map((part, idx) =>
                        part.startsWith("**") && part.endsWith("**") ? (
                          <strong key={idx}>{part.slice(2, -2)}</strong>
                        ) : (
                          part
                        ),
                      )}
                  </p>
                  {m.role !== "user" && (
                    <div className="msg-actions">
                      <button
                        type="button"
                        onClick={() => speakMessage(m.id || i, m.content)}
                        title="Listen in selected language"
                      >
                        {speakingId === (m.id || i) ? "Stop" : "Listen"}
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          navigator.clipboard?.writeText(m.content);
                          notify("Copied reply");
                        }}
                      >
                        Copy
                      </button>
                      <button type="button" onClick={() => saveReplyToCalendar(m.content)}>
                        + Calendar
                      </button>
                    </div>
                  )}
                  {i === 0 && (
                    <div className="suggestions">
                      {quickPrompts.map((s) => (
                        <button key={s} onClick={() => send(s)}>
                          {s}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {sending && (
              <div className="message ai-message">
                <div className="ai-avatar">
                  <Icon name="spark" size={16} />
                </div>
                <div>
                  <p>Mitra AI is preparing your farm advisory...</p>
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>
          {attachedImage && (
            <div className="chat-attachment-chip">
              <span>📷 {attachedImage.name}</span>
              <button type="button" onClick={() => setAttachedImage(null)}>
                Remove
              </button>
            </div>
          )}
          <div className="chat-input">
            <input
              ref={imageInputRef}
              type="file"
              accept="image/*"
              style={{ display: "none" }}
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                if (f) setAttachedImage(f);
                e.target.value = "";
              }}
            />
            <button type="button" onClick={newConv} title="New chat">
              <Icon name="plus" />
            </button>
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder={`Ask Mitra in ${language} — or attach a leaf photo...`}
            />
            <button
              type="button"
              onClick={toggleVoiceInput}
              title={listening ? "Listening..." : "Speak your question"}
              className={listening ? "mic-active" : ""}
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </svg>
            </button>
            <button
              type="button"
              onClick={() => imageInputRef.current?.click()}
              title="Attach crop / pest / soil photo"
            >
              <Icon name="scan" />
            </button>
            <button type="button" className="send" onClick={() => send()} disabled={sending}>
              <Icon name="arrow" />
            </button>
          </div>
        </section>
      </div>
    </>
  );
}

export function SoilPage({ notify }: { notify: (msg: string) => void }) {
  const [samples, setSamples] = useState<SoilSampleItem[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [liveTelemetry, setLiveTelemetry] = useState<LiveSoilTelemetry | null>(null);
  const [sampleModal, setSampleModal] = useState(false);
  const [form, setForm] = useState({
    field_name: "",
    soil_type: "Loamy soil",
    ph_level: "6.8",
    nitrogen_mg_kg: "64",
    phosphorus_mg_kg: "50",
    potassium_mg_kg: "42",
    moisture_pct: "40",
  });
  const reportInputRef = useRef<HTMLInputElement | null>(null);

  const load = () =>
    api
      .soilSamples()
      .then((r) => {
        setSamples(r.samples);
        setLiveTelemetry(r.live_telemetry || null);
        setLoaded(true);
      })
      .catch(() => setLoaded(true));
  useEffect(() => {
    load();
  }, []);

  const latest = samples[0] || null;

  const submitSample = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createSoilSample({
      field_name: form.field_name.trim() || "Main Field",
      soil_type: form.soil_type,
      ph_level: parseFloat(form.ph_level),
      nitrogen_mg_kg: parseFloat(form.nitrogen_mg_kg),
      phosphorus_mg_kg: parseFloat(form.phosphorus_mg_kg),
      potassium_mg_kg: parseFloat(form.potassium_mg_kg),
      moisture_pct: parseFloat(form.moisture_pct),
    });
    setSampleModal(false);
    notify("Soil sample recorded and scored");
    load();
  };

  const handleReportUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    await api.uploadSoilReport(latest?.field_name || "Main Field", f);
    notify(`Soil lab report "${f.name}" imported`);
    load();
  };

  const statusTag = (val: number, low: number, opt: number) =>
    val < low ? "Low" : val >= opt ? "Optimal" : "Good";

  return (
    <>
      <input
        ref={reportInputRef}
        type="file"
        style={{ display: "none" }}
        onChange={handleReportUpload}
      />
      <PageHeader
        page="soil"
        action={
          <>
            <Button variant="secondary" onClick={() => reportInputRef.current?.click()}>
              Upload soil report
            </Button>
            <Button icon="plus" onClick={() => setSampleModal(true)}>
              Add sample
            </Button>
          </>
        }
      />
      {!loaded ? (
        <section className="panel" style={{ padding: 24 }}>
          <p>Loading soil records and satellite telemetry...</p>
        </section>
      ) : !latest ? (
        <section className="panel" style={{ padding: 24 }}>
          <h3>No soil samples recorded yet</h3>
          <p style={{ marginTop: 8 }}>
            Add a manual soil test sample or upload a lab report to score pH, N, P, K, and moisture.
            {liveTelemetry
              ? ` Live satellite telemetry: moisture ${liveTelemetry.soil_moisture_pct}%, soil temp ${liveTelemetry.soil_temp_c}°C (${liveTelemetry.source}).`
              : ""}
          </p>
        </section>
      ) : (
        <>
          <section className="soil-score panel">
            <div className="score-ring soil-ring">
              {latest.overall_score}
              <small>/100</small>
            </div>
            <div>
              <span className="eyebrow">OVERALL SOIL HEALTH</span>
              <h2>{latest.condition_label}</h2>
              <p>
                {latest.field_name} · {latest.soil_type} · Last tested {latest.tested_date}
                {liveTelemetry
                  ? ` · Live satellite moisture: ${liveTelemetry.soil_moisture_pct}% · Soil temp: ${liveTelemetry.soil_temp_c}°C (${liveTelemetry.source})`
                  : ""}
              </p>
            </div>
            <div className="soil-note">
              <Icon name="spark" />
              <p>
                <b>Mitra insight</b>
                <span>{latest.insight}</span>
              </p>
            </div>
          </section>

          <div className="nutrient-grid">
            {[
              [
                "pH Level",
                `${latest.ph_level}`,
                latest.ph_level >= 6 && latest.ph_level <= 7.5 ? "Optimal" : "Low",
                "70%",
              ],
              [
                "Nitrogen",
                `${Math.round(latest.nitrogen_mg_kg)} mg/kg`,
                statusTag(latest.nitrogen_mg_kg, 45, 65),
                `${Math.min(100, latest.nitrogen_mg_kg)}%`,
              ],
              [
                "Phosphorus",
                `${Math.round(latest.phosphorus_mg_kg)} mg/kg`,
                statusTag(latest.phosphorus_mg_kg, 35, 45),
                `${Math.min(100, latest.phosphorus_mg_kg + 25)}%`,
              ],
              [
                "Potassium",
                `${Math.round(latest.potassium_mg_kg)} mg/kg`,
                statusTag(latest.potassium_mg_kg, 45, 60),
                `${Math.min(100, latest.potassium_mg_kg + 10)}%`,
              ],
              [
                "Soil Moisture",
                `${Math.round(latest.moisture_pct)}%`,
                statusTag(latest.moisture_pct, 30, 45),
                `${Math.min(100, latest.moisture_pct + 25)}%`,
              ],
            ].map(([a, b, c, w]) => (
              <article className="panel nutrient" key={a}>
                <span>
                  {a}
                  <i className={c === "Low" ? "low" : ""}>{c}</i>
                </span>
                <strong>{b}</strong>
                <div>
                  <span style={{ width: w }} />
                </div>
                <small>Ideal range: {a === "pH Level" ? "6.0–7.5" : "45–80"}</small>
              </article>
            ))}
          </div>

          <section className="panel">
            <PanelTitle title="Nutrient history" link="Last 6 months ⌄" />
            <div className="soil-bars">
              {latest.history_scores.map((h) => (
                <div key={h.month}>
                  <span style={{ height: `${h.score}%` }} />
                  <small>{h.month}</small>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      <Modal open={sampleModal} title="Add soil sample" onClose={() => setSampleModal(false)}>
        <form onSubmit={submitSample}>
          <div className="two-col">
            <label className="field">
              <span>Field name</span>
              <input
                value={form.field_name}
                onChange={(e) => setForm({ ...form, field_name: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Soil type</span>
              <input
                value={form.soil_type}
                onChange={(e) => setForm({ ...form, soil_type: e.target.value })}
              />
            </label>
          </div>
          <div className="two-col">
            <label className="field">
              <span>pH level</span>
              <input
                type="number"
                step="0.1"
                value={form.ph_level}
                onChange={(e) => setForm({ ...form, ph_level: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Nitrogen (mg/kg)</span>
              <input
                type="number"
                value={form.nitrogen_mg_kg}
                onChange={(e) => setForm({ ...form, nitrogen_mg_kg: e.target.value })}
              />
            </label>
          </div>
          <div className="two-col">
            <label className="field">
              <span>Phosphorus (mg/kg)</span>
              <input
                type="number"
                value={form.phosphorus_mg_kg}
                onChange={(e) => setForm({ ...form, phosphorus_mg_kg: e.target.value })}
              />
            </label>
            <label className="field">
              <span>Potassium (mg/kg)</span>
              <input
                type="number"
                value={form.potassium_mg_kg}
                onChange={(e) => setForm({ ...form, potassium_mg_kg: e.target.value })}
              />
            </label>
          </div>
          <label className="field">
            <span>Moisture (%)</span>
            <input
              type="number"
              value={form.moisture_pct}
              onChange={(e) => setForm({ ...form, moisture_pct: e.target.value })}
            />
          </label>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setSampleModal(false)}>
              Cancel
            </Button>
            <Button type="submit">Save sample</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

export function CropDetails({
  cropId,
  go,
  notify,
}: {
  cropId: number;
  go: (p: PageId) => void;
  notify: (msg: string) => void;
}) {
  const [crop, setCrop] = useState<CropItem | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [actOpen, setActOpen] = useState(false);
  const [stage, setStage] = useState("Vegetative");
  const [healthStatus, setHealthStatus] = useState("Healthy");
  const [growthPct, setGrowthPct] = useState("50");
  const [actTitle, setActTitle] = useState("");

  const load = () => {
    api
      .getCrop(cropId)
      .then((r) => {
        setCrop(r.crop);
        setStage(r.crop.growth_stage);
        setHealthStatus(r.crop.health_status);
        setGrowthPct(String(r.crop.growth_pct));
        setLoaded(true);
      })
      .catch(() => {
        api
          .crops()
          .then((r) => {
            if (r.crops[0]) setCrop(r.crops[0]);
            setLoaded(true);
          })
          .catch(() => setLoaded(true));
      });
  };
  useEffect(() => {
    load();
  }, [cropId]);

  const saveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!crop) return;
    await api.updateCrop(crop.id, {
      growth_stage: stage,
      health_status: healthStatus,
      growth_pct: parseInt(growthPct) || crop.growth_pct,
    });
    setEditOpen(false);
    notify("Crop details updated");
    load();
  };

  const saveActivity = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!crop || !actTitle.trim()) return;
    await api.createActivity({
      crop_id: crop.id,
      title: actTitle,
      category: "irrigate",
      field_name: crop.field_name,
      activity_date: new Date().toISOString().slice(0, 10),
      activity_time: "5:30 PM",
    });
    setActOpen(false);
    setActTitle("");
    notify("Activity added for " + crop.name);
  };

  if (!crop) {
    return (
      <>
        <PageHeader page="crop-details" />
        <section className="panel" style={{ padding: 24 }}>
          <p>
            {loaded
              ? "No crops found for this account yet. Add a crop under Crop Management."
              : "Loading crop details..."}
          </p>
        </section>
      </>
    );
  }

  const c: CropItem = crop;

  return (
    <>
      <PageHeader
        page="crop-details"
        titleOverride={c.name}
        subtitleOverride={`${c.field_name} · ${c.area_ha} hectares · Planted ${c.planted_date}`}
        action={
          <>
            <Button variant="secondary" onClick={() => setEditOpen(true)}>
              Edit crop
            </Button>
            <Button icon="plus" onClick={() => setActOpen(true)}>
              Add activity
            </Button>
          </>
        }
      />
      <section className="crop-detail-hero">
        <div className="crop-illustration">
          <Icon name="sprout" size={74} />
        </div>
        <div>
          <span className="status-pill">{c.health_status}</span>
          <h2>{c.growth_stage} stage</h2>
          <p>
            Estimated harvest in {c.days_to_harvest} days · {c.expected_harvest_date}
          </p>
          <div className="growth-track">
            <span style={{ width: `${c.growth_pct}%` }} />
            <i>{c.growth_pct}% complete</i>
          </div>
        </div>
        <div className="detail-score">
          <b>{c.health_score}</b>
          <span>Health score</span>
        </div>
      </section>

      <div className="metrics-grid">
        <MetricCard
          icon="calendar"
          label="Planted"
          value={c.planted_date}
          note={`${c.planted_days_ago} days ago`}
        />
        <MetricCard
          icon="droplet"
          label="Next irrigation"
          value={c.next_irrigation.split("·")[0].trim()}
          note={c.next_irrigation.split("·")[1]?.trim() || "Scheduled"}
        />
        <MetricCard
          icon="soil"
          label="Last fertilizer"
          value={c.last_fertilizer.split("·")[0].trim()}
          note={c.last_fertilizer.split("·")[1]?.trim() || "Balanced NPK"}
        />
        <MetricCard
          icon="chart"
          label="Expected yield"
          value={`${c.adjusted_yield_t_ha ?? c.expected_yield_t_ha} t/ha`}
          note={
            c.live_telemetry
              ? `${c.yield_delta_note} · ${c.live_telemetry.weather_source}`
              : c.yield_delta_note
          }
        />
      </div>

      <section className="panel timeline">
        <PanelTitle title="Crop timeline" link="View calendar" onClick={() => go("calendar")} />
        {c.timeline.map((t) => (
          <div className={t.current ? "current" : ""} key={t.stage}>
            <span>
              <Icon name={(t.icon as IconName) || "check"} />
            </span>
            <p>
              <b>{t.stage}</b>
              <small>{t.date}</small>
            </p>
          </div>
        ))}
      </section>

      <Modal open={editOpen} title={`Edit ${c.name}`} onClose={() => setEditOpen(false)}>
        <form onSubmit={saveEdit}>
          <label className="field">
            <span>Growth stage</span>
            <input value={stage} onChange={(e) => setStage(e.target.value)} />
          </label>
          <div className="two-col">
            <label className="field">
              <span>Health status</span>
              <select value={healthStatus} onChange={(e) => setHealthStatus(e.target.value)}>
                <option value="Healthy">Healthy</option>
                <option value="Attention">Attention</option>
                <option value="At Risk">At Risk</option>
              </select>
            </label>
            <label className="field">
              <span>Growth (%)</span>
              <input
                type="number"
                min="0"
                max="100"
                value={growthPct}
                onChange={(e) => setGrowthPct(e.target.value)}
              />
            </label>
          </div>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setEditOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save changes</Button>
          </div>
        </form>
      </Modal>

      <Modal open={actOpen} title="Add crop activity" onClose={() => setActOpen(false)}>
        <form onSubmit={saveActivity}>
          <label className="field">
            <span>Activity title</span>
            <input
              value={actTitle}
              onChange={(e) => setActTitle(e.target.value)}
              placeholder="e.g. Foliar spray"
              required
            />
          </label>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setActOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Add activity</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

export function CalendarPage({
  user,
  notify,
}: {
  user?: UserProfile | null;
  notify: (msg: string) => void;
}) {
  const now = new Date();
  const todayStr = now.toISOString().slice(0, 10);
  const [activities, setActivities] = useState<CalendarActivityItem[]>([]);
  const [monthOffset, setMonthOffset] = useState(0);
  const [modalOpen, setModalOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("irrigate");
  const [date, setDate] = useState(todayStr);
  const [time, setTime] = useState("5:30 PM");

  const load = () =>
    api
      .activities()
      .then((r) => setActivities(r.activities))
      .catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const baseDate = new Date(now.getFullYear(), now.getMonth() + monthOffset, 1);
  const year = baseDate.getFullYear();
  const monthIdx = baseDate.getMonth();
  const monthName = baseDate.toLocaleDateString("en-US", { month: "long", year: "numeric" });
  const firstDayOfWeek = baseDate.getDay();
  const daysInMonth = new Date(year, monthIdx + 1, 0).getDate();
  const totalCells = Math.ceil((firstDayOfWeek + daysInMonth) / 7) * 7;
  const cells = Array.from({ length: totalCells }, (_, i) => {
    const dayNum = i - firstDayOfWeek + 1;
    return dayNum >= 1 && dayNum <= daysInMonth ? dayNum : null;
  });

  const createAct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await api.createActivity({
      title,
      category,
      activity_date: date,
      activity_time: time,
      field_name: user?.primary_farm_name || user?.district || "Main Field",
    });
    setTitle("");
    setModalOpen(false);
    notify("Calendar activity saved");
    load();
  };

  const agendaItems = activities.filter((a) => a.activity_date === todayStr);

  return (
    <>
      <PageHeader
        page="calendar"
        action={
          <Button icon="plus" onClick={() => setModalOpen(true)}>
            Add activity
          </Button>
        }
      />
      <div className="calendar-layout">
        <section className="panel calendar-card">
          <div className="calendar-head">
            <button onClick={() => setMonthOffset((m) => m - 1)}>‹</button>
            <h3>{monthName}</h3>
            <button onClick={() => setMonthOffset((m) => m + 1)}>›</button>
            <button onClick={() => setMonthOffset(0)}>Today</button>
          </div>
          <div className="calendar-grid">
            {["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"].map((x) => (
              <b key={x}>{x}</b>
            ))}
            {cells.map((d, i) => {
              const iso = d
                ? `${year}-${String(monthIdx + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`
                : "";
              const dayEvents = iso ? activities.filter((a) => a.activity_date === iso) : [];
              return (
                <div className={iso === todayStr ? "today" : ""} key={i}>
                  <span>{d ?? ""}</span>
                  {dayEvents.map((ev) => (
                    <i key={ev.id} className={ev.category}>
                      {ev.title}
                    </i>
                  ))}
                </div>
              );
            })}
          </div>
        </section>

        <aside className="panel agenda">
          <PanelTitle title="Today’s agenda" link="18 June" onClick={() => setModalOpen(true)} />
          {agendaItems.map((a) => (
            <div
              className="activity"
              key={a.id}
              style={{ cursor: "pointer", opacity: a.status === "completed" ? 0.55 : 1 }}
              onClick={async () => {
                await api.updateActivity(a.id, {
                  status: a.status === "completed" ? "planned" : "completed",
                });
                load();
              }}
            >
              <span>
                <Icon
                  name={
                    a.category === "scan-event"
                      ? "scan"
                      : a.category === "harvest"
                        ? "book"
                        : "droplet"
                  }
                />
              </span>
              <p>
                <small>
                  {a.activity_time} {a.status === "completed" ? "· Done" : ""}
                </small>
                <b>{a.title}</b>
              </p>
            </div>
          ))}
        </aside>
      </div>

      <Modal open={modalOpen} title="Add calendar activity" onClose={() => setModalOpen(false)}>
        <form onSubmit={createAct}>
          <label className="field">
            <span>Title</span>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Neem oil spray"
              required
            />
          </label>
          <div className="two-col">
            <label className="field">
              <span>Category</span>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="irrigate">Irrigation</option>
                <option value="fertilize">Fertilizer</option>
                <option value="scan-event">Crop scan</option>
                <option value="harvest">Harvest</option>
              </select>
            </label>
            <label className="field">
              <span>Date</span>
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </label>
          </div>
          <label className="field">
            <span>Time</span>
            <input value={time} onChange={(e) => setTime(e.target.value)} />
          </label>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Add to calendar</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

export function CommunityPage({
  user,
  notify,
}: {
  user: UserProfile | null;
  notify: (msg: string) => void;
}) {
  const [posts, setPosts] = useState<CommunityPostItem[]>([]);
  const [groups, setGroups] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [newContent, setNewContent] = useState("");
  const [groupName, setGroupName] = useState("Telangana Rice Growers");
  const [openComments, setOpenComments] = useState<Record<number, boolean>>({});
  const [commentText, setCommentText] = useState<Record<number, string>>({});

  const load = () => {
    api
      .community()
      .then((r) => {
        setPosts(r.posts);
        setGroups(r.groups);
      })
      .catch(() => {});
  };
  useEffect(() => {
    load();
  }, []);

  const submitPost = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newContent.trim()) return;
    await api.createPost(newContent, groupName);
    setNewContent("");
    setModalOpen(false);
    notify("Post published to community");
    load();
  };

  return (
    <>
      <PageHeader
        page="community"
        action={
          <Button icon="plus" onClick={() => setModalOpen(true)}>
            Create post
          </Button>
        }
      />
      <div className="community-layout">
        <section>
          <div className="panel create-post">
            <div className="top-avatar">{user?.initials || "AR"}</div>
            <button onClick={() => setModalOpen(true)}>
              Share an update or ask the community...
            </button>
            <Icon name="scan" />
            <Icon name="book" />
          </div>

          {posts.map((p) => (
            <article className="panel post" key={p.id}>
              <header>
                <span className={`community-avatar c${p.avatar_variant % 2}`}>
                  {p.author_initials}
                </span>
                <p>
                  <b>{p.author_name}</b>
                  <small>
                    {p.group_name} · {p.time_label}
                  </small>
                </p>
                <button>•••</button>
              </header>
              <p>{p.content}</p>
              <div className={`post-image pi${p.image_variant % 2}`}>
                <Icon name="sprout" size={72} />
              </div>
              <footer>
                <button
                  onClick={async () => {
                    const r = await api.toggleLike(p.id);
                    setPosts((prev) => prev.map((x) => (x.id === p.id ? r.post : x)));
                  }}
                >
                  {p.liked ? "♥" : "♡"} {p.likes_count} likes
                </button>
                <button
                  onClick={() => setOpenComments((prev) => ({ ...prev, [p.id]: !prev[p.id] }))}
                >
                  ◯ {p.comments_count} comments
                </button>
                <button onClick={() => notify("Post link copied")}>↗ Share</button>
              </footer>
              {openComments[p.id] && (
                <div className="rm-comment-list">
                  {p.comments.map((c) => (
                    <div className="rm-comment-item" key={c.id}>
                      <b>{c.author_name}:</b> {c.content}
                    </div>
                  ))}
                  <form
                    className="rm-comment-form"
                    onSubmit={async (e) => {
                      e.preventDefault();
                      const txt = (commentText[p.id] || "").trim();
                      if (!txt) return;
                      const r = await api.addComment(p.id, txt);
                      setPosts((prev) => prev.map((x) => (x.id === p.id ? r.post : x)));
                      setCommentText((prev) => ({ ...prev, [p.id]: "" }));
                    }}
                  >
                    <input
                      value={commentText[p.id] || ""}
                      onChange={(e) =>
                        setCommentText((prev) => ({ ...prev, [p.id]: e.target.value }))
                      }
                      placeholder="Write a reply..."
                    />
                    <Button type="submit">Reply</Button>
                  </form>
                </div>
              )}
            </article>
          ))}
        </section>

        <aside>
          <section className="panel">
            <PanelTitle title="Your groups" link="Discover" />
            {groups.map((g) => (
              <div className="group" key={g.id}>
                <span>
                  {g.name
                    .split(" ")
                    .map((y: string) => y[0])
                    .join("")
                    .slice(0, 2)}
                </span>
                <p>
                  <b>{g.name}</b>
                  <small>{g.members_label}</small>
                </p>
              </div>
            ))}
          </section>
          <section className="panel experts">
            <h3>Ask an expert</h3>
            <p>Get verified answers from agronomists.</p>
            <Button variant="secondary" onClick={() => setModalOpen(true)}>
              Ask a question
            </Button>
          </section>
        </aside>
      </div>

      <Modal open={modalOpen} title="Create community post" onClose={() => setModalOpen(false)}>
        <form onSubmit={submitPost}>
          <label className="field">
            <span>Group</span>
            <select value={groupName} onChange={(e) => setGroupName(e.target.value)}>
              <option value="Telangana Rice Growers">Telangana Rice Growers</option>
              <option value="Organic Farming India">Organic Farming India</option>
              <option value="Global Cotton Network">Global Cotton Network</option>
            </select>
          </label>
          <label className="field">
            <span>Your update or question</span>
            <textarea
              value={newContent}
              onChange={(e) => setNewContent(e.target.value)}
              placeholder="Share a tip or ask fellow growers..."
              required
            />
          </label>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Publish post</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

export function ProfilePage({
  user,
  onUserUpdated,
  go,
  notify,
}: {
  user: UserProfile | null;
  onUserUpdated: (u: UserProfile | null) => void;
  go: (p: PageId) => void;
  notify: (msg: string) => void;
}) {
  const [editOpen, setEditOpen] = useState(false);
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [district, setDistrict] = useState(user?.district || "");
  const [stateName, setStateName] = useState(user?.state || "");
  const [primaryFarm, setPrimaryFarm] = useState(user?.primary_farm_name || "");
  const [farmingType, setFarmingType] = useState(user?.farming_type || "");
  const [soilType, setSoilType] = useState(user?.soil_type || "");
  const [experienceYears, setExperienceYears] = useState(String(user?.experience_years ?? 0));

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
      setDistrict(user.district || "");
      setStateName(user.state || "");
      setPrimaryFarm(user.primary_farm_name || "");
      setFarmingType(user.farming_type || "");
      setSoilType(user.soil_type || "");
      setExperienceYears(String(user.experience_years ?? 0));
    }
  }, [user]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.updateProfile({
      full_name: fullName,
      district,
      state: stateName,
      primary_farm_name: primaryFarm,
      farming_type: farmingType,
      soil_type: soilType,
      experience_years: parseInt(experienceYears) || 0,
    });
    onUserUpdated(res.user);
    setEditOpen(false);
    notify("Profile updated");
  };

  const locParts = [user?.district, user?.state, user?.country].filter(Boolean);
  const roleDesc = [
    user?.farming_type || user?.role || "Farmer",
    user?.experience_years ? `${user.experience_years} years experience` : "",
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <>
      <PageHeader
        page="profile"
        action={
          <div style={{ display: "flex", gap: 8 }}>
            <Button variant="secondary" onClick={() => setEditOpen(true)}>
              Edit profile
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                setAuthToken(null);
                onUserUpdated(null);
                go("login");
              }}
            >
              Sign out
            </Button>
          </div>
        }
      />
      <section className="profile-hero panel">
        <div className="profile-avatar">{user?.initials || "?"}</div>
        <div>
          <h2>{user?.full_name || "Loading account..."}</h2>
          <p>
            <Icon name="pin" size={15} />{" "}
            {locParts.length ? locParts.join(", ") : "Location not set"}
          </p>
          <span>{roleDesc}</span>
        </div>
        <div>
          <b>{user?.stats?.total_farm_area_ha ?? 0} ha</b>
          <span>Total farm area</span>
        </div>
        <div>
          <b>{user?.community_points ?? 0}</b>
          <span>Community points</span>
        </div>
      </section>

      <div className="profile-grid">
        <section className="panel">
          <PanelTitle title="Farm information" link="Edit" onClick={() => setEditOpen(true)} />
          {[
            ["Primary farm", user?.primary_farm_name || "Not set"],
            ["Farming type", user?.farming_type || "Not set"],
            ["Main crops", user?.main_crops?.length ? user.main_crops.join(", ") : "None added"],
            ["Soil type", user?.soil_type || "Not set"],
            ["Member since", user?.member_since || "Recently joined"],
          ].map(([a, b]) => (
            <div className="info-row" key={a}>
              <span>{a}</span>
              <b>{b}</b>
            </div>
          ))}
        </section>

        <section className="panel">
          <PanelTitle
            title="Community activity"
            link="View community"
            onClick={() => go("community")}
          />
          <div className="profile-stats">
            <div>
              <b>{user?.stats?.posts_count ?? 0}</b>
              <span>Posts</span>
            </div>
            <div>
              <b>{user?.stats?.comments_count ?? 0}</b>
              <span>Answers</span>
            </div>
            <div>
              <b>{user?.stats?.farms_count ?? 0}</b>
              <span>Farms</span>
            </div>
          </div>
          <div className="badge-row">
            {(user?.badges?.length ? user.badges : ["Member"]).map((b) => (
              <span key={b}>
                <Icon name="sprout" /> {b}
              </span>
            ))}
          </div>
        </section>
      </div>

      <Modal open={editOpen} title="Edit farmer profile" onClose={() => setEditOpen(false)}>
        <form onSubmit={saveProfile}>
          <label className="field">
            <span>Full name</span>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
          </label>
          <div className="two-col">
            <label className="field">
              <span>District</span>
              <input value={district} onChange={(e) => setDistrict(e.target.value)} />
            </label>
            <label className="field">
              <span>State</span>
              <input value={stateName} onChange={(e) => setStateName(e.target.value)} />
            </label>
          </div>
          <div className="two-col">
            <label className="field">
              <span>Primary farm</span>
              <input value={primaryFarm} onChange={(e) => setPrimaryFarm(e.target.value)} />
            </label>
            <label className="field">
              <span>Soil type</span>
              <input value={soilType} onChange={(e) => setSoilType(e.target.value)} />
            </label>
          </div>
          <div className="two-col">
            <label className="field">
              <span>Farming type</span>
              <input value={farmingType} onChange={(e) => setFarmingType(e.target.value)} />
            </label>
            <label className="field">
              <span>Years experience</span>
              <input
                type="number"
                min="0"
                value={experienceYears}
                onChange={(e) => setExperienceYears(e.target.value)}
              />
            </label>
          </div>
          <div className="rm-modal-actions">
            <Button variant="ghost" onClick={() => setEditOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save profile</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
