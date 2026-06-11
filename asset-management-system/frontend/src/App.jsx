import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:4310/api";
const STORAGE_KEY = "asset-management-system-session";
const NAV_ORDER = ["dashboard", "assets", "newasset", "allocation", "maintenance", "transfer", "depreciation", "scrap", "reports"];
const DEFAULT_ROLE_CODE = "ADMINISTRATOR";
const DEFAULT_PASSWORD = "Password@123";
const ROLE_LOGIN_PRESETS = {
  ADMINISTRATOR: {
    label: "Administrator",
    username: "asset_admin",
    password: DEFAULT_PASSWORD,
  },
  ASSET_MANAGER: {
    label: "Asset Manager",
    username: "asset_manager",
    password: DEFAULT_PASSWORD,
  },
  DEPARTMENT_USER: {
    label: "Department User",
    username: "dept_user",
    password: DEFAULT_PASSWORD,
  },
  AUDITOR: {
    label: "Auditor",
    username: "asset_auditor",
    password: DEFAULT_PASSWORD,
  },
};

const currencyFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

const dateFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
});

const initialAssetForm = {
  asset_code: "",
  asset_name: "",
  category: "IT Equipment",
  sub_category: "Laptop",
  brand: "",
  model: "",
  serial_number: "",
  purchase_cost: "",
  purchase_date: "",
  vendor_id: "",
  vendor_name: "",
  warranty_till: "",
  asset_condition: "New",
  office_id: "",
  location_label: "",
  department: "IT Cell",
  custodian_employee_id: "",
  custodian_name: "",
  barcode: "",
  description: "",
  status: "Active",
  useful_life_years: 5,
  salvage_value: 0,
};

const initialAllocationForm = {
  asset_id: "",
  employee_id: "",
  employee_name: "",
  department: "Operations",
  issue_date: todayValue(),
  expected_return_date: "",
  allocation_type: "Permanent",
  approval_status: "APPROVED",
  status: "ASSIGNED",
  notes: "",
};

const initialMaintenanceForm = {
  asset_id: "",
  problem: "",
  vendor_id: "",
  vendor_name: "",
  engineer_name: "",
  raised_date: todayValue(),
  next_service_date: "",
  maintenance_type: "Breakdown",
  status: "OPEN",
  remarks: "",
};

const initialTransferForm = {
  asset_id: "",
  from_office_id: "",
  from_location: "",
  to_office_id: "",
  to_location: "",
  transfer_date: todayValue(),
  approved_by: "",
  transport_details: "",
  handover_status: "Pending",
  receipt_status: "Not Received",
  status: "IN_TRANSIT",
  remarks: "",
};

const initialDisposalForm = {
  asset_id: "",
  reason: "",
  committee_review: "Pending",
  expected_salvage: 0,
  status: "UNDER_REVIEW",
  approved_date: "",
  disposed_date: "",
  remarks: "",
};

function todayValue() {
  return new Date().toISOString().slice(0, 10);
}

function createLoginForm(roleCode = DEFAULT_ROLE_CODE) {
  const preset = ROLE_LOGIN_PRESETS[roleCode] || ROLE_LOGIN_PRESETS[DEFAULT_ROLE_CODE];
  return {
    username: preset.username,
    password: preset.password,
    role_code: roleCode,
  };
}

