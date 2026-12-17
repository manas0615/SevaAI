// ================================
// AUTH & API CLIENT HELPERS
// ================================

function getToken() {
  return localStorage.getItem("access_token");
}

function clearAuth() {
  localStorage.removeItem("access_token");
}

function showBanner(elementId, message, type = "info") {
  const el = document.getElementById(elementId);
  if (!el) return;
  if (!message) {
    el.hidden = true;
    el.textContent = "";
    el.className = "status-banner";
    return;
  }
  el.hidden = false;
  el.textContent = message;
  el.className = `status-banner status-${type}`;
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  let response;
  try {
    response = await fetch(`${CONFIG.API_BASE_URL}${path}`, {
      ...options,
      headers,
    });
  } catch (err) {
    throw new Error(
      `Unable to reach SevaAI API at ${CONFIG.API_BASE_URL}. Ensure the backend is running and CORS allows ${window.location.origin}.`
    );
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (response.status === 401 && path !== "/auth/token") {
    clearAuth();
  }

  if (!response.ok) {
    const detail = (data && data.detail) || `Request failed (${response.status})`;
    const err = new Error(detail);
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

let currentUserCache = null;

async function hydrateAuthHeader() {
  const authHeader = document.getElementById("authHeader");
  const token = getToken();

  if (!token) {
    currentUserCache = null;
    document.querySelectorAll(".auth-only").forEach((el) => (el.hidden = true));
    document.querySelectorAll(".admin-only").forEach((el) => (el.hidden = true));
    return null;
  }

  try {
    const user = await apiFetch("/auth/me");
    currentUserCache = user;

    document.querySelectorAll(".auth-only").forEach((el) => (el.hidden = false));
    document.querySelectorAll(".admin-only").forEach((el) => {
      el.hidden = user.role !== "admin";
    });

    if (authHeader) {
      authHeader.innerHTML = "";
      const badge = document.createElement("span");
      badge.className = "user-pill";
      badge.textContent = user.full_name || user.email;
      const logoutBtn = document.createElement("button");
      logoutBtn.type = "button";
      logoutBtn.className = "auth-link";
      logoutBtn.textContent = "Logout";
      logoutBtn.addEventListener("click", async () => {
        try {
          await apiFetch("/auth/logout", { method: "POST" });
        } catch (_) {
          // Ignore network errors on client logout
        }
        clearAuth();
        window.location.href = "login.html";
      });
      authHeader.appendChild(badge);
      authHeader.appendChild(logoutBtn);
    }
    return user;
  } catch (_) {
    clearAuth();
    currentUserCache = null;
    return null;
  }
}

// ================================
// MOBILE NAVIGATION & PASSWORD TOGGLES
// ================================

function initMobileNav() {
  const btn = document.getElementById("mobileMenuBtn");
  const panel = document.getElementById("topRightActions");
  if (!btn || !panel) return;

  btn.addEventListener("click", () => {
    const isOpen = panel.classList.toggle("nav-open");
    btn.setAttribute("aria-expanded", String(isOpen));
  });

  panel.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      panel.classList.remove("nav-open");
      btn.setAttribute("aria-expanded", "false");
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.classList.contains("nav-open")) {
      panel.classList.remove("nav-open");
      btn.setAttribute("aria-expanded", "false");
      btn.focus();
    }
  });
}

function initPasswordToggles() {
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      btn.textContent = showing ? "Show" : "Hide";
      btn.setAttribute("aria-pressed", String(!showing));
      btn.setAttribute("aria-label", showing ? "Show password" : "Hide password");
    });
  });
}

function setFieldError(errorId, message) {
  const el = document.getElementById(errorId);
  if (!el) return;
  el.hidden = !message;
  el.textContent = message || "";
}

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

// ================================
// LOGIN & REGISTER
// ================================

function initLogin() {
  const form = document.getElementById("loginForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = document.getElementById("loginSubmit");
    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    setFieldError("loginEmailError", "");
    setFieldError("loginPasswordError", "");

    let hasError = false;
    if (!isValidEmail(email)) {
      setFieldError("loginEmailError", "Enter a valid email address.");
      hasError = true;
    }
    if (password.length < 8) {
      setFieldError("loginPasswordError", "Password must be at least 8 characters.");
      hasError = true;
    }
    if (hasError) return;

    showBanner("authStatus", "Signing in...", "info");
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Signing in...";
    }

    try {
      const formData = new URLSearchParams();
      formData.append("username", email);
      formData.append("password", password);

      const data = await apiFetch("/auth/token", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: formData,
      });

      localStorage.setItem("access_token", data.access_token);
      window.location.href = "index.html";
    } catch (err) {
      showBanner("authStatus", err.message || "Invalid credentials.", "error");
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = "Sign In";
      }
    }
  });
}

