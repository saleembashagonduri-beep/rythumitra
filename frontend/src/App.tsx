import { useEffect, useState } from "react";
import { api, getAuthToken, setAuthToken, UserProfile } from "./api/client";
import { adminNav, farmerNav, Icon, IconName, Logo, PageId } from "./components/Icons";
import {
  applyDomTranslation,
  AppLanguage,
  LANG_STORAGE_KEY,
  LANGUAGE_OPTIONS,
  normalizeLanguage,
} from "./i18n/translator";
import { AdminPage } from "./pages/AdminPages";
import {
  AssistantPage,
  CalendarPage,
  CommunityPage,
  CropDetails,
  DashboardHome,
  DiseasePage,
  GenericModule,
  MarketsPage,
  ProfilePage,
  SoilPage,
  WeatherPage,
} from "./pages/FarmerPages";
import {
  AuthPage,
  Footer,
  Home,
  MarketingPage,
  Onboarding,
  PublicHeader,
} from "./pages/PublicAndAuth";

function Sidebar({
  page,
  go,
  admin,
  user,
}: {
  page: PageId;
  go: (p: PageId) => void;
  admin: boolean;
  user: UserProfile | null;
}) {
  return (
    <aside className="sidebar">
      <button className="logo-button" onClick={() => go("home")}>
        <Logo dark />
      </button>
      <nav>
        <small>{admin ? "ADMINISTRATION" : "FARM INTELLIGENCE"}</small>
        {(admin ? adminNav : farmerNav).map(([label, id, icon]) => (
          <button key={id} className={page === id ? "active" : ""} onClick={() => go(id)}>
            <Icon name={icon} />
            <span>{label}</span>
            {id === "assistant" && <i>AI</i>}
          </button>
        ))}
      </nav>
      <div className="sidebar-upgrade">
        <Icon name={admin ? "shield" : "spark"} />
        <b>{admin ? "System healthy" : "Mitra Pro"}</b>
        <span>{admin ? "All services operational" : "Unlock deeper farm insights"}</span>
        <button onClick={() => go(admin ? "dashboard" : "admin")}>
          {admin ? "Farmer view" : "Admin portal"}
        </button>
      </div>
      <button className="user-mini" onClick={() => go("profile")}>
        <span>{user?.initials || "?"}</span>
        <div>
          <b>{user?.full_name || "Account"}</b>
          <small>
            {admin
              ? "Administrator"
              : user?.primary_farm_name || user?.district || user?.country || "No farm configured"}
          </small>
        </div>
        <i>•••</i>
      </button>
    </aside>
  );
}

function PageBody({
  page,
  go,
  user,
  onUserUpdated,
  appLanguage,
  onLanguageChange,
  selectedCropId,
  onSelectCrop,
  notify,
  onNotificationsChanged,
}: {
  page: PageId;
  go: (p: PageId) => void;
  user: UserProfile | null;
  onUserUpdated: (u: UserProfile | null) => void;
  appLanguage: AppLanguage;
  onLanguageChange: (lang: AppLanguage) => void;
  selectedCropId: number;
  onSelectCrop: (id: number) => void;
  notify: (msg: string) => void;
  onNotificationsChanged: () => void;
}) {
  if (page === "dashboard") return <DashboardHome go={go} notify={notify} />;
  if (["farms", "crops", "schemes", "knowledge", "notifications"].includes(page)) {
    return (
      <GenericModule
        page={page}
        go={go}
        user={user}
        onSelectCrop={onSelectCrop}
        notify={notify}
        onNotificationsChanged={onNotificationsChanged}
      />
    );
  }
  if (page === "weather") return <WeatherPage user={user} notify={notify} />;
  if (page === "disease")
    return (
      <DiseasePage notify={notify} appLanguage={appLanguage} onLanguageChange={onLanguageChange} />
    );
  if (page === "markets") return <MarketsPage user={user} notify={notify} />;
  if (page === "assistant")
    return (
      <AssistantPage
        notify={notify}
        appLanguage={appLanguage}
        onLanguageChange={onLanguageChange}
      />
    );
  if (page === "soil") return <SoilPage notify={notify} />;
  if (page === "crop-details")
    return <CropDetails cropId={selectedCropId} go={go} notify={notify} />;
  if (page === "calendar") return <CalendarPage user={user} notify={notify} />;
  if (page === "community") return <CommunityPage user={user} notify={notify} />;
  if (page === "profile")
    return <ProfilePage user={user} onUserUpdated={onUserUpdated} go={go} notify={notify} />;
  if (["admin", "users", "content", "analytics"].includes(page))
    return <AdminPage page={page} notify={notify} />;
  return <DashboardHome go={go} notify={notify} />;
}