function App() {
  const [session, setSession] = useState(() => {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  });
  const [activeScreen, setActiveScreen] = useState("dashboard");
  const [lookups, setLookups] = useState({
    roles: [],
    offices: [],
    employees: [],
    vendors: [],
    categories: [],
    sub_categories: {},
    departments: [],
    asset_statuses: [],
    screen_labels: {},
  });
  const [assetChoices, setAssetChoices] = useState([]);
  const [dashboardData, setDashboardData] = useState({ summary: {}, categories: [], recent_activities: [] });
  const [assetData, setAssetData] = useState({ items: [], summary: {} });
  const [allocationData, setAllocationData] = useState({ items: [], summary: {} });
  const [maintenanceData, setMaintenanceData] = useState({ items: [], summary: {} });
  const [transferData, setTransferData] = useState({ items: [] });
  const [lifecycleData, setLifecycleData] = useState({ summary: {}, items: [] });
  const [disposalData, setDisposalData] = useState({ items: [] });
  const [reportData, setReportData] = useState({ summary: {}, items: [] });
  const [assetFilters, setAssetFilters] = useState({ search: "", category: "All Categories", status: "All Status" });
  const deferredSearch = useDeferredValue(assetFilters.search);
  const [loginForm, setLoginForm] = useState(() => createLoginForm());
  const [assetForm, setAssetForm] = useState(initialAssetForm);
  const [editingAssetId, setEditingAssetId] = useState(null);
  const [allocationForm, setAllocationForm] = useState(initialAllocationForm);
  const [maintenanceForm, setMaintenanceForm] = useState(initialMaintenanceForm);
  const [transferForm, setTransferForm] = useState(initialTransferForm);
  const [disposalForm, setDisposalForm] = useState(initialDisposalForm);
  const [busyKey, setBusyKey] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const screens = session?.user?.screens || [];
  const actions = session?.user?.actions || {};

  const screenLabels = {
    dashboard: "Dashboard",
    assets: "Asset Register",
    newasset: "Add / Update Asset",
    allocation: "Asset Allocation",
    maintenance: "Maintenance",
    transfer: "Transfer / Movement",
    depreciation: "Depreciation & Lifecycle",
    scrap: "Disposal / Scrap",
    reports: "Reports",
    ...(lookups.screen_labels || {}),
  };

  useEffect(() => {
    if (session) {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    } else {
      window.localStorage.removeItem(STORAGE_KEY);
    }
  }, [session]);

  useEffect(() => {
    if (session && !screens.includes(activeScreen)) {
      setActiveScreen(screens[0] || "dashboard");
    }
  }, [activeScreen, screens, session]);

  useEffect(() => {
    if (!session?.token) {
      return;
    }

    Promise.all([loadLookups(), loadAssetChoices(), loadDashboard()]).catch(handleError);
  }, [session?.token]);

  useEffect(() => {
    if (!session?.token) {
      return;
    }

    if (activeScreen === "assets" || activeScreen === "newasset") {
      loadAssets().catch(handleError);
      return;
    }

    const loaderMap = {
      dashboard: loadDashboard,
      allocation: loadAllocations,
      maintenance: loadMaintenance,
      transfer: loadTransfers,
      depreciation: loadLifecycle,
      scrap: loadDisposals,
      reports: loadReports,
    };
    const loader = loaderMap[activeScreen];
    if (loader) {
      loader().catch(handleError);
    }
  }, [session?.token, activeScreen, deferredSearch, assetFilters.category, assetFilters.status]);

  const assetOptions = useMemo(() => assetChoices.filter(Boolean), [assetChoices]);

  function handleError(error) {
    setErrorMessage(error.message || "Something went wrong.");
    setSuccessMessage("");
  }

  function setLoading(key, isBusy) {
    setBusyKey(isBusy ? key : "");
  }

  function handleLoginRoleChange(roleCode) {
    setLoginForm(createLoginForm(roleCode));
    setErrorMessage("");
  }

  async function request(path, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };

    if (session?.token) {
      headers.Authorization = `Bearer ${session.token}`;
    }

    const response = await fetch(`${API_BASE}${path}`, {
      method: options.method || "GET",
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined,
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || data.message || "Request failed.");
    }
    return data;
  }

  async function loadLookups() {
    const data = await request("/lookups");
    setLookups(data);
    if (!loginForm.role_code && data.roles.length) {
      setLoginForm((current) => ({ ...current, role_code: data.roles[0].code }));
    }
  }

  async function loadDashboard() {
    const data = await request("/dashboard");
    setDashboardData(data);
  }

  async function loadAssets() {
    const params = new URLSearchParams();
    if (deferredSearch) params.set("search", deferredSearch);
    if (assetFilters.category !== "All Categories") params.set("category", assetFilters.category);
    if (assetFilters.status !== "All Status") params.set("status", assetFilters.status);
    const data = await request(`/assets${params.toString() ? `?${params.toString()}` : ""}`);
    setAssetData(data);
  }

  async function loadAssetChoices() {
    const data = await request("/assets");
    setAssetChoices(data.items);
  }

  async function loadAllocations() {
    const data = await request("/allocations");
    setAllocationData(data);
  }

  async function loadMaintenance() {
    const data = await request("/maintenance");
    setMaintenanceData(data);
  }

  async function loadTransfers() {
    const data = await request("/transfers");
    setTransferData(data);
  }

  async function loadLifecycle() {
    const data = await request("/lifecycle");
    setLifecycleData(data);
  }

  async function loadDisposals() {
    const data = await request("/disposals");
    setDisposalData(data);
  }

  async function loadReports() {
    const data = await request("/reports");
    setReportData(data);
  }

  async function refreshAfterMutation(screenHint = activeScreen) {
    await Promise.all([loadAssetChoices(), loadDashboard()]);
    const loaders = {
      assets: loadAssets,
      newasset: loadAssets,
      allocation: loadAllocations,
      maintenance: loadMaintenance,
      transfer: loadTransfers,
      depreciation: loadLifecycle,
      scrap: loadDisposals,
      reports: loadReports,
    };
    if (loaders[screenHint]) {
      await loaders[screenHint]();
    }
  }

  async function handleLogin(event) {
    event.preventDefault();
    setLoading("login", true);
    setErrorMessage("");
    try {
      const data = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(loginForm),
      }).then(async (response) => {
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) {
          throw new Error(payload.detail || "Unable to login.");
        }
        return payload;
      });
      setSession(data);
      setSuccessMessage("");
      setErrorMessage("");
      setActiveScreen(data.user.screens[0] || "dashboard");
    } catch (error) {
      handleError(error);
    } finally {
      setLoading("login", false);
    }
  }

  async function handleLogout() {
    try {
      if (session?.token) {
        await request("/auth/logout", { method: "POST" });
      }
    } catch (error) {
      console.warn(error);
    } finally {
      setSession(null);
      setSuccessMessage("");
      setErrorMessage("");
      setLoginForm(createLoginForm());
      setAssetForm(initialAssetForm);
      setEditingAssetId(null);
    }
  }

  async function submitAsset(event) {
    event.preventDefault();
    setLoading("asset", true);
    setErrorMessage("");
    try {
      const payload = castAssetPayload(assetForm);
      if (editingAssetId) {
        await request(`/assets/${editingAssetId}`, { method: "PUT", body: payload });
        setSuccessMessage("Asset updated successfully.");
      } else {
        await request("/assets", { method: "POST", body: payload });
        setSuccessMessage("Asset created successfully.");
      }
      setAssetForm(initialAssetForm);
      setEditingAssetId(null);
      await refreshAfterMutation("assets");
      startTransition(() => setActiveScreen("assets"));
    } catch (error) {
      handleError(error);
    } finally {
      setLoading("asset", false);
    }
  }

  async function submitAllocation(event) {
    event.preventDefault();
    setLoading("allocation", true);
    setErrorMessage("");
    try {
      await request("/allocations", { method: "POST", body: castFormPayload(allocationForm) });
      setSuccessMessage("Asset allocation saved.");
      setAllocationForm(initialAllocationForm);
      await refreshAfterMutation("allocation");
    } catch (error) {
      handleError(error);
    } finally {
      setLoading("allocation", false);
    }
  }

  async function submitMaintenance(event) {
    event.preventDefault();
    setLoading("maintenance", true);
    setErrorMessage("");
    try {
      await request("/maintenance", { method: "POST", body: castFormPayload(maintenanceForm) });
      setSuccessMessage("Maintenance ticket created.");
      setMaintenanceForm(initialMaintenanceForm);
      await refreshAfterMutation("maintenance");
    } catch (error) {
      handleError(error);
    } finally {
      setLoading("maintenance", false);
    }
  }

  async function submitTransfer(event) {
    event.preventDefault();
    setLoading("transfer", true);
    setErrorMessage("");
    try {
      await request("/transfers", { method: "POST", body: castFormPayload(transferForm) });
      setSuccessMessage("Transfer request recorded.");
      setTransferForm(initialTransferForm);
      await refreshAfterMutation("transfer");
    } catch (error) {
      handleError(error);
    } finally {
      setLoading("transfer", false);
    }
  }

  async function submitDisposal(event) {
    event.preventDefault();
    setLoading("disposal", true);
    setErrorMessage("");
    try {
      await request("/disposals", { method: "POST", body: castFormPayload(disposalForm) });
      setSuccessMessage("Disposal proposal submitted.");
      setDisposalForm(initialDisposalForm);
      await refreshAfterMutation("scrap");
    } catch (error) {
      handleError(error);
    } finally {
      setLoading("disposal", false);
    }
  }

  function editAsset(asset) {
    setEditingAssetId(asset.id);
    setAssetForm({
      asset_code: asset.asset_code || "",
      asset_name: asset.asset_name || "",
      category: asset.category || "IT Equipment",
      sub_category: asset.sub_category || "",
      brand: asset.brand || "",
      model: asset.model || "",
      serial_number: asset.serial_number || "",
      purchase_cost: asset.purchase_cost || "",
      purchase_date: toInputDate(asset.purchase_date),
      vendor_id: asset.vendor_id || "",
      vendor_name: asset.vendor_display || asset.vendor_name || "",
      warranty_till: toInputDate(asset.warranty_till),
      asset_condition: asset.asset_condition || "New",
      office_id: asset.office_id || "",
      location_label: asset.location_label || "",
      department: asset.department || "",
      custodian_employee_id: asset.custodian_employee_id || "",
      custodian_name: asset.custodian_name || "",
      barcode: asset.barcode || "",
      description: asset.description || "",
      status: asset.status || "Active",
      useful_life_years: asset.useful_life_years || 5,
      salvage_value: asset.salvage_value || 0,
    });
    startTransition(() => setActiveScreen("newasset"));
  }

  function resetAssetEditor() {
    setEditingAssetId(null);
    setAssetForm(initialAssetForm);
  }

  function applyEmployeeSelection(setter, employeeId) {
    const employee = lookups.employees.find((item) => String(item.employee_id) === String(employeeId));
    setter((current) => ({
      ...current,
      employee_id: employeeId,
      employee_name: employee?.employee_name || current.employee_name,
      department: employee?.designation || current.department,
    }));
  }

  if (!session) {
    return (
      <LoginScreen
        busy={busyKey === "login"}
        errorMessage={errorMessage}
        form={loginForm}
        onChange={setLoginForm}
        onRoleChange={handleLoginRoleChange}
        onSubmit={handleLogin}
      />
    );
  }

  return (
    <div className="app-shell">
      <HeroHeader session={session} />
      <div className="mt-6 grid gap-6 lg:grid-cols-[300px_1fr]">
        <Sidebar
          activeScreen={activeScreen}
          labels={screenLabels}
          screens={screens}
          session={session}
          onLogout={handleLogout}
          onNavigate={(screen) => startTransition(() => setActiveScreen(screen))}
        />
        <main className="space-y-6">
          <FeedbackStrip errorMessage={errorMessage} successMessage={successMessage} />

          {activeScreen === "dashboard" && (
            <DashboardScreen data={dashboardData} onExport={() => downloadJson("dashboard-summary.json", dashboardData)} />
          )}

          {activeScreen === "assets" && (
            <AssetsScreen
              actions={actions}
              assetData={assetData}
              assetFilters={assetFilters}
              assetOptions={assetOptions}
              busy={busyKey === "asset"}
              categories={lookups.categories}
              onCreateNew={() => {
                resetAssetEditor();
                startTransition(() => setActiveScreen("newasset"));
              }}
              onEdit={editAsset}
              onFilterChange={setAssetFilters}
            />
          )}

          {activeScreen === "newasset" && (
            <AssetEditorScreen
              actions={actions}
              assetForm={assetForm}
              busy={busyKey === "asset"}
              categories={lookups.categories}
              departments={lookups.departments}
              editingAssetId={editingAssetId}
              employees={lookups.employees}
              offices={lookups.offices}
              onCancel={resetAssetEditor}
              onChange={setAssetForm}
              onSubmit={submitAsset}
              statuses={lookups.asset_statuses}
              subCategories={lookups.sub_categories}
              vendors={lookups.vendors}
            />
          )}

          {activeScreen === "allocation" && (
            <AllocationScreen
              actions={actions}
              assetOptions={assetOptions}
              busy={busyKey === "allocation"}
              data={allocationData}
              employees={lookups.employees}
              form={allocationForm}
              onChange={setAllocationForm}
              onEmployeePick={(employeeId) => applyEmployeeSelection(setAllocationForm, employeeId)}
              onSubmit={submitAllocation}
            />
          )}

          {activeScreen === "maintenance" && (
            <MaintenanceScreen
              actions={actions}
              assetOptions={assetOptions}
              busy={busyKey === "maintenance"}
              data={maintenanceData}
              form={maintenanceForm}
              onChange={setMaintenanceForm}
              onSubmit={submitMaintenance}
              vendors={lookups.vendors}
            />
          )}

          {activeScreen === "transfer" && (
            <TransferScreen
              actions={actions}
              assetOptions={assetOptions}
              busy={busyKey === "transfer"}
              data={transferData}
              form={transferForm}
              offices={lookups.offices}
              onChange={setTransferForm}
              onSubmit={submitTransfer}
            />
          )}

          {activeScreen === "depreciation" && <LifecycleScreen data={lifecycleData} />}

          {activeScreen === "scrap" && (
            <DisposalScreen
              actions={actions}
              assetOptions={assetOptions}
              busy={busyKey === "disposal"}
              data={disposalData}
              form={disposalForm}
              onChange={setDisposalForm}
              onSubmit={submitDisposal}
            />
          )}

          {activeScreen === "reports" && <ReportsScreen data={reportData} offices={lookups.offices} />}
        </main>
      </div>
    </div>
  );
}