function initRegister() {
  const form = document.getElementById("registerForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = document.getElementById("registerSubmit");
    const fullName = document.getElementById("regFullName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const password = document.getElementById("regPassword").value;

    setFieldError("regEmailError", "");
    setFieldError("regPasswordError", "");

    let hasError = false;
    if (!isValidEmail(email)) {
      setFieldError("regEmailError", "Enter a valid email address.");
      hasError = true;
    }
    if (password.length < 8) {
      setFieldError("regPasswordError", "Password must be at least 8 characters.");
      hasError = true;
    }
    if (hasError) return;

    showBanner("authStatus", "Creating account...", "info");
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Creating account...";
    }

    try {
      await apiFetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
          full_name: fullName || null,
        }),
      });
      showBanner("authStatus", "Account created! Redirecting to login...", "success");
      setTimeout(() => {
        window.location.href = "login.html";
      }, 900);
    } catch (err) {
      showBanner("authStatus", err.message || "Registration failed.", "error");
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = "Create Account";
      }
    }
  });
}

// ================================
// CITATIONS & ANSWER RENDERING
// ================================

function renderListItems(container, items, emptyText) {
  if (!container) return;
  container.innerHTML = "";
  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.className = "muted-item";
    li.textContent = emptyText;
    container.appendChild(li);
    return;
  }
  items.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    container.appendChild(li);
  });
}

function renderCitations(sources) {
  const container = document.getElementById("citationsList");
  if (!container) return;
  container.innerHTML = "";

  const detailsSection = document.getElementById("detailsCitationsSection");
  if (detailsSection) {
    detailsSection.hidden = !sources || sources.length === 0;
  }

  if (!sources || sources.length === 0) {
    const p = document.createElement("p");
    p.className = "muted-item";
    p.textContent = "No source passages returned.";
    container.appendChild(p);
    return;
  }

  sources.forEach((src) => {
    const card = document.createElement("article");
    card.className = "citation-card";

    const header = document.createElement("div");
    header.className = "citation-header";

    const title = document.createElement("strong");
    title.textContent = src.title || src.doc_id;
    header.appendChild(title);

    const metaBadge = document.createElement("span");
    metaBadge.className = "citation-badge";
    const pageText = src.page_number ? `Page ${src.page_number}` : "Page N/A";
    const scoreText = typeof src.score === "number" ? ` · Match ${(src.score * 100).toFixed(0)}%` : "";
    metaBadge.textContent = `${pageText}${scoreText}`;
    header.appendChild(metaBadge);
    card.appendChild(header);

    if (src.issuing_authority) {
      const auth = document.createElement("div");
      auth.className = "citation-authority";
      auth.textContent = `Authority: ${src.issuing_authority}`;
      card.appendChild(auth);
    }

    const excerpt = document.createElement("p");
    excerpt.className = "citation-excerpt";
    excerpt.textContent = src.text;
    card.appendChild(excerpt);

    if (src.official_source_url) {
      const link = document.createElement("a");
      link.href = src.official_source_url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.className = "citation-link";
      link.textContent = "Official Source URL ↗";
      card.appendChild(link);
    }

    container.appendChild(card);
  });
}