function DashboardShell({
  page,
  go,
  user,
  onUserUpdated,
  appLanguage,
  onLanguageChange,
  notify,
}: {
  page: PageId;
  go: (p: PageId) => void;
  user: UserProfile | null;
  onUserUpdated: (u: UserProfile | null) => void;
  appLanguage: AppLanguage;
  onLanguageChange: (lang: AppLanguage) => void;
  notify: (msg: string) => void;
}) {
  const [navOpen, setNavOpen] = useState(false);
  const [selectedCropId, setSelectedCropId] = useState(1);
  const [searchQuery, setSearchQuery] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);
  const admin = ["admin", "users", "content", "analytics"].includes(page);

  const refreshNotifBadge = () => {
    api
      .notifications()
      .then((r) => setUnreadCount(r.unread_count))
      .catch(() => {});
  };

  useEffect(() => {
    refreshNotifBadge();
  }, [page]);

  const handleGlobalSearch = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key !== "Enter" || !searchQuery.trim()) return;
    const q = searchQuery.toLowerCase();
    if (q.includes("rice") || q.includes("cotton") || q.includes("crop")) go("crops");
    else if (q.includes("farm") || q.includes("valley")) go("farms");
    else if (q.includes("weather") || q.includes("rain")) go("weather");
    else if (q.includes("market") || q.includes("price")) go("markets");
    else if (q.includes("soil") || q.includes("ph")) go("soil");
    else if (q.includes("disease") || q.includes("scan")) go("disease");
    else go("assistant");
    setSearchQuery("");
  };

  const handleLangChange = async (lang: string) => {
    const normalized = normalizeLanguage(lang);
    onLanguageChange(normalized);
    try {
      const res = await api.updateProfile({ preferred_language: normalized });
      onUserUpdated(res.user);
      notify(`Language switched to ${normalized}`);
    } catch {
      notify(`Language switched to ${normalized}`);
    }
  };

  return (
    <div className="app-shell">
      <div className={navOpen ? "sidebar-wrap open" : "sidebar-wrap"}>
        <Sidebar
          page={page}
          go={(p) => {
            go(p);
            setNavOpen(false);
          }}
          admin={admin}
          user={user}
        />
      </div>
      <main className="app-main">
        <header className="app-topbar">
          <button className="mobile-menu" onClick={() => setNavOpen(!navOpen)}>
            <Icon name="menu" />
          </button>
          <div className="global-search">
            <Icon name="search" size={17} />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={handleGlobalSearch}
              placeholder="Search farms, crops, or ask Mitra..."
            />
            <kbd>⌘ K</kbd>
          </div>
          <div>
            <select
              className="language"
              value={appLanguage}
              onChange={(e) => handleLangChange(e.target.value)}
              aria-label="Language"
              title="Translate app language"
            >
              {LANGUAGE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.short} · {opt.value === "English" ? "EN" : opt.value}
                </option>
              ))}
            </select>
            <button
              className="icon-button"
              onClick={() => go("notifications")}
              aria-label="Notifications"
            >
              <Icon name="bell" />
              {unreadCount > 0 && <span />}
            </button>
            <div className="top-avatar" onClick={() => go("profile")} style={{ cursor: "pointer" }}>
              {user?.initials || "?"}
            </div>
          </div>
        </header>

        <div className="page-content">
          <PageBody
            page={page}
            go={go}
            user={user}
            onUserUpdated={onUserUpdated}
            appLanguage={appLanguage}
            onLanguageChange={onLanguageChange}
            selectedCropId={selectedCropId}
            onSelectCrop={setSelectedCropId}
            notify={notify}
            onNotificationsChanged={refreshNotifBadge}
          />
        </div>

        <nav className="mobile-bottom">
          {[
            ["dashboard", "grid"],
            ["farms", "farm"],
            ["assistant", "spark"],
            ["weather", "cloud"],
            ["profile", "people"],
          ].map(([id, icon]) => (
            <button
              className={page === id ? "active" : ""}
              key={id}
              onClick={() => go(id as PageId)}
            >
              <Icon name={icon as IconName} />
              <span>{id === "dashboard" ? "Home" : id}</span>
            </button>
          ))}
        </nav>
      </main>
    </div>
  );
}

