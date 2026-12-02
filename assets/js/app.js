(() => {
  "use strict";

  const STORAGE_KEY = "siswahub_api_config_v1";

  const SAMPLE_STUDENTS = [
    {
      nis: "2026001",
      nama: "Alya Putri Rahmawati",
      kelas: "XI RPL 1",
      jurusan: "Rekayasa Perangkat Lunak",
      jenis_kelamin: "Perempuan",
      email: "alya.putri@sekolah.sch.id",
      telepon: "081234567801",
      alamat: "Jl. Merdeka No. 14, Bandung",
      status: "Aktif",
      nilai_rata: 91.5,
      custom_fields: { Ekstrakurikuler: "Robotika", Beasiswa: "Prestasi Akademik" },
    },
    {
      nis: "2026002",
      nama: "Bima Pratama Wijaya",
      kelas: "XII IPA 2",
      jurusan: "IPA",
      jenis_kelamin: "Laki-laki",
      email: "bima.pratama@sekolah.sch.id",
      telepon: "081234567802",
      alamat: "Jl. Diponegoro No. 27, Semarang",
      status: "Aktif",
      nilai_rata: 88.0,
      custom_fields: { Ekstrakurikuler: "Basket", "Wali Kelas": "Ibu Ratna Sari" },
    },
    {
      nis: "2026003",
      nama: "Citra Dewi Lestari",
      kelas: "X TKJ 1",
      jurusan: "Teknik Komputer dan Jaringan",
      jenis_kelamin: "Perempuan",
      email: "citra.dewi@sekolah.sch.id",
      telepon: "081234567803",
      alamat: "Jl. Ahmad Yani No. 5, Surabaya",
      status: "Aktif",
      nilai_rata: 85.4,
      custom_fields: { Ekstrakurikuler: "Klub Jaringan" },
    },
    {
      nis: "2025014",
      nama: "Dimas Saputra Nugroho",
      kelas: "XII IPS 1",
      jurusan: "IPS",
      jenis_kelamin: "Laki-laki",
      email: "dimas.saputra@sekolah.sch.id",
      telepon: "081234567804",
      alamat: "Jl. Sudirman No. 88, Yogyakarta",
      status: "Lulus",
      nilai_rata: 89.2,
      custom_fields: { "Tahun Lulus": "2026", "Universitas Tujuan": "UGM" },
    },
    {
      nis: "2026005",
      nama: "Eka Nurul Hidayah",
      kelas: "XI DKV 2",
      jurusan: "Desain Komunikasi Visual",
      jenis_kelamin: "Perempuan",
      email: "eka.nurul@sekolah.sch.id",
      telepon: "081234567805",
      alamat: "Jl. Gatot Subroto No. 19, Malang",
      status: "Cuti",
      nilai_rata: 83.0,
      custom_fields: { "Alasan Cuti": "Pertukaran Pelajar" },
    },
    {
      nis: "2026006",
      nama: "Fajar Ramadhan Hakim",
      kelas: "XI RPL 2",
      jurusan: "Rekayasa Perangkat Lunak",
      jenis_kelamin: "Laki-laki",
      email: "fajar.ramadhan@sekolah.sch.id",
      telepon: "081234567806",
      alamat: "Jl. Asia Afrika No. 41, Bandung",
      status: "Aktif",
      nilai_rata: 94.0,
      custom_fields: {
        Ekstrakurikuler: "Competitive Programming",
        Prestasi: "Juara 1 LKS Web Tech",
      },
    },
  ];

  const state = {
    students: [],
    filtered: [],
    logs: [],
    pendingDeleteId: null,
    apiConfig: loadApiConfig(),
  };

  const els = {
    statusDot: document.getElementById("api-status-dot"),
    statusLabel: document.getElementById("api-status-label"),
    banner: document.getElementById("connection-banner"),
    bannerTitle: document.getElementById("banner-title"),
    bannerDesc: document.getElementById("banner-desc"),
    kpiTotal: document.getElementById("kpi-total"),
    kpiEndpointMode: document.getElementById("kpi-endpoint-mode"),
    kpiAktif: document.getElementById("kpi-aktif"),
    kpiAktifPct: document.getElementById("kpi-aktif-pct"),
    kpiAvg: document.getElementById("kpi-avg"),
    kpiJurusan: document.getElementById("kpi-jurusan"),
    kpiLulusCuti: document.getElementById("kpi-lulus-cuti"),
    searchInput: document.getElementById("search-input"),
    filterStatus: document.getElementById("filter-status"),
    filterJurusan: document.getElementById("filter-jurusan"),
    filterGender: document.getElementById("filter-gender"),
    sortSelect: document.getElementById("sort-select"),
    tbody: document.getElementById("students-tbody"),
    tableSummary: document.getElementById("table-summary"),
    activeEndpointText: document.getElementById("active-endpoint-text"),
    inspectorPanel: document.getElementById("api-inspector"),
    inspectorList: document.getElementById("inspector-list"),
    inspectorCount: document.getElementById("inspector-count"),
    studentModal: document.getElementById("student-modal"),
    studentForm: document.getElementById("student-form"),
    modalTitle: document.getElementById("modal-title"),
    formError: document.getElementById("form-error"),
    customFieldsList: document.getElementById("custom-fields-list"),
    detailModal: document.getElementById("detail-modal"),
    detailBody: document.getElementById("detail-body"),
    deleteModal: document.getElementById("delete-modal"),
    deleteMessage: document.getElementById("delete-message"),
    apiModal: document.getElementById("api-modal"),
    apiModeSelect: document.getElementById("api-mode-select"),
    apiUrlInput: document.getElementById("api-url-input"),
    apiConfigStatus: document.getElementById("api-config-status"),
    toastContainer: document.getElementById("toast-container"),
  };

  function defaultLocalEndpoint() {
    if (window.location.protocol === "http:" || window.location.protocol === "https:") {
      return `${window.location.origin}/api/students`;
    }
    return "http://127.0.0.1:8000/api/students";
  }

  function loadApiConfig() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
      if (saved && saved.baseUrl) {
        return {
          mode: saved.mode === "external" ? "external" : "local",
          baseUrl: saved.baseUrl.replace(/\/+$/, ""),
        };
      }
    } catch {
      // Ignore malformed storage
    }
    return {
      mode: "local",
      baseUrl: defaultLocalEndpoint(),
    };
  }

  function saveApiConfig(config) {
    state.apiConfig = {
      mode: config.mode === "external" ? "external" : "local",
      baseUrl: config.baseUrl.trim().replace(/\/+$/, ""),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.apiConfig));
    els.activeEndpointText.textContent = state.apiConfig.baseUrl;
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, type = "info") {
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    els.toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3400);
  }

  function openModal(id) {
    document.getElementById(id).classList.remove("hidden");
  }

  function closeModal(id) {
    document.getElementById(id).classList.add("hidden");
  }

  function normalizeStudent(raw) {
    let customFields = raw.custom_fields;
    if (typeof customFields === "string") {
      try {
        customFields = JSON.parse(customFields);
      } catch {
        customFields = {};
      }
    }
    if (!customFields || typeof customFields !== "object" || Array.isArray(customFields)) {
      customFields = {};
    }

    const rawScore = raw.nilai_rata;
    const parsedScore =
      rawScore === null || rawScore === undefined || rawScore === ""
        ? null
        : Number(rawScore);

    return {
      id: raw.id,
      nis: String(raw.nis ?? "").trim(),
      nama: String(raw.nama ?? "").trim(),
      kelas: String(raw.kelas ?? "").trim(),
      jurusan: String(raw.jurusan ?? "").trim(),
      jenis_kelamin: raw.jenis_kelamin || "Laki-laki",
      email: String(raw.email ?? "").trim(),
      telepon: String(raw.telepon ?? "").trim(),
      alamat: String(raw.alamat ?? "").trim(),
      status: raw.status || "Aktif",
      nilai_rata: Number.isFinite(parsedScore) ? parsedScore : null,
      custom_fields: customFields,
      created_at: raw.created_at || "",
      updated_at: raw.updated_at || "",
    };
  }

  function unwrapList(json) {
    if (Array.isArray(json)) return json;
    if (json && Array.isArray(json.data)) return json.data;
    if (json && Array.isArray(json.items)) return json.items;
    return [];
  }

  function unwrapItem(json) {
    if (json && json.data && !Array.isArray(json.data)) return json.data;
    return json;
  }

  function addApiLog(entry) {
    state.logs.unshift(entry);
    if (state.logs.length > 30) {
      state.logs.pop();
    }
    renderLogs();
  }

  function renderLogs() {
    els.inspectorCount.textContent = String(state.logs.length);
    if (state.logs.length === 0) {
      els.inspectorList.innerHTML = '<p class="empty-log">Belum ada permintaan API tercatat.</p>';
      return;
    }

    els.inspectorList.innerHTML = state.logs
      .map((log) => {
        const statusClass = log.ok ? "ok" : "err";
        const preview =
          log.preview !== undefined
            ? `<pre class="log-preview">${escapeHtml(
                typeof log.preview === "string"
                  ? log.preview
                  : JSON.stringify(log.preview, null, 2)
              )}</pre>`
            : "";
        return `
          <div class="log-item">
            <div class="log-top">
              <span class="method-badge method-${escapeHtml(log.method)}">${escapeHtml(log.method)}</span>
              <span class="log-url">${escapeHtml(log.url)}</span>
              <span class="log-status ${statusClass}">${escapeHtml(String(log.status))} • ${log.durationMs} ms</span>
            </div>
            ${preview}
          </div>
        `;
      })
      .join("");
  }

  async function apiRequest(method, pathSuffix = "", body = null) {
    const url = `${state.apiConfig.baseUrl}${pathSuffix}`;
    const started = performance.now();
    const options = {
      method,
      headers: { Accept: "application/json" },
    };

    if (body !== null) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }

    let response;
    let json = null;
    try {
      response = await fetch(url, options);
      const text = await response.text();
      try {
        json = text ? JSON.parse(text) : {};
      } catch {
        json = { raw: text };
      }

      const durationMs = Math.round(performance.now() - started);
      addApiLog({
        method,
        url,
        status: response.status,
        ok: response.ok,
        durationMs,
        preview: json,
      });

      if (!response.ok) {
        const errMsg =
          (json && (json.error || json.message)) ||
          `Permintaan gagal dengan status HTTP ${response.status}`;
        throw new Error(errMsg);
      }
      return json;
    } catch (err) {
      if (!response) {
        const durationMs = Math.round(performance.now() - started);
        addApiLog({
          method,
          url,
          status: "NETWORK ERROR",
          ok: false,
          durationMs,
          preview: err.message,
        });
      }
      throw err;
    }
  }

  function setConnectionStatus(online, message = "") {
    els.statusDot.className = `status-dot ${online ? "status-online" : "status-offline"}`;
    const modeLabel = state.apiConfig.mode === "external" ? "API Eksternal" : "API Lokal";
    els.statusLabel.textContent = online ? `${modeLabel} Terhubung` : `${modeLabel} Terputus`;

    if (online) {
      els.banner.classList.add("hidden");
    } else {
      els.bannerTitle.textContent = "Tidak dapat terhubung ke endpoint API";
      els.bannerDesc.textContent =
        message ||
        "Pastikan server API Lokal berjalan (python server.py) atau atur URL MockAPI eksternal Anda.";
      els.banner.classList.remove("hidden");
    }
  }

  async function loadStudents() {
    els.activeEndpointText.textContent = state.apiConfig.baseUrl;
    els.statusDot.className = "status-dot status-checking";
    els.statusLabel.textContent = "Menghubungkan...";

    try {
      const json = await apiRequest("GET");
      const items = unwrapList(json).map(normalizeStudent);
      state.students = items;
      setConnectionStatus(true);
      populateJurusanFilter();
      applyFiltersAndRender();
    } catch (err) {
      state.students = [];
      state.filtered = [];
      setConnectionStatus(false, `${err.message} (${state.apiConfig.baseUrl})`);
      renderTable();
      updateKpis();
    }
  }

  function populateJurusanFilter() {
    const previous = els.filterJurusan.value;
    const set = new Set(state.students.map((s) => s.jurusan).filter(Boolean));
    const options = Array.from(set).sort((a, b) => a.localeCompare(b, "id"));

    els.filterJurusan.innerHTML = '<option value="">Semua Jurusan</option>';
    for (const jur of options) {
      const opt = document.createElement("option");
      opt.value = jur;
      opt.textContent = jur;
      els.filterJurusan.appendChild(opt);
    }
    if (options.includes(previous)) {
      els.filterJurusan.value = previous;
    }
  }

  function applyFiltersAndRender() {
    const q = els.searchInput.value.trim().toLowerCase();
    const status = els.filterStatus.value;
    const jurusan = els.filterJurusan.value;
    const gender = els.filterGender.value;
    const [sortField, sortDir] = els.sortSelect.value.split(":");

    const list = state.students.filter((s) => {
      if (status && s.status !== status) return false;
      if (jurusan && s.jurusan !== jurusan) return false;
      if (gender && s.jenis_kelamin !== gender) return false;
      if (q) {
        const customText = Object.entries(s.custom_fields || {})
          .map(([k, v]) => `${k} ${v}`)
          .join(" ");
        const haystack = [
          s.nis,
          s.nama,
          s.kelas,
          s.jurusan,
          s.email,
          s.telepon,
          s.alamat,
          customText,
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      let cmp = 0;
      if (sortField === "nilai_rata") {
        const av = a.nilai_rata ?? -1;
        const bv = b.nilai_rata ?? -1;
        cmp = av - bv;
      } else if (sortField === "id") {
        cmp = Number(a.id || 0) - Number(b.id || 0);
      } else {
        cmp = String(a[sortField] ?? "").localeCompare(String(b[sortField] ?? ""), "id");
      }
      return sortDir === "desc" ? -cmp : cmp;
    });

    state.filtered = list;
    updateKpis();
    renderTable();
  }

  function updateKpis() {
    const all = state.students;
    const total = all.length;
    const aktif = all.filter((s) => s.status === "Aktif").length;
    const lulus = all.filter((s) => s.status === "Lulus").length;
    const cuti = all.filter((s) => s.status === "Cuti").length;
    const scored = all.filter((s) => s.nilai_rata !== null);
    const avg =
      scored.length > 0
        ? (scored.reduce((acc, s) => acc + s.nilai_rata, 0) / scored.length).toFixed(1)
        : "-";
    const jurusanCount = new Set(all.map((s) => s.jurusan).filter(Boolean)).size;
    const pct = total > 0 ? Math.round((aktif / total) * 100) : 0;

    els.kpiTotal.textContent = String(total);
    els.kpiEndpointMode.textContent =
      state.apiConfig.mode === "external" ? "Sumber: API Eksternal" : "Sumber: REST API Lokal";
    els.kpiAktif.textContent = String(aktif);
    els.kpiAktifPct.textContent = `${pct}% dari total`;
    els.kpiAvg.textContent = avg;
    els.kpiJurusan.textContent = String(jurusanCount);
    els.kpiLulusCuti.textContent = `Lulus: ${lulus} • Cuti: ${cuti}`;
  }

  function statusBadgeClass(status) {
    const map = {
      Aktif: "badge-aktif",
      Lulus: "badge-lulus",
      Cuti: "badge-cuti",
      Nonaktif: "badge-nonaktif",
    };
    return map[status] || "badge-aktif";
  }

  function renderTable() {
    const list = state.filtered;
    els.tableSummary.textContent = `Menampilkan ${list.length} dari ${state.students.length} siswa`;

    if (list.length === 0) {
      const msg =
        state.students.length === 0
          ? 'Belum ada data siswa. Klik "+ Tambah Siswa" atau "Muat Contoh".'
          : "Tidak ada siswa yang cocok dengan pencarian/filter.";
      els.tbody.innerHTML = `<tr><td colspan="8" class="empty-state">${escapeHtml(msg)}</td></tr>`;
      return;
    }

    els.tbody.innerHTML = list
      .map((s) => {
        const customEntries = Object.entries(s.custom_fields || {});
        const customHtml =
          customEntries.length > 0
            ? `<div class="custom-tags">${customEntries
                .map(
                  ([k, v]) =>
                    `<span class="custom-tag"><strong>${escapeHtml(k)}:</strong> ${escapeHtml(v)}</span>`
                )
                .join("")}</div>`
            : '<span class="student-sub">-</span>';

        const scoreHtml = s.nilai_rata !== null ? escapeHtml(s.nilai_rata.toFixed(1)) : "-";
        const contactLine = [s.email, s.telepon].filter(Boolean).join(" • ") || "-";

        return `
          <tr>
            <td><span class="nis-pill">${escapeHtml(s.nis)}</span></td>
            <td>
              <div class="student-name">${escapeHtml(s.nama)}</div>
              <div class="student-sub">${escapeHtml(s.jenis_kelamin)}</div>
            </td>
            <td>
              <div class="student-name">${escapeHtml(s.kelas)}</div>
              <div class="student-sub">${escapeHtml(s.jurusan)}</div>
            </td>
            <td>
              <div>${escapeHtml(contactLine)}</div>
              <div class="student-sub">${escapeHtml(s.alamat || "-")}</div>
            </td>
            <td><strong>${scoreHtml}</strong></td>
            <td><span class="badge ${statusBadgeClass(s.status)}">${escapeHtml(s.status)}</span></td>
            <td>${customHtml}</td>
            <td class="col-actions">
              <div class="row-actions">
                <button type="button" class="btn-icon" data-action="detail" data-id="${escapeHtml(s.id)}">Detail</button>
                <button type="button" class="btn-icon" data-action="edit" data-id="${escapeHtml(s.id)}">Edit</button>
                <button type="button" class="btn-icon btn-icon-danger" data-action="delete" data-id="${escapeHtml(s.id)}">Hapus</button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  function addCustomFieldRow(key = "", value = "") {
    const row = document.createElement("div");
    row.className = "custom-field-row";

    const keyInput = document.createElement("input");
    keyInput.type = "text";
    keyInput.className = "input cf-key";
    keyInput.placeholder = "Nama field (mis. Ekstrakurikuler)";
    keyInput.value = key;

    const valInput = document.createElement("input");
    valInput.type = "text";
    valInput.className = "input cf-value";
    valInput.placeholder = "Nilai (mis. Robotika)";
    valInput.value = value;

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn-sm btn-outline";
    removeBtn.textContent = "Hapus";
    removeBtn.addEventListener("click", () => row.remove());

    row.append(keyInput, valInput, removeBtn);
    els.customFieldsList.appendChild(row);
  }

  function collectCustomFields() {
    const result = {};
    const rows = els.customFieldsList.querySelectorAll(".custom-field-row");
    for (const row of rows) {
      const k = row.querySelector(".cf-key").value.trim();
      const v = row.querySelector(".cf-value").value.trim();
      if (k) {
        result[k] = v;
      }
    }
    return result;
  }

  function openStudentModal(student = null) {
    els.formError.classList.add("hidden");
    els.formError.textContent = "";
    els.customFieldsList.innerHTML = "";

    if (student) {
      els.modalTitle.textContent = "Edit Data Siswa";
      document.getElementById("field-id").value = student.id;
      document.getElementById("field-nis").value = student.nis;
      document.getElementById("field-nama").value = student.nama;
      document.getElementById("field-kelas").value = student.kelas;
      document.getElementById("field-jurusan").value = student.jurusan;
      document.getElementById("field-gender").value = student.jenis_kelamin;
      document.getElementById("field-status").value = student.status;
      document.getElementById("field-email").value = student.email;
      document.getElementById("field-telepon").value = student.telepon;
      document.getElementById("field-nilai").value =
        student.nilai_rata !== null ? student.nilai_rata : "";
      document.getElementById("field-alamat").value = student.alamat;

      const entries = Object.entries(student.custom_fields || {});
      if (entries.length > 0) {
        entries.forEach(([k, v]) => addCustomFieldRow(k, v));
      } else {
        addCustomFieldRow();
      }
    } else {
      els.modalTitle.textContent = "Tambah Data Siswa";
      els.studentForm.reset();
      document.getElementById("field-id").value = "";
      document.getElementById("field-gender").value = "Laki-laki";
      document.getElementById("field-status").value = "Aktif";
      addCustomFieldRow();
    }
    openModal("student-modal");
  }

  function openDetailModal(student) {
    const customEntries = Object.entries(student.custom_fields || {});
    const customHtml =
      customEntries.length > 0
        ? customEntries
            .map(
              ([k, v]) =>
                `<div class="detail-item"><span class="detail-label">${escapeHtml(
                  k
                )}</span><span class="detail-value">${escapeHtml(v || "-")}</span></div>`
            )
            .join("")
        : '<div class="detail-item"><span class="detail-label">Data Bebas</span><span class="detail-value">Tidak ada atribut tambahan</span></div>';

    els.detailBody.innerHTML = `
      <div class="detail-grid">
        <div class="detail-item"><span class="detail-label">NIS</span><span class="detail-value">${escapeHtml(student.nis)}</span></div>
        <div class="detail-item"><span class="detail-label">Nama Lengkap</span><span class="detail-value">${escapeHtml(student.nama)}</span></div>
        <div class="detail-item"><span class="detail-label">Kelas</span><span class="detail-value">${escapeHtml(student.kelas)}</span></div>
        <div class="detail-item"><span class="detail-label">Jurusan</span><span class="detail-value">${escapeHtml(student.jurusan)}</span></div>
        <div class="detail-item"><span class="detail-label">Jenis Kelamin</span><span class="detail-value">${escapeHtml(student.jenis_kelamin)}</span></div>
        <div class="detail-item"><span class="detail-label">Status</span><span class="detail-value">${escapeHtml(student.status)}</span></div>
        <div class="detail-item"><span class="detail-label">Email</span><span class="detail-value">${escapeHtml(student.email || "-")}</span></div>
        <div class="detail-item"><span class="detail-label">No. Telepon</span><span class="detail-value">${escapeHtml(student.telepon || "-")}</span></div>
        <div class="detail-item"><span class="detail-label">Nilai Rata-rata</span><span class="detail-value">${student.nilai_rata !== null ? escapeHtml(student.nilai_rata) : "-"}</span></div>
        <div class="detail-item"><span class="detail-label">Alamat</span><span class="detail-value">${escapeHtml(student.alamat || "-")}</span></div>
        ${customHtml}
      </div>
      <h3 style="margin: 0 0 8px; font-size: 0.9rem;">Payload JSON dari API</h3>
      <pre class="json-box">${escapeHtml(JSON.stringify(student, null, 2))}</pre>
    `;
    openModal("detail-modal");
  }

  async function handleSaveStudent(event) {
    event.preventDefault();
    els.formError.classList.add("hidden");

    const id = document.getElementById("field-id").value.trim();
    const nilaiRaw = document.getElementById("field-nilai").value.trim();

    const payload = {
      nis: document.getElementById("field-nis").value.trim(),
      nama: document.getElementById("field-nama").value.trim(),
      kelas: document.getElementById("field-kelas").value.trim(),
      jurusan: document.getElementById("field-jurusan").value.trim(),
      jenis_kelamin: document.getElementById("field-gender").value,
      status: document.getElementById("field-status").value,
      email: document.getElementById("field-email").value.trim(),
      telepon: document.getElementById("field-telepon").value.trim(),
      alamat: document.getElementById("field-alamat").value.trim(),
      nilai_rata: nilaiRaw === "" ? null : Number(nilaiRaw),
      custom_fields: collectCustomFields(),
    };

    if (!payload.nis || !payload.nama || !payload.kelas || !payload.jurusan) {
      els.formError.textContent = "NIS, Nama Lengkap, Kelas, dan Jurusan wajib diisi.";
      els.formError.classList.remove("hidden");
      return;
    }

    const submitBtn = document.getElementById("btn-submit-student");
    submitBtn.disabled = true;

    try {
      if (id) {
        const res = await apiRequest("PUT", `/${encodeURIComponent(id)}`, payload);
        const updated = normalizeStudent(unwrapItem(res));
        const idx = state.students.findIndex((s) => String(s.id) === String(id));
        if (idx >= 0) state.students[idx] = updated;
        showToast("Data siswa berhasil diperbarui.", "success");
      } else {
        const res = await apiRequest("POST", "", payload);
        const created = normalizeStudent(unwrapItem(res));
        state.students.unshift(created);
        showToast("Siswa baru berhasil ditambahkan.", "success");
      }

      closeModal("student-modal");
      populateJurusanFilter();
      applyFiltersAndRender();
    } catch (err) {
      els.formError.textContent = err.message;
      els.formError.classList.remove("hidden");
    } finally {
      submitBtn.disabled = false;
    }
  }

  async function handleConfirmDelete() {
    const id = state.pendingDeleteId;
    if (!id) return;

    const btn = document.getElementById("btn-confirm-delete");
    btn.disabled = true;
    try {
      await apiRequest("DELETE", `/${encodeURIComponent(id)}`);
      state.students = state.students.filter((s) => String(s.id) !== String(id));
      closeModal("delete-modal");
      populateJurusanFilter();
      applyFiltersAndRender();
      showToast("Data siswa berhasil dihapus.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
      state.pendingDeleteId = null;
    }
  }

  async function handleSeedSampleData() {
    const btn = document.getElementById("btn-seed");
    btn.disabled = true;
    try {
      if (state.apiConfig.mode === "local") {
        const res = await apiRequest("POST", "/seed");
        const inserted = res.inserted ?? 0;
        await loadStudents();
        showToast(
          inserted > 0
            ? `${inserted} data contoh ditambahkan ke database.`
            : "Semua data contoh sudah ada.",
          "success"
        );
      } else {
        const existingNis = new Set(state.students.map((s) => s.nis));
        let added = 0;
        for (const item of SAMPLE_STUDENTS) {
          if (existingNis.has(item.nis)) continue;
          await apiRequest("POST", "", item);
          added += 1;
        }
        await loadStudents();
        showToast(
          added > 0
            ? `${added} data contoh berhasil dikirim ke API eksternal.`
            : "Data contoh sudah tersedia di API eksternal.",
          "success"
        );
      }
    } catch (err) {
      showToast(`Gagal memuat contoh: ${err.message}`, "error");
    } finally {
      btn.disabled = false;
    }
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function exportData(format) {
    const rows = state.filtered;
    if (rows.length === 0) {
      showToast("Tidak ada data untuk diexport.", "error");
      return;
    }
    if (format === "json") {
      downloadFile(
        "data_siswa.json",
        JSON.stringify(rows, null, 2),
        "application/json;charset=utf-8"
      );
      showToast("Data berhasil diexport ke JSON.", "success");
      return;
    }

    const headers = [
      "id",
      "nis",
      "nama",
      "kelas",
      "jurusan",
      "jenis_kelamin",
      "email",
      "telepon",
      "alamat",
      "status",
      "nilai_rata",
      "custom_fields",
    ];
    const safeCell = (val) => {
      let text = val === null || val === undefined ? "" : String(val);
      if (text && ["=", "+", "-", "@", "\t", "\r"].includes(text[0])) {
        text = `'${text}`;
      }
      return `"${text.replace(/"/g, '""')}"`;
    };
    const csvLines = [headers.join(",")];
    for (const row of rows) {
      csvLines.push(
        [
          row.id,
          row.nis,
          row.nama,
          row.kelas,
          row.jurusan,
          row.jenis_kelamin,
          row.email,
          row.telepon,
          row.alamat,
          row.status,
          row.nilai_rata ?? "",
          JSON.stringify(row.custom_fields || {}),
        ]
          .map(safeCell)
          .join(",")
      );
    }
    downloadFile("data_siswa.csv", `\ufeff${csvLines.join("\n")}`, "text/csv;charset=utf-8");
    showToast("Data berhasil diexport ke CSV.", "success");
  }

  function openApiConfigModal() {
    els.apiModeSelect.value = state.apiConfig.mode;
    els.apiUrlInput.value = state.apiConfig.baseUrl;
    els.apiConfigStatus.textContent = "";
    openModal("api-modal");
  }

  async function testApiConnection() {
    const testUrl = els.apiUrlInput.value.trim().replace(/\/+$/, "");
    if (!testUrl) {
      els.apiConfigStatus.textContent = "Masukkan URL endpoint API terlebih dahulu.";
      return;
    }
    els.apiConfigStatus.textContent = "Menguji koneksi ke endpoint...";
    try {
      const res = await fetch(testUrl, { headers: { Accept: "application/json" } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      const count = unwrapList(json).length;
      els.apiConfigStatus.textContent = `Koneksi berhasil! Ditemukan ${count} data dari endpoint.`;
    } catch (err) {
      els.apiConfigStatus.textContent = `Gagal terhubung: ${err.message}`;
    }
  }

  function bindEvents() {
    document
      .getElementById("btn-add-student")
      .addEventListener("click", () => openStudentModal(null));
    document
      .getElementById("btn-add-custom-field")
      .addEventListener("click", () => addCustomFieldRow());
    document
      .getElementById("btn-refresh")
      .addEventListener("click", () => loadStudents());
    document
      .getElementById("btn-seed")
      .addEventListener("click", () => handleSeedSampleData());
    document
      .getElementById("btn-export-csv")
      .addEventListener("click", () => exportData("csv"));
    document
      .getElementById("btn-export-json")
      .addEventListener("click", () => exportData("json"));
    document
      .getElementById("btn-api-config")
      .addEventListener("click", openApiConfigModal);
    document
      .getElementById("btn-banner-config")
      .addEventListener("click", openApiConfigModal);
    document
      .getElementById("btn-banner-retry")
      .addEventListener("click", () => loadStudents());
    document
      .getElementById("btn-test-api")
      .addEventListener("click", testApiConnection);
    document
      .getElementById("btn-confirm-delete")
      .addEventListener("click", handleConfirmDelete);

    document.getElementById("btn-toggle-inspector").addEventListener("click", () => {
      els.inspectorPanel.classList.toggle("hidden");
    });
    document.getElementById("btn-close-inspector").addEventListener("click", () => {
      els.inspectorPanel.classList.add("hidden");
    });
    document.getElementById("btn-clear-logs").addEventListener("click", () => {
      state.logs = [];
      renderLogs();
    });

    els.apiModeSelect.addEventListener("change", () => {
      if (els.apiModeSelect.value === "local") {
        els.apiUrlInput.value = defaultLocalEndpoint();
      } else if (els.apiUrlInput.value === defaultLocalEndpoint()) {
        els.apiUrlInput.value = "";
      }
    });

    document.getElementById("api-config-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const url = els.apiUrlInput.value.trim();
      if (!url) {
        els.apiConfigStatus.textContent = "URL endpoint wajib diisi.";
        return;
      }
      saveApiConfig({
        mode: els.apiModeSelect.value,
        baseUrl: url,
      });
      closeModal("api-modal");
      loadStudents();
    });

    els.studentForm.addEventListener("submit", handleSaveStudent);

    [els.searchInput, els.filterStatus, els.filterJurusan, els.filterGender, els.sortSelect].forEach(
      (el) => {
        el.addEventListener("input", applyFiltersAndRender);
        el.addEventListener("change", applyFiltersAndRender);
      }
    );

    els.tbody.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-action]");
      if (!btn) return;
      const id = btn.dataset.id;
      const action = btn.dataset.action;
      const student = state.students.find((s) => String(s.id) === String(id));
      if (!student) return;

      if (action === "detail") {
        openDetailModal(student);
      } else if (action === "edit") {
        openStudentModal(student);
      } else if (action === "delete") {
        state.pendingDeleteId = student.id;
        els.deleteMessage.textContent = `Yakin ingin menghapus data siswa "${student.nama}" (NIS: ${student.nis})?`;
        openModal("delete-modal");
      }
    });

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) {
          backdrop.classList.add("hidden");
        }
      });
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-backdrop").forEach((m) => m.classList.add("hidden"));
      }
    });
  }

  bindEvents();
  loadStudents();
})();