function renderAskResponse(data) {
  const answer = data.answer || {};
  const isExtractive = data.status === "extractive_fallback" || data.ai_generated === false;

  // Index page targets
  const answerContainer = document.getElementById("answerContainer");
  if (answerContainer) {
    answerContainer.hidden = false;
    answerContainer.classList.toggle("extractive-mode", isExtractive);

    const modeBadge = document.getElementById("answerModeBadge");
    if (modeBadge) {
      modeBadge.hidden = false;
      if (isExtractive) {
        modeBadge.className = "answer-mode-badge mode-extractive";
        modeBadge.textContent = "Extractive Fallback (AI Unavailable — Direct Document Excerpts)";
      } else if (data.provider_status === "degraded") {
        modeBadge.className = "answer-mode-badge mode-degraded";
        modeBadge.textContent = "AI-Generated Answer (Secondary Provider)";
      } else {
        modeBadge.className = "answer-mode-badge mode-ai";
        modeBadge.textContent = "AI-Generated Answer (Source-Grounded)";
      }
    }

    const ov = document.getElementById("ansOverview");
    const el = document.getElementById("ansEligibility");
    if (ov) ov.textContent = answer.overview || "Not specified in retrieved documents.";
    if (el) {
      el.textContent = isExtractive
        ? "Not synthesized (AI unavailable — review verified source excerpts below)."
        : answer.eligibility || "Not specified in retrieved documents.";
    }
    renderListItems(
      document.getElementById("ansDocuments"),
      answer.documents,
      isExtractive ? "Not synthesized (see source excerpts below)." : "No specific documents listed."
    );
    renderListItems(
      document.getElementById("ansNextSteps"),
      answer.next_steps,
      isExtractive ? "Not synthesized (see source excerpts below)." : "No application steps listed."
    );
  }

  // Scheme details page targets
  const overviewText = document.getElementById("overviewText");
  if (overviewText) {
    overviewText.textContent = answer.overview || "Not specified in retrieved documents.";
    const eligItems = Array.isArray(answer.eligibility)
      ? answer.eligibility
      : answer.eligibility
      ? [answer.eligibility]
      : [];
    renderListItems(
      document.getElementById("eligibilityList"),
      eligItems,
      isExtractive ? "Not synthesized (AI unavailable — see verified citations below)." : "No eligibility criteria returned."
    );
    renderListItems(
      document.getElementById("documentsList"),
      answer.documents,
      isExtractive ? "Not synthesized (see verified citations below)." : "No required documents listed."
    );
    renderListItems(
      document.getElementById("applyList"),
      answer.next_steps,
      isExtractive ? "Not synthesized (see verified citations below)." : "No application steps listed."
    );
  }

  renderCitations(data.sources || []);
}

// ================================
// ASK QUESTION WORKFLOW
// ================================

function initQuestionBar() {
  const input = document.getElementById("questionInput");
  const askButton = document.getElementById("askButton");
  const clearButton = document.getElementById("clearButton");
  const languageSelect = document.getElementById("languageSelect");
  const categoryFilter = document.getElementById("categoryFilter");

  if (!askButton || !input) return;

  const params = new URLSearchParams(window.location.search);
  const urlCategory = params.get("category") || "";
  if (urlCategory) {
    const crumb = document.getElementById("breadcrumbCategory");
    const title = document.getElementById("detailsTitle");
    const label = urlCategory.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    if (crumb) crumb.textContent = label;
    if (title) title.textContent = `${label} Schemes`;
    if (categoryFilter) categoryFilter.value = urlCategory;
  }

  // Wire tabs on scheme-details.html
  const tabs = document.querySelectorAll(".tab[data-tab]");
  if (tabs.length > 0) {
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        tabs.forEach((t) => {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");

        const target = tab.getAttribute("data-tab");
        document.querySelectorAll(".tab-pane").forEach((pane) => {
          pane.hidden = pane.id !== `${target}Tab`;
        });
      });
    });
  }

  if (clearButton) {
    clearButton.addEventListener("click", () => {
      input.value = "";
      showBanner("askStatus", "", "info");
      const overviewText = document.getElementById("overviewText");
      if (overviewText) overviewText.textContent = "Submit a question above to retrieve grounded scheme details.";
      ["eligibilityList", "documentsList", "applyList", "citationsList"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = "";
      });
      const detailsCitations = document.getElementById("detailsCitationsSection");
      if (detailsCitations) detailsCitations.hidden = true;
    });
  }

  const submitQuestion = async () => {
    const query = input.value.trim();
    if (query.length < 3) {
      showBanner("askStatus", "Please enter at least 3 characters.", "error");
      return;
    }
    if (!getToken()) {
      showBanner("askStatus", "Please login first to ask questions. Redirecting...", "error");
      setTimeout(() => (window.location.href = "login.html"), 800);
      return;
    }

    const originalText = askButton.textContent;
    askButton.disabled = true;
    askButton.textContent = "Searching...";
    showBanner("askStatus", "Retrieving grounded official passages...", "info");

    try {
      const payload = {
        query,
        target_language: languageSelect ? languageSelect.value : "en",
      };
      const cat = (categoryFilter && categoryFilter.value) || urlCategory;
      if (cat) payload.category = cat;

      const data = await apiFetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!data.success) {
        const answerContainer = document.getElementById("answerContainer");
        if (answerContainer) answerContainer.hidden = true;
        const msg =
          data.provider_status === "unavailable"
            ? `AI generation is temporarily unavailable and no matching official passages were found (${data.fallback_reason || "service_unavailable"}).`
            : `No grounded answer available (${data.fallback_reason || "insufficient_context"}). Try rephrasing or checking the Document Library.`;
        showBanner("askStatus", msg, "error");
        return;
      }

      if (data.status === "extractive_fallback") {
        showBanner(
          "askStatus",
          `AI generation is temporarily unavailable (${data.fallback_reason || "provider_unavailable"}). Showing ${data.sources.length} verified official document excerpt(s).`,
          "warning"
        );
      } else {
        showBanner("askStatus", `Answer grounded from ${data.sources.length} verified source passage(s).`, "success");
      }
      renderAskResponse(data);
    } catch (err) {
      showBanner("askStatus", err.message || "Unable to reach SevaAI backend.", "error");
    } finally {
      askButton.disabled = false;
      askButton.textContent = originalText;
    }
  };

  askButton.addEventListener("click", submitQuestion);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      submitQuestion();
    }
  });
}