export default function App() {
  const initial = (window.location.hash.replace("#/", "") || "home") as PageId;
  const [page, setPage] = useState<PageId>(initial);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authChecked, setAuthChecked] = useState<boolean>(() => !getAuthToken());
  const [toast, setToast] = useState("");
  const [appLanguage, setAppLanguage] = useState<AppLanguage>(() => {
    try {
      return normalizeLanguage(localStorage.getItem(LANG_STORAGE_KEY));
    } catch {
      return "English";
    }
  });

  const changeAppLanguage = (lang: AppLanguage) => {
    setAppLanguage(lang);
    try {
      localStorage.setItem(LANG_STORAGE_KEY, lang);
    } catch {
      // ignore storage errors
    }
  };

  useEffect(() => {
    if (user?.preferred_language) {
      const normalized = normalizeLanguage(user.preferred_language);
      setAppLanguage(normalized);
      try {
        localStorage.setItem(LANG_STORAGE_KEY, normalized);
      } catch {
        // ignore storage errors
      }
    }
  }, [user?.preferred_language]);

  useEffect(() => {
    const run = () => applyDomTranslation(appLanguage, document.body);
    run();
    const timer = window.setTimeout(run, 180);
    let rafId = 0;
    const observer = new MutationObserver(() => {
      if (rafId) cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(run);
    });
    observer.observe(document.body, { childList: true, subtree: true });
    return () => {
      window.clearTimeout(timer);
      if (rafId) cancelAnimationFrame(rafId);
      observer.disconnect();
    };
  }, [appLanguage, page]);

  const notify = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(""), 3200);
  };

  const go = (p: PageId) => {
    setPage(p);
    window.location.hash = `/${p}`;
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  useEffect(() => {
    const handler = () => setPage((window.location.hash.replace("#/", "") || "home") as PageId);
    window.addEventListener("hashchange", handler);
    if (getAuthToken()) {
      api
        .me()
        .then((r) => setUser(r.user))
        .catch(() => {
          setAuthToken(null);
          setUser(null);
        })
        .finally(() => setAuthChecked(true));
    }
    return () => window.removeEventListener("hashchange", handler);
  }, []);

  const publicPage = ["home", "about", "features", "contact"].includes(page);
  const authPage = ["login", "register"].includes(page);

  useEffect(() => {
    if (authChecked && !publicPage && !authPage && !user) {
      go("login");
    }
  }, [authChecked, publicPage, authPage, user, page]);

  return (
    <>
      {authPage ? (
        <AuthPage page={page} go={go} onAuth={setUser} />
      ) : page === "onboarding" ? (
        <Onboarding go={go} user={user} onUserUpdated={setUser} />
      ) : !publicPage ? (
        <DashboardShell
          page={page}
          go={go}
          user={user}
          onUserUpdated={setUser}
          appLanguage={appLanguage}
          onLanguageChange={changeAppLanguage}
          notify={notify}
        />
      ) : (
        <div className="site">
          <PublicHeader
            page={page}
            go={go}
            appLanguage={appLanguage}
            onLanguageChange={changeAppLanguage}
          />
          {page === "home" ? <Home go={go} /> : <MarketingPage page={page} go={go} />}
          <Footer go={go} />
        </div>
      )}
      {toast && <div className="rm-toast">{toast}</div>}
    </>
  );
}