function LoginScreen({ form, onChange, onRoleChange, onSubmit, busy, errorMessage }) {
  return (
    <div className="app-shell flex items-center justify-center">
      <div className="glass-card grid w-full max-w-6xl overflow-hidden lg:grid-cols-[1.2fr_0.8fr]">
        <div className="relative overflow-hidden bg-gradient-to-br from-slate-950 via-sky-900 to-cyan-500 p-10 text-white">
          <div className="absolute -left-14 top-10 h-40 w-40 rounded-full bg-white/10 blur-3xl" />
          <div className="absolute right-0 top-0 h-52 w-52 rounded-full bg-cyan-200/15 blur-3xl" />
          <div className="relative">
            <div className="chip border-white/15 bg-white/10 text-cyan-50">Asset Control</div>
            <h1 className="mt-6 max-w-xl text-4xl font-bold leading-tight md:text-5xl">
              Asset Management System
            </h1>
            <div className="mt-8 flex flex-wrap gap-3">
              {Object.values(ROLE_LOGIN_PRESETS).map((preset) => (
                <span key={preset.label} className="rounded-full border border-white/15 bg-white/10 px-4 py-2 text-sm">
                  {preset.label}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="bg-white/80 p-8 md:p-10">
          <div className="mx-auto max-w-md">
            <h2 className="section-title">Sign In</h2>

            <form className="mt-8 space-y-4" onSubmit={onSubmit}>
              <Field label="Select Role">
                <select
                  value={form.role_code}
                  onChange={(event) => onRoleChange(event.target.value)}
                >
                  {Object.entries(ROLE_LOGIN_PRESETS).map(([roleCode, preset]) => (
                    <option key={roleCode} value={roleCode}>{preset.label}</option>
                  ))}
                </select>
              </Field>

              <Field label="User ID">
                <input
                  value={form.username}
                  onChange={(event) => onChange((current) => ({ ...current, username: event.target.value }))}
                  placeholder="Enter username"
                />
              </Field>

              <Field label="Password">
                <input
                  type="password"
                  value={form.password}
                  onChange={(event) => onChange((current) => ({ ...current, password: event.target.value }))}
                  placeholder="Enter password"
                />
              </Field>

              {errorMessage && <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{errorMessage}</div>}

              <button className="btn-primary w-full" disabled={busy} type="submit">
                {busy ? "Signing In..." : "Login"}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}

function HeroHeader({ session }) {
  return (
    <section className="glass-card relative overflow-hidden bg-gradient-to-r from-slate-950 via-sky-900 to-cyan-500 px-8 py-7 text-white">
      <div className="absolute -right-10 -top-10 h-44 w-44 rounded-full bg-white/10 blur-3xl" />
      <div className="absolute bottom-0 right-24 h-24 w-24 rounded-full bg-cyan-300/20 blur-2xl" />
      <div className="relative flex flex-col gap-3">
        <div>
          <div className="chip border-white/15 bg-white/10 text-cyan-50">{session.user.role_name} Panel</div>
          <h1 className="mt-4 text-3xl font-bold md:text-4xl">Asset Management System</h1>
        </div>
      </div>
    </section>
  );
}

function Sidebar({ session, screens, labels, activeScreen, onNavigate, onLogout }) {
  return (
    <aside className="glass-card flex h-full flex-col p-5">
      <div className="rounded-[1.7rem] bg-gradient-to-br from-slate-950 via-sky-900 to-cyan-500 p-5 text-white">
        <div className="flex items-center gap-4">
          <div className="grid h-12 w-12 place-items-center rounded-2xl bg-white/15 text-lg font-bold">AM</div>
          <div>
            <p className="font-semibold">Corporate Assets</p>
            <p className="text-xs text-sky-100">{session.user.full_name}</p>
          </div>
        </div>
      </div>

      <div className="mt-6 space-y-2">
        {NAV_ORDER.filter((screen) => screens.includes(screen)).map((screen) => (
          <button
            key={screen}
            className={
              activeScreen === screen
                ? "w-full rounded-2xl bg-gradient-to-r from-sky-700 to-cyan-500 px-4 py-3 text-left text-sm font-semibold text-white shadow-lg shadow-sky-200"
                : "w-full rounded-2xl bg-white px-4 py-3 text-left text-sm font-semibold text-slate-700 transition hover:-translate-y-0.5 hover:bg-sky-50"
            }
            onClick={() => onNavigate(screen)}
            type="button"
          >
            {labels[screen]}
          </button>
        ))}
      </div>

      <button className="btn-secondary mt-auto w-full" onClick={onLogout} type="button">
        Logout
      </button>
    </aside>
  );
}

function FeedbackStrip({ errorMessage, successMessage }) {
  if (!errorMessage && !successMessage) {
    return null;
  }

  return (
    <div className={errorMessage ? "surface-card border-rose-200 bg-rose-50/90 p-4 text-sm text-rose-700" : "surface-card border-emerald-200 bg-emerald-50/90 p-4 text-sm text-emerald-700"}>
      {errorMessage || successMessage}
    </div>
  );
}

function DashboardScreen({ data, onExport }) {
  const summary = data.summary || {};
  const maxCategory = Math.max(...(data.categories || []).map((item) => item.total), 1);

  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={<button className="btn-primary" onClick={onExport} type="button">Download Summary</button>}
        title="Dashboard"
      />
      <div className="space-y-6 p-6">
        <div className="grid gap-4 xl:grid-cols-4 md:grid-cols-2">
          <MetricCard label="Total Assets" value={summary.total_assets || 0} />
          <MetricCard label="Assigned Assets" value={summary.assigned_assets || 0} />
          <MetricCard label="Under Maintenance" value={summary.under_maintenance || 0} />
          <MetricCard label="Retired / Scrap" value={summary.retired_scrap || 0} />
        </div>

        <div className="grid gap-6 xl:grid-cols-2">
          <div className="surface-card p-6">
            <div className="text-lg font-semibold text-slate-900">Assets by Category</div>
            <div className="mt-6 flex h-72 items-end justify-between gap-4 rounded-[1.5rem] border border-dashed border-sky-200 bg-gradient-to-b from-sky-50 to-white p-5">
              {(data.categories || []).length ? (
                data.categories.map((item) => (
                  <div key={item.category} className="flex h-full flex-1 flex-col justify-end">
                    <div
                      className="rounded-t-3xl bg-gradient-to-b from-cyan-400 to-sky-900 transition-all"
                      style={{ height: `${Math.max(16, Math.round((item.total / maxCategory) * 100))}%` }}
                    />
                    <div className="mt-3 text-center text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
                      {item.category}
                    </div>
                    <div className="mt-1 text-center text-sm font-bold text-slate-900">{item.total}</div>
                  </div>
                ))
              ) : (
                <EmptyState message="No asset categories are available yet." />
              )}
            </div>
          </div>

          <div className="surface-card p-6">
            <div className="text-lg font-semibold text-slate-900">Recent Activities</div>
            <div className="mt-5 space-y-4">
              {(data.recent_activities || []).length ? (
                data.recent_activities.map((activity, index) => (
                  <div key={`${activity.title}-${index}`} className="relative rounded-[1.4rem] border border-slate-100 bg-slate-50/80 p-4 pl-6">
                    <div className="absolute left-4 top-6 h-2.5 w-2.5 rounded-full bg-cyan-500" />
                    <div className="text-sm font-semibold text-slate-900">{activity.title}</div>
                    <div className="mt-1 text-sm text-slate-500">{activity.detail}</div>
                    <div className="mt-3 text-xs uppercase tracking-[0.18em] text-slate-400">{formatDate(activity.time)}</div>
                  </div>
                ))
              ) : (
                <EmptyState message="Recent asset activities will appear here as records are created." />
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function AssetsScreen({ assetData, assetFilters, onFilterChange, categories, actions, onCreateNew, onEdit }) {
  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          <div className="flex flex-wrap gap-3">
            <button className="btn-secondary" type="button">Import</button>
            {actions.can_manage_assets && (
              <button className="btn-primary" onClick={onCreateNew} type="button">
                Add New
              </button>
            )}
          </div>
        }
        title="Asset Register / Asset List"
      />
      <div className="space-y-6 p-6">
        <div className="grid gap-4 md:grid-cols-[1.4fr_0.8fr_0.8fr_auto]">
          <input
            placeholder="Search by asset code, serial, employee, branch..."
            value={assetFilters.search}
            onChange={(event) => onFilterChange((current) => ({ ...current, search: event.target.value }))}
          />
          <select
            value={assetFilters.category}
            onChange={(event) => onFilterChange((current) => ({ ...current, category: event.target.value }))}
          >
            <option>All Categories</option>
            {categories.map((category) => (
              <option key={category}>{category}</option>
            ))}
          </select>
          <select
            value={assetFilters.status}
            onChange={(event) => onFilterChange((current) => ({ ...current, status: event.target.value }))}
          >
            <option>All Status</option>
            {["Active", "Allocated", "Maintenance", "In Transit", "Under Disposal", "Disposed", "Retired"].map((status) => (
              <option key={status}>{status}</option>
            ))}
          </select>
          <button className="btn-primary" type="button">Search</button>
        </div>

        <div className="grid gap-4 md:grid-cols-4">
          <MetricCard label="Visible Assets" value={assetData.summary.total || 0} compact />
          <MetricCard label="Assigned" value={assetData.summary.assigned || 0} compact />
          <MetricCard label="Maintenance Due" value={assetData.summary.maintenance_due || 0} compact />
          <MetricCard label="Disposed" value={assetData.summary.disposed || 0} compact />
        </div>

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Asset Code</th>
                <th>Asset Name</th>
                <th>Category</th>
                <th>Location</th>
                <th>Custodian</th>
                <th>Purchase Date</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {assetData.items.length ? (
                assetData.items.map((asset) => (
                  <tr key={asset.id}>
                    <td className="font-semibold text-slate-900">{asset.asset_code}</td>
                    <td>{asset.asset_name}</td>
                    <td>{asset.category}</td>
                    <td>{asset.display_location}</td>
                    <td>{asset.custodian_display}</td>
                    <td>{formatDate(asset.purchase_date)}</td>
                    <td><StatusTag status={asset.status} /></td>
                    <td>
                      <div className="flex gap-2">
                        <button className="btn-secondary px-3 py-2 text-xs" type="button">View</button>
                        {actions.can_manage_assets && (
                          <button className="btn-primary px-3 py-2 text-xs" onClick={() => onEdit(asset)} type="button">
                            Edit
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="8">
                    <EmptyState message="No assets matched the current filters." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function AssetEditorScreen({
  actions,
  assetForm,
  onChange,
  onSubmit,
  busy,
  editingAssetId,
  onCancel,
  categories,
  subCategories,
  vendors,
  offices,
  departments,
  employees,
  statuses,
}) {
  if (!actions.can_manage_assets) {
    return <ReadOnlyNotice title="Add / Update Asset" message="This role can review assets but cannot create or edit the asset register." />;
  }

  const categorySubOptions = subCategories[assetForm.category] || [];

  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          <div className="flex flex-wrap gap-3">
            <button className="btn-secondary" onClick={onCancel} type="button">Reset</button>
            <button className="btn-primary" disabled={busy} form="asset-form" type="submit">
              {busy ? "Saving..." : editingAssetId ? "Update Asset" : "Save Asset"}
            </button>
          </div>
        }
        title="Add / Update Asset"
      />
      <form className="grid gap-4 p-6 md:grid-cols-4" id="asset-form" onSubmit={onSubmit}>
        <Field label="Asset Code">
          <input disabled placeholder="AUTO-GENERATED" value={assetForm.asset_code} />
        </Field>
        <Field label="Asset Name">
          <input value={assetForm.asset_name} onChange={(event) => patchForm(onChange, "asset_name", event.target.value)} />
        </Field>
        <Field label="Category">
          <select value={assetForm.category} onChange={(event) => patchForm(onChange, "category", event.target.value)}>
            {categories.map((category) => (
              <option key={category}>{category}</option>
            ))}
          </select>
        </Field>
        <Field label="Sub Category">
          <select value={assetForm.sub_category} onChange={(event) => patchForm(onChange, "sub_category", event.target.value)}>
            <option value="">Select sub category</option>
            {categorySubOptions.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </Field>
        <Field label="Brand">
          <input value={assetForm.brand} onChange={(event) => patchForm(onChange, "brand", event.target.value)} />
        </Field>
        <Field label="Model">
          <input value={assetForm.model} onChange={(event) => patchForm(onChange, "model", event.target.value)} />
        </Field>
        <Field label="Serial Number">
          <input value={assetForm.serial_number} onChange={(event) => patchForm(onChange, "serial_number", event.target.value)} />
        </Field>
        <Field label="Purchase Cost">
          <input type="number" value={assetForm.purchase_cost} onChange={(event) => patchForm(onChange, "purchase_cost", event.target.value)} />
        </Field>
        <Field label="Purchase Date">
          <input type="date" value={assetForm.purchase_date} onChange={(event) => patchForm(onChange, "purchase_date", event.target.value)} />
        </Field>
        <Field label="Vendor">
          <div className="space-y-2">
            <select value={assetForm.vendor_id} onChange={(event) => patchForm(onChange, "vendor_id", event.target.value)}>
              <option value="">Select vendor</option>
              {vendors.map((vendor) => (
                <option key={vendor.id} value={vendor.id}>{vendor.vendor_name}</option>
              ))}
            </select>
            <input
              placeholder="or type a new vendor"
              value={assetForm.vendor_name}
              onChange={(event) => patchForm(onChange, "vendor_name", event.target.value)}
            />
          </div>
        </Field>
        <Field label="Warranty Till">
          <input type="date" value={assetForm.warranty_till} onChange={(event) => patchForm(onChange, "warranty_till", event.target.value)} />
        </Field>
        <Field label="Asset Condition">
          <select value={assetForm.asset_condition} onChange={(event) => patchForm(onChange, "asset_condition", event.target.value)}>
            {["New", "Good", "Service Due", "Repair", "Damaged"].map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </Field>
        <Field label="Office / Branch">
          <select value={assetForm.office_id} onChange={(event) => patchForm(onChange, "office_id", event.target.value)}>
            <option value="">Select office</option>
            {offices.map((office) => (
              <option key={office.id} value={office.id}>{office.office_name}</option>
            ))}
          </select>
        </Field>
        <Field label="Location Text">
          <input value={assetForm.location_label} onChange={(event) => patchForm(onChange, "location_label", event.target.value)} />
        </Field>
        <Field label="Department">
          <select value={assetForm.department} onChange={(event) => patchForm(onChange, "department", event.target.value)}>
            {departments.map((department) => (
              <option key={department}>{department}</option>
            ))}
          </select>
        </Field>
        <Field label="Custodian">
          <div className="space-y-2">
            <select value={assetForm.custodian_employee_id} onChange={(event) => patchForm(onChange, "custodian_employee_id", event.target.value)}>
              <option value="">Select employee</option>
              {employees.map((employee) => (
                <option key={employee.employee_id} value={employee.employee_id}>
                  {employee.employee_name} ({employee.employee_code})
                </option>
              ))}
            </select>
            <input
              placeholder="or type manual custodian"
              value={assetForm.custodian_name}
              onChange={(event) => patchForm(onChange, "custodian_name", event.target.value)}
            />
          </div>
        </Field>
        <Field label="Barcode / QR">
          <input value={assetForm.barcode} onChange={(event) => patchForm(onChange, "barcode", event.target.value)} />
        </Field>
        <Field label="Status">
          <select value={assetForm.status} onChange={(event) => patchForm(onChange, "status", event.target.value)}>
            {statuses.map((status) => (
              <option key={status}>{status}</option>
            ))}
          </select>
        </Field>
        <Field label="Useful Life (Years)">
          <input type="number" value={assetForm.useful_life_years} onChange={(event) => patchForm(onChange, "useful_life_years", event.target.value)} />
        </Field>
        <Field label="Salvage Value">
          <input type="number" value={assetForm.salvage_value} onChange={(event) => patchForm(onChange, "salvage_value", event.target.value)} />
        </Field>
        <Field className="md:col-span-4" label="Description / Specifications">
          <textarea
            rows="4"
            value={assetForm.description}
            onChange={(event) => patchForm(onChange, "description", event.target.value)}
          />
        </Field>
      </form>
    </section>
  );
}

function AllocationScreen({ actions, form, onChange, onSubmit, onEmployeePick, assetOptions, employees, data, busy }) {
  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          actions.can_allocate_assets ? (
            <button className="btn-primary" disabled={busy} form="allocation-form" type="submit">
              {busy ? "Assigning..." : "Assign Asset"}
            </button>
          ) : null
        }
        title="Asset Allocation / Employee Assignment"
      />
      <div className="space-y-6 p-6">
        <div className="grid gap-4 md:grid-cols-3">
          <MetricCard label="Available Assets" value={data.summary.available_assets || 0} compact />
          <MetricCard label="Allocated Today" value={data.summary.allocated_today || 0} compact />
          <MetricCard label="Pending Returns" value={data.summary.pending_returns || 0} compact />
        </div>

        {actions.can_allocate_assets ? (
          <form className="grid gap-4 md:grid-cols-4" id="allocation-form" onSubmit={onSubmit}>
            <Field label="Asset Code">
              <select value={form.asset_id} onChange={(event) => patchForm(onChange, "asset_id", event.target.value)}>
                <option value="">Select asset</option>
                {assetOptions.map((asset) => (
                  <option key={asset.id} value={asset.id}>{asset.asset_code} - {asset.asset_name}</option>
                ))}
              </select>
            </Field>
            <Field label="Employee ID">
              <select value={form.employee_id} onChange={(event) => onEmployeePick(event.target.value)}>
                <option value="">Select employee</option>
                {employees.map((employee) => (
                  <option key={employee.employee_id} value={employee.employee_id}>
                    {employee.employee_code} - {employee.employee_name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Employee Name">
              <input value={form.employee_name} onChange={(event) => patchForm(onChange, "employee_name", event.target.value)} />
            </Field>
            <Field label="Department">
              <input value={form.department} onChange={(event) => patchForm(onChange, "department", event.target.value)} />
            </Field>
            <Field label="Issue Date">
              <input type="date" value={form.issue_date} onChange={(event) => patchForm(onChange, "issue_date", event.target.value)} />
            </Field>
            <Field label="Expected Return Date">
              <input type="date" value={form.expected_return_date} onChange={(event) => patchForm(onChange, "expected_return_date", event.target.value)} />
            </Field>
            <Field label="Allocation Type">
              <select value={form.allocation_type} onChange={(event) => patchForm(onChange, "allocation_type", event.target.value)}>
                {["Permanent", "Temporary", "Project"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
            <Field label="Approval Status">
              <select value={form.approval_status} onChange={(event) => patchForm(onChange, "approval_status", event.target.value)}>
                {["APPROVED", "PENDING", "REJECTED"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
          </form>
        ) : (
          <ReadOnlyNotice
            title="Assignment Access"
            message="This role can monitor current allocations but cannot issue assets to employees."
          />
        )}

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Asset</th>
                <th>Employee</th>
                <th>Department</th>
                <th>Issue Date</th>
                <th>Return Date</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length ? (
                data.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.asset_code}</td>
                    <td>{item.employee_name_lookup || item.employee_name || "Unassigned"}</td>
                    <td>{item.department || "-"}</td>
                    <td>{formatDate(item.issue_date)}</td>
                    <td>{formatDate(item.expected_return_date)}</td>
                    <td><StatusTag status={item.status} /></td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6">
                    <EmptyState message="No live asset allocations are available yet." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function MaintenanceScreen({ actions, form, onChange, onSubmit, assetOptions, vendors, data, busy }) {
  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          actions.can_raise_maintenance ? (
            <button className="btn-primary" disabled={busy} form="maintenance-form" type="submit">
              {busy ? "Creating..." : "Create Ticket"}
            </button>
          ) : null
        }
        title="Maintenance / Service Tracking"
      />
      <div className="space-y-6 p-6">
        <div className="grid gap-4 md:grid-cols-3">
          <MetricCard label="Open Tickets" value={data.summary.open_tickets || 0} compact />
          <MetricCard label="AMC Assets" value={data.summary.amc_assets || 0} compact />
          <MetricCard label="Overdue Services" value={data.summary.overdue_services || 0} compact />
        </div>

        {actions.can_raise_maintenance ? (
          <form className="grid gap-4 md:grid-cols-4" id="maintenance-form" onSubmit={onSubmit}>
            <Field label="Asset Code">
              <select value={form.asset_id} onChange={(event) => patchForm(onChange, "asset_id", event.target.value)}>
                <option value="">Select asset</option>
                {assetOptions.map((asset) => (
                  <option key={asset.id} value={asset.id}>{asset.asset_code} - {asset.asset_name}</option>
                ))}
              </select>
            </Field>
            <Field label="Problem">
              <input value={form.problem} onChange={(event) => patchForm(onChange, "problem", event.target.value)} />
            </Field>
            <Field label="Vendor">
              <select value={form.vendor_id} onChange={(event) => patchForm(onChange, "vendor_id", event.target.value)}>
                <option value="">Select vendor</option>
                {vendors.map((vendor) => (
                  <option key={vendor.id} value={vendor.id}>{vendor.vendor_name}</option>
                ))}
              </select>
            </Field>
            <Field label="Engineer">
              <input value={form.engineer_name} onChange={(event) => patchForm(onChange, "engineer_name", event.target.value)} />
            </Field>
            <Field label="Raised Date">
              <input type="date" value={form.raised_date} onChange={(event) => patchForm(onChange, "raised_date", event.target.value)} />
            </Field>
            <Field label="Next Service">
              <input type="date" value={form.next_service_date} onChange={(event) => patchForm(onChange, "next_service_date", event.target.value)} />
            </Field>
            <Field label="Type">
              <select value={form.maintenance_type} onChange={(event) => patchForm(onChange, "maintenance_type", event.target.value)}>
                {["Breakdown", "Preventive", "Inspection", "AMC Visit"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
            <Field label="Status">
              <select value={form.status} onChange={(event) => patchForm(onChange, "status", event.target.value)}>
                {["OPEN", "IN_PROGRESS", "COMPLETED", "OVERDUE"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
          </form>
        ) : (
          <ReadOnlyNotice
            title="Maintenance Access"
            message="This role can see maintenance activity but cannot raise or manage tickets."
          />
        )}

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Ticket No</th>
                <th>Asset Code</th>
                <th>Problem</th>
                <th>Vendor / Engineer</th>
                <th>Raised Date</th>
                <th>Next Service</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length ? (
                data.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.ticket_no}</td>
                    <td>{item.asset_code}</td>
                    <td>{item.problem}</td>
                    <td>{item.vendor_name || item.engineer_name || "-"}</td>
                    <td>{formatDate(item.raised_date)}</td>
                    <td>{formatDate(item.next_service_date)}</td>
                    <td><StatusTag status={item.status} /></td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7">
                    <EmptyState message="No maintenance tickets are available yet." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function TransferScreen({ actions, form, onChange, onSubmit, assetOptions, offices, data, busy }) {
  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          actions.can_transfer_assets ? (
            <button className="btn-primary" disabled={busy} form="transfer-form" type="submit">
              {busy ? "Submitting..." : "Initiate Transfer"}
            </button>
          ) : null
        }
        title="Asset Transfer / Movement"
      />
      <div className="space-y-6 p-6">
        {actions.can_transfer_assets ? (
          <form className="grid gap-4 md:grid-cols-4" id="transfer-form" onSubmit={onSubmit}>
            <Field label="Asset Code">
              <select value={form.asset_id} onChange={(event) => patchForm(onChange, "asset_id", event.target.value)}>
                <option value="">Select asset</option>
                {assetOptions.map((asset) => (
                  <option key={asset.id} value={asset.id}>{asset.asset_code} - {asset.asset_name}</option>
                ))}
              </select>
            </Field>
            <Field label="From Location">
              <select value={form.from_office_id} onChange={(event) => patchForm(onChange, "from_office_id", event.target.value)}>
                <option value="">Select office</option>
                {offices.map((office) => (
                  <option key={office.id} value={office.id}>{office.office_name}</option>
                ))}
              </select>
            </Field>
            <Field label="To Location">
              <select value={form.to_office_id} onChange={(event) => patchForm(onChange, "to_office_id", event.target.value)}>
                <option value="">Select office</option>
                {offices.map((office) => (
                  <option key={office.id} value={office.id}>{office.office_name}</option>
                ))}
              </select>
            </Field>
            <Field label="Transfer Date">
              <input type="date" value={form.transfer_date} onChange={(event) => patchForm(onChange, "transfer_date", event.target.value)} />
            </Field>
            <Field label="Approved By">
              <input value={form.approved_by} onChange={(event) => patchForm(onChange, "approved_by", event.target.value)} />
            </Field>
            <Field label="Transport Details">
              <input value={form.transport_details} onChange={(event) => patchForm(onChange, "transport_details", event.target.value)} />
            </Field>
            <Field label="Handover Status">
              <select value={form.handover_status} onChange={(event) => patchForm(onChange, "handover_status", event.target.value)}>
                {["Pending", "Handed Over", "Delayed"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
            <Field label="Receipt Status">
              <select value={form.receipt_status} onChange={(event) => patchForm(onChange, "receipt_status", event.target.value)}>
                {["Not Received", "Received", "Verification Pending"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
          </form>
        ) : (
          <ReadOnlyNotice title="Transfer Access" message="This role can review transfer history but cannot initiate movement records." />
        )}

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Ref No</th>
                <th>Asset</th>
                <th>From</th>
                <th>To</th>
                <th>Date</th>
                <th>Approval</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length ? (
                data.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.ref_no}</td>
                    <td>{item.asset_code}</td>
                    <td>{item.from_office_name || item.from_location || "-"}</td>
                    <td>{item.to_office_name || item.to_location || "-"}</td>
                    <td>{formatDate(item.transfer_date)}</td>
                    <td>{item.approved_by || "-"}</td>
                    <td><StatusTag status={item.status} /></td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7">
                    <EmptyState message="No transfer records are available yet." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function LifecycleScreen({ data }) {
  const summary = data.summary || {};

  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={<button className="btn-secondary" type="button" onClick={() => downloadJson("lifecycle.json", data)}>Export Schedule</button>}
        title="Depreciation / Lifecycle Monitoring"
      />
      <div className="space-y-6 p-6">
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <MetricCard label="Book Value" value={currencyFormatter.format(summary.book_value || 0)} />
          <MetricCard label="Depreciated This FY" value={currencyFormatter.format(summary.depreciated_this_fy || 0)} />
          <MetricCard label="Near End-of-Life" value={summary.near_end_of_life || 0} />
          <MetricCard label="Replacement Due" value={summary.replacement_due || 0} />
        </div>

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Asset Code</th>
                <th>Asset Name</th>
                <th>Purchase Cost</th>
                <th>Useful Life</th>
                <th>Accumulated Depreciation</th>
                <th>Net Book Value</th>
                <th>Lifecycle</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length ? (
                data.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.asset_code}</td>
                    <td>{item.asset_name}</td>
                    <td>{currencyFormatter.format(item.purchase_cost || 0)}</td>
                    <td>{item.useful_life_years} Years</td>
                    <td>{currencyFormatter.format(item.accumulated_depreciation || 0)}</td>
                    <td>{currencyFormatter.format(item.net_book_value || 0)}</td>
                    <td><StatusTag status={item.lifecycle_status} /></td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7">
                    <EmptyState message="Lifecycle values will appear once assets carry valuation details." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function DisposalScreen({ actions, form, onChange, onSubmit, assetOptions, data, busy }) {
  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          actions.can_manage_disposals ? (
            <button className="btn-danger" disabled={busy} form="disposal-form" type="submit">
              {busy ? "Submitting..." : "Submit for Disposal"}
            </button>
          ) : null
        }
        title="Disposal / Scrap Approval"
      />
      <div className="space-y-6 p-6">
        {actions.can_manage_disposals ? (
          <form className="grid gap-4 md:grid-cols-4" id="disposal-form" onSubmit={onSubmit}>
            <Field label="Asset Code">
              <select value={form.asset_id} onChange={(event) => patchForm(onChange, "asset_id", event.target.value)}>
                <option value="">Select asset</option>
                {assetOptions.map((asset) => (
                  <option key={asset.id} value={asset.id}>{asset.asset_code} - {asset.asset_name}</option>
                ))}
              </select>
            </Field>
            <Field label="Reason">
              <input value={form.reason} onChange={(event) => patchForm(onChange, "reason", event.target.value)} />
            </Field>
            <Field label="Committee Review">
              <select value={form.committee_review} onChange={(event) => patchForm(onChange, "committee_review", event.target.value)}>
                {["Pending", "Recommended", "Approved", "Rejected"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </Field>
            <Field label="Expected Salvage">
              <input type="number" value={form.expected_salvage} onChange={(event) => patchForm(onChange, "expected_salvage", event.target.value)} />
            </Field>
          </form>
        ) : (
          <ReadOnlyNotice title="Disposal Access" message="This role can review scrap proposals but cannot submit new disposal records." />
        )}

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Proposal No</th>
                <th>Asset Code</th>
                <th>Asset Name</th>
                <th>Reason</th>
                <th>Committee Review</th>
                <th>Expected Salvage</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length ? (
                data.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.proposal_no}</td>
                    <td>{item.asset_code}</td>
                    <td>{item.asset_name}</td>
                    <td>{item.reason}</td>
                    <td>{item.committee_review || "-"}</td>
                    <td>{currencyFormatter.format(item.expected_salvage || 0)}</td>
                    <td><StatusTag status={item.status} /></td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7">
                    <EmptyState message="No disposal proposals have been submitted yet." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function ReportsScreen({ data, offices }) {
  return (
    <section className="surface-card overflow-hidden">
      <PageHeader
        action={
          <div className="flex flex-wrap gap-3">
            <button className="btn-secondary" onClick={() => downloadJson("asset-reports.json", data)} type="button">PDF</button>
            <button className="btn-primary" onClick={() => downloadJson("asset-reports.json", data)} type="button">Excel</button>
          </div>
        }
        title="Reports / Audit Screen"
      />
      <div className="space-y-6 p-6">
        <div className="grid gap-4 md:grid-cols-4">
          <Field label="Report Type">
            <select defaultValue="Asset Inventory Summary">
              <option>Asset Inventory Summary</option>
              <option>Lifecycle Summary</option>
              <option>Maintenance Due Report</option>
              <option>Audit Variance Report</option>
            </select>
          </Field>
          <Field label="From Date">
            <input type="date" defaultValue={todayValue()} />
          </Field>
          <Field label="To Date">
            <input type="date" defaultValue={todayValue()} />
          </Field>
          <Field label="Location">
            <select defaultValue="All Locations">
              <option>All Locations</option>
              {offices.map((office) => (
                <option key={office.id}>{office.office_name}</option>
              ))}
            </select>
          </Field>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <MetricCard label="Audit Exceptions" value={data.summary.audit_exceptions || 0} compact />
          <MetricCard label="Missing Tag Alerts" value={data.summary.missing_tag_alerts || 0} compact />
          <MetricCard label="Stock Reconciliation" value={`${data.summary.stock_reconciliation || 0}%`} compact />
        </div>

        <div className="overflow-x-auto rounded-[1.5rem] border border-slate-100">
          <table>
            <thead>
              <tr>
                <th>Report Name</th>
                <th>Description</th>
                <th>Frequency</th>
                <th>Owner</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length ? (
                data.items.map((item) => (
                  <tr key={item.report_name}>
                    <td>{item.report_name}</td>
                    <td>{item.description}</td>
                    <td>{item.frequency}</td>
                    <td>{item.owner}</td>
                    <td><button className="btn-secondary px-3 py-2 text-xs" type="button">View</button></td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="5">
                    <EmptyState message="Report definitions will appear here once the backend responds." />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function PageHeader({ title, subtitle, action }) {
  return (
    <div className="flex flex-col gap-4 border-b border-slate-100 bg-slate-50/80 px-6 py-5 xl:flex-row xl:items-center xl:justify-between">
      <div>
        <h2 className="section-title">{title}</h2>
        {subtitle ? <p className="section-copy">{subtitle}</p> : null}
      </div>
      {action}
    </div>
  );
}

function Field({ label, className = "", children }) {
  return (
    <label className={`flex flex-col gap-2 ${className}`}>
      <span className="text-sm font-semibold text-slate-600">{label}</span>
      {children}
    </label>
  );
}

function MetricCard({ label, value, compact = false }) {
  return (
    <div className={compact ? "metric-card p-4" : "metric-card"}>
      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">{label}</div>
      <div className="mt-2 text-3xl font-bold text-slate-900">{value}</div>
    </div>
  );
}

function EmptyState({ message }) {
  return (
    <div className="rounded-[1.3rem] border border-dashed border-slate-200 bg-slate-50/80 px-5 py-10 text-center text-sm text-slate-500">
      {message}
    </div>
  );
}

function ReadOnlyNotice({ title, message }) {
  return (
    <section className="surface-card p-6">
      <div className="text-lg font-semibold text-slate-900">{title}</div>
      <div className="mt-2 text-sm leading-6 text-slate-500">{message}</div>
    </section>
  );
}

function StatusTag({ status }) {
  const normalized = (status || "Unknown").toLowerCase();
  const tone =
    normalized.includes("active") ||
    normalized.includes("healthy") ||
    normalized.includes("approved") ||
    normalized.includes("received")
      ? "bg-emerald-100 text-emerald-700"
      : normalized.includes("pending") ||
          normalized.includes("review") ||
          normalized.includes("due") ||
          normalized.includes("progress") ||
          normalized.includes("transit")
        ? "bg-amber-100 text-amber-700"
        : normalized.includes("overdue") ||
            normalized.includes("disposed") ||
            normalized.includes("retired") ||
            normalized.includes("rejected")
          ? "bg-rose-100 text-rose-700"
          : "bg-sky-100 text-sky-700";

  return <span className={`tag ${tone}`}>{status || "Unknown"}</span>;
}

function patchForm(setter, key, value) {
  setter((current) => ({ ...current, [key]: value }));
}

function castFormPayload(payload) {
  return Object.fromEntries(
    Object.entries(payload).map(([key, value]) => [
      key,
      value === "" ? null : value,
    ]),
  );
}

function castAssetPayload(payload) {
  const next = castFormPayload(payload);
  next.purchase_cost = next.purchase_cost == null ? null : Number(next.purchase_cost);
  next.useful_life_years = next.useful_life_years == null ? 5 : Number(next.useful_life_years);
  next.salvage_value = next.salvage_value == null ? 0 : Number(next.salvage_value);
  next.office_id = next.office_id == null ? null : Number(next.office_id);
  next.vendor_id = next.vendor_id == null ? null : Number(next.vendor_id);
  next.custodian_employee_id = next.custodian_employee_id == null ? null : Number(next.custodian_employee_id);
  return next;
}

function formatDate(value) {
  if (!value) {
    return "-";
  }
  return dateFormatter.format(new Date(value));
}

function toInputDate(value) {
  if (!value) {
    return "";
  }
  return String(value).slice(0, 10);
}

function downloadJson(filename, payload) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export default App;