// ================================
// DOCUMENT LIBRARY PAGE
// ================================

function addMetaRow(dl, label, value, isUrl = false) {
  const dt = document.createElement("dt");
  dt.textContent = label;
  const dd = document.createElement("dd");
  if (isUrl && value) {
    const a = document.createElement("a");
    a.href = value;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.textContent = value;
    dd.appendChild(a);
  } else {
    dd.textContent = value || "Unknown";
  }
  dl.appendChild(dt);
  dl.appendChild(dd);
}

function initDocumentLibrary() {
  const grid = document.getElementById("docLibraryGrid");
  if (!grid) return;

  const searchInput = document.getElementById("docSearchInput");
  const catFilter = document.getElementById("docCategoryFilter");
  const searchBtn = document.getElementById("docSearchBtn");
  const detailPanel = document.getElementById("docDetailPanel");
  const closeDetail = document.getElementById("closeDocDetail");

  if (closeDetail && detailPanel) {
    closeDetail.addEventListener("click", () => (detailPanel.hidden = true));
  }

  const loadDocuments = async () => {
    if (!getToken()) {
      showBanner("docLibStatus", "Please login to browse the official document library.", "info");
      grid.innerHTML = "";
      return;
    }

    showBanner("docLibStatus", "Loading documents...", "info");
    try {
      const params = new URLSearchParams();
      if (searchInput && searchInput.value.trim()) params.set("q", searchInput.value.trim());
      if (catFilter && catFilter.value) params.set("category", catFilter.value);
      const qs = params.toString() ? `?${params.toString()}` : "";
      const data = await apiFetch(`/documents${qs}`);

      grid.innerHTML = "";
      if (!data.items || data.items.length === 0) {
        showBanner("docLibStatus", "No indexed documents matched your filter.", "info");
        return;
      }

      showBanner("docLibStatus", `Showing ${data.items.length} official document(s).`, "success");
      data.items.forEach((doc) => {
        const card = document.createElement("article");
        card.className = "doc-card";

        const title = document.createElement("h3");
        title.textContent = doc.title;
        card.appendChild(title);

        const meta = document.createElement("p");
        meta.className = "doc-meta";
        meta.textContent = `${doc.issuing_authority || "Authority N/A"} · ${doc.category || "General"} · v${doc.version}`;
        card.appendChild(meta);

        const stats = document.createElement("p");
        stats.className = "doc-stats";
        stats.textContent = `${doc.page_count} pages · ${doc.chunk_count} indexed chunks`;
        card.appendChild(stats);

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pill-button secondary";
        btn.textContent = "View Provenance";
        btn.addEventListener("click", async () => {
          try {
            const detail = await apiFetch(`/documents/${doc.id}`);
            document.getElementById("detailDocTitle").textContent = detail.title;
            const dl = document.getElementById("detailDocMeta");
            dl.innerHTML = "";
            addMetaRow(dl, "Issuing Authority", detail.issuing_authority);
            addMetaRow(dl, "Department", detail.department);
            addMetaRow(dl, "Scheme Name", detail.scheme_name);
            addMetaRow(dl, "Jurisdiction", detail.jurisdiction);
            addMetaRow(dl, "Category", detail.category);
            addMetaRow(dl, "Language", detail.language);
            addMetaRow(dl, "Document ID", detail.document_identifier);
            addMetaRow(dl, "Version", `v${detail.version}`);
            addMetaRow(dl, "Status", detail.processing_status);
            addMetaRow(dl, "Publication Date", detail.publication_date);
            addMetaRow(dl, "Official Source URL", detail.official_source_url, true);
            addMetaRow(dl, "SHA-256", detail.sha256_checksum);
            detailPanel.hidden = false;
            detailPanel.scrollIntoView({ behavior: "smooth" });
          } catch (err) {
            showBanner("docLibStatus", err.message, "error");
          }
        });
        card.appendChild(btn);
        grid.appendChild(card);
      });
    } catch (err) {
      showBanner("docLibStatus", err.message || "Failed to load documents.", "error");
    }
  };

  if (searchBtn) searchBtn.addEventListener("click", loadDocuments);
  loadDocuments();
}

// ================================
// USER DASHBOARD
// ================================

async function initDashboard(user) {
  const welcome = document.getElementById("dashboardWelcome");
  const profileMeta = document.getElementById("profileMeta");
  if (!welcome || !profileMeta) return;

  if (!user) {
    showBanner("dashboardStatus", "Please login to view your dashboard.", "error");
    setTimeout(() => (window.location.href = "login.html"), 900);
    return;
  }

  welcome.textContent = `Signed in as ${user.full_name || user.email} (${user.role})`;
  profileMeta.innerHTML = "";
  addMetaRow(profileMeta, "Email", user.email);
  addMetaRow(profileMeta, "Full Name", user.full_name);
  addMetaRow(profileMeta, "Role", user.role);
  addMetaRow(profileMeta, "Status", user.is_active ? "Active" : "Inactive");

  const adminLink = document.getElementById("dashAdminLink");
  if (adminLink && user.role === "admin") {
    adminLink.hidden = false;
  }
}

// ================================
// ADMIN CONSOLE
// ================================

async function initAdminConsole(user) {
  const workspace = document.getElementById("adminWorkspace");
  if (!workspace) return;

  if (!user) {
    showBanner("adminGuardBanner", "Authentication required. Redirecting to login...", "error");
    setTimeout(() => (window.location.href = "login.html"), 900);
    return;
  }
  if (user.role !== "admin") {
    showBanner("adminGuardBanner", "Access Denied: Administrator privileges are required.", "error");
    return;
  }

  workspace.hidden = false;

  const loadAdminDocs = async () => {
    const tbody = document.getElementById("adminDocsBody");
    if (!tbody) return;
    try {
      const data = await apiFetch("/documents");
      tbody.innerHTML = "";
      if (!data.items || data.items.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 6;
        td.textContent = "No documents uploaded yet.";
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
      }

      data.items.forEach((doc) => {
        const tr = document.createElement("tr");

        const tdTitle = document.createElement("td");
        tdTitle.textContent = doc.title;
        tr.appendChild(tdTitle);

        const tdCat = document.createElement("td");
        tdCat.textContent = doc.category || "—";
        tr.appendChild(tdCat);

        const tdVer = document.createElement("td");
        tdVer.textContent = `v${doc.version}`;
        tr.appendChild(tdVer);

        const tdStatus = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = `status-pill pill-${doc.processing_status}`;
        badge.textContent = doc.processing_status;
        tdStatus.appendChild(badge);
        tr.appendChild(tdStatus);

        const tdCounts = document.createElement("td");
        tdCounts.textContent = `${doc.page_count} / ${doc.chunk_count}`;
        tr.appendChild(tdCounts);

        const tdActions = document.createElement("td");
        tdActions.className = "table-actions";

        const reprocessBtn = document.createElement("button");
        reprocessBtn.type = "button";
        reprocessBtn.className = "pill-button secondary";
        reprocessBtn.textContent = "Reprocess";
        reprocessBtn.addEventListener("click", async () => {
          try {
            await apiFetch(`/documents/${doc.id}/reprocess`, { method: "POST" });
            showBanner("adminDocsStatus", `Reprocessing started for '${doc.title}'.`, "info");
            setTimeout(loadAdminDocs, 800);
          } catch (err) {
            showBanner("adminDocsStatus", err.message, "error");
          }
        });

        const deleteBtn = document.createElement("button");
        deleteBtn.type = "button";
        deleteBtn.className = "pill-button danger";
        deleteBtn.textContent = "Delete";
        deleteBtn.addEventListener("click", async () => {
          try {
            await apiFetch(`/documents/${doc.id}`, { method: "DELETE" });
            showBanner("adminDocsStatus", `Deleted '${doc.title}' and cleaned up vectors.`, "success");
            loadAdminDocs();
          } catch (err) {
            showBanner("adminDocsStatus", err.message, "error");
          }
        });

        tdActions.appendChild(reprocessBtn);
        tdActions.appendChild(deleteBtn);
        tr.appendChild(tdActions);
        tbody.appendChild(tr);
      });
    } catch (err) {
      showBanner("adminDocsStatus", err.message || "Failed to load admin documents.", "error");
    }
  };

  const refreshBtn = document.getElementById("refreshAdminDocs");
  if (refreshBtn) refreshBtn.addEventListener("click", loadAdminDocs);

  const uploadForm = document.getElementById("uploadForm");
  if (uploadForm) {
    uploadForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fileInput = document.getElementById("uploadFile");
      if (!fileInput.files || !fileInput.files[0]) {
        showBanner("uploadStatus", "Please choose a PDF file.", "error");
        return;
      }

      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      fd.append("title", document.getElementById("uploadTitle").value.trim());
      const fields = [
        ["issuing_authority", "uploadAuthority"],
        ["department", "uploadDepartment"],
        ["scheme_name", "uploadScheme"],
        ["jurisdiction", "uploadJurisdiction"],
        ["category", "uploadCategory"],
        ["language", "uploadLanguage"],
        ["official_source_url", "uploadSourceUrl"],
        ["document_identifier", "uploadDocId"],
        ["publication_date", "uploadPubDate"],
      ];
      fields.forEach(([key, id]) => {
        const val = document.getElementById(id)?.value?.trim();
        if (val) fd.append(key, val);
      });

      const btn = document.getElementById("uploadSubmit");
      btn.disabled = true;
      showBanner("uploadStatus", "Uploading and scheduling indexing...", "info");
      try {
        const created = await apiFetch("/documents/upload", { method: "POST", body: fd });
        showBanner("uploadStatus", `Queued '${created.title}' (status: ${created.processing_status}).`, "success");
        uploadForm.reset();
        setTimeout(loadAdminDocs, 800);
      } catch (err) {
        showBanner("uploadStatus", err.message || "Upload failed.", "error");
      } finally {
        btn.disabled = false;
      }
    });
  }

  const urlForm = document.getElementById("urlIngestForm");
  if (urlForm) {
    urlForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("urlSubmit");
      btn.disabled = true;
      showBanner("urlStatus", "Validating URL and importing PDF...", "info");
      try {
        const created = await apiFetch("/documents/ingest-url", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            url: document.getElementById("urlInput").value.trim(),
            title: document.getElementById("urlTitle").value.trim(),
            issuing_authority: document.getElementById("urlAuthority").value.trim() || null,
            category: document.getElementById("urlCategory").value || null,
          }),
        });
        showBanner("urlStatus", `Queued '${created.title}' from official URL.`, "success");
        urlForm.reset();
        setTimeout(loadAdminDocs, 800);
      } catch (err) {
        showBanner("urlStatus", err.message || "URL import failed.", "error");
      } finally {
        btn.disabled = false;
      }
    });
  }

  loadAdminDocs();
}

// ================================
// INIT
// ================================

document.addEventListener("DOMContentLoaded", async () => {
  initMobileNav();
  initPasswordToggles();
  initLogin();
  initRegister();
  initQuestionBar();
  const user = await hydrateAuthHeader();
  initDocumentLibrary();
  await initDashboard(user);
  await initAdminConsole(user);
});
