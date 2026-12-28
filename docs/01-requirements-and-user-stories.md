# Dokumen Spesifikasi Kebutuhan & User Stories

**Proyek:** Task & Sprint Tracker  
**Versi Baseline:** `v1.0`  
**Penyusun:** Alif Bimantara

---

## 1. Latar Belakang & Problem Statement

Tim pengembang perangkat lunak berskala kecil sering mengalami kesulitan melacak status pekerjaan harian, menjaga kapasitas *sprint* agar tidak melebihi batas kemampuan tim (*overcommitment*), serta menyusun ringkasan progres *sprint* secara konsisten. Penggunaan daftar catatan lepas tanpa aturan transisi status dan validasi kapasitas sering menyebabkan:

1. Tugas berpindah status secara tidak sah (misalnya langsung melompat dari *Backlog/To Do* ke *Done* tanpa pernah dikerjakan atau ditinjau).
2. *Sprint* kelebihan beban (*story points* melebihi kapasitas) sehingga target penyelesaian tidak tercapai.
3. Tugas yang melewati tenggat waktu (*overdue*) tidak terdeteksi sejak dini.
4. Laporan *velocity* dan tingkat penyelesaian *sprint* harus dihitung manual setiap akhir iterasi.

**Problem Statement:**  
Tim pengembang membutuhkan aplikasi manajemen tugas dan *sprint* yang ringan, terstruktur, dan tervalidasi secara otomatis agar alur kerja tugas terjamin integritasnya, kapasitas *sprint* terkendali, penyaringan tugas fleksibel, dan pelaporan progres *sprint* dapat diekspor secara instan dalam berbagai format.

---

## 2. Stakeholder & Ruang Lingkup

### 2.1 Daftar Stakeholder

| Stakeholder | Peran | Kepentingan Utama |
| :--- | :--- | :--- |
| **Product Owner (PO)** | Pemilik produk & backlog | Membuat tugas dengan prioritas dan estimasi *story points*, memantau progres penyelesaian *sprint*. |
| **Scrum Master / Tech Lead** | Pengelola siklus sprint | Merencanakan *sprint* sesuai kapasitas, menjaga hanya satu *sprint* aktif pada satu waktu, dan mengekspor laporan *sprint*. |
| **Developer (Anggota Tim)** | Pelaksana tugas | Menerima penugasan, memperbarui status pekerjaan secara valid, serta menyaring tugas berdasarkan penanggung jawab, prioritas, atau status *overdue*. |

### 2.2 Batasan Ruang Lingkup (*Scope*)

| In-Scope (Termasuk Rilis v1.0) | Out-of-Scope (Di Luar Rilis v1.0) |
| :--- | :--- |
| Manajemen tugas (*create, view, assign, transition status, delete*). | Autentikasi multi-user berbasis OAuth/JWT jarak jauh. |
| Validasi *state machine* status tugas (`TODO -> IN_PROGRESS -> IN_REVIEW -> DONE`, serta status `BLOCKED`). | Antarmuka Web SPA atau aplikasi mobile. |
| Manajemen *sprint* (*create, add/remove task, start, complete* dengan *carryover* tugas belum selesai). | Integrasi webhook Jira/Slack secara langsung (cukup abstraksi `NotificationChannel`). |
| Validasi batas kapasitas *story points* sprint dan aturan maksimal 1 sprint aktif. | Basis data relasional terdistribusi (digunakan penyimpanan *In-Memory* dan *JSON File*). |
| Filter tugas komposabel (status, prioritas, assignee, sprint, overdue, `AND`/`OR`/`NOT`). | Manajemen lampiran berkas biner pada tugas. |
| Laporan metrik *sprint* (total poin, *completed points*, *completion rate*, *velocity*, *overdue count*) & ekspor ke Markdown, JSON, dan CSV. | Grafik *burndown* interaktif berbasis browser. |
| Antarmuka Command-Line Interface (CLI) untuk pengoperasian end-to-end. | Penjadwalan email otomatis berbasis server SMTP. |

---

## 3. Daftar Kebutuhan Fungsional (*Functional Requirements*)

| ID | Nama Kebutuhan | Deskripsi Kebutuhan |
| :--- | :--- | :--- |
| **FR-01** | Pengelolaan Tugas | Sistem harus memungkinkan pembuatan tugas baru dengan judul (wajib, tidak kosong), deskripsi opsional, prioritas (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), estimasi *story points* (bilangan bulat `1–21`), dan tenggat opsional (*due date*). |
| **FR-02** | Penugasan (*Assignment*) | Sistem harus memungkinkan penugasan atau pengubahan penanggung jawab (*assignee*) pada sebuah tugas yang belum berstatus `DONE`. |
| **FR-03** | Transisi Status Terkendali | Sistem harus menegakkan aturan transisi status tugas (*state machine*): `TODO -> IN_PROGRESS`, `IN_PROGRESS -> IN_REVIEW / BLOCKED / TODO`, `BLOCKED -> IN_PROGRESS / TODO`, `IN_REVIEW -> DONE / IN_PROGRESS`. Transisi di luar aturan harus ditolak. |
| **FR-04** | Penyaringan Tugas Fleksibel | Sistem harus mendukung penyaringan daftar tugas berdasarkan status, prioritas, *assignee*, ID *sprint*, kondisi *overdue*, serta kombinasi logika (`AND`, `OR`, `NOT`). |
| **FR-05** | Perencanaan & Kapasitas Sprint | Sistem harus memungkinkan pembuatan *sprint* dengan nama, kapasitas maksimum *story points* (> 0), dan penambahan/penghapusan tugas ke *sprint* dengan menolak penambahan jika melebihi sisa kapasitas. |
| **FR-06** | Siklus Hidup Sprint | Sistem harus mengatur siklus *sprint* (`PLANNED -> ACTIVE -> COMPLETED`), melarang lebih dari satu *sprint* berstatus `ACTIVE` secara bersamaan, dan saat *sprint* diselesaikan, tugas yang belum `DONE` dapat dilepas kembali ke backlog (*carryover*). |
| **FR-07** | Pelaporan & Ekspor Sprint | Sistem harus menghitung metrik *sprint* (jumlah tugas per status, total *story points*, *completed points*, persentase penyelesaian, dan daftar tugas *overdue*) serta mengekspornya dalam format **Markdown**, **JSON**, dan **CSV**. |
| **FR-08** | Notifikasi Event & Persistensi | Sistem harus memancarkan event domain pada aksi penting (pembuatan tugas, perubahan status, aktivasi/penyelesaian sprint) ke saluran notifikasi terpasang serta mendukung persistensi data ke berkas JSON secara atomik. |

---

## 4. Daftar Kebutuhan Non-Fungsional (*Non-Functional Requirements*)

| ID | Kategori | Spesifikasi Terukur |
| :--- | :--- | :--- |
| **NFR-01** | Maintainability (SOLID) | Seluruh kode sumber terstruktur dalam modul berlapis (`domain`, `interfaces`, `infrastructure`, `strategies`, `exporters`, `services`, `cli`) yang mematuhi seluruh prinsip **SOLID** tanpa *circular dependency*. |
| **NFR-02** | Testability & Coverage | Kode memiliki *unit test* dan *integration test* otomatis menggunakan `pytest` dengan cakupan kode (*code coverage*) **minimal 90%**, dan 100% pengujian bersifat deterministik (menggunakan `FixedClock` dan *in-memory adapters*). |
| **NFR-03** | Code Quality & Style | 100% kode sumber (`src/` dan `tests/`) lulus pemeriksaan statis (`ruff check`) dan konsistensi format (`ruff format --check`) tanpa peringatan. |
| **NFR-04** | Reliability & Data Integrity | Penyimpanan ke berkas JSON menggunakan penulisan aman (*atomic write* via temporary file + replace) sehingga berkas data tidak korup jika proses terhenti. |
| **NFR-05** | Automation (CI) | Pipeline **GitHub Actions CI** wajib berjalan otomatis pada setiap `push` dan `pull_request` ke `main` pada matriks Python 3.11, 3.12, dan 3.13. |

---

## 5. User Stories & Acceptance Criteria

### US-01 — Membuat dan Mengelola Tugas Baru (`FR-01`, `FR-08`)
> **As a** Product Owner,  
> **I want to** membuat tugas baru lengkap dengan prioritas, estimasi *story points*, dan tenggat waktu,  
> **So that** seluruh pekerjaan tim tercatat terstruktur di backlog.

- **Prioritas:** Must Have | **Estimasi:** 3 Story Points
- **Acceptance Criteria:**
  - **AC-01.1 (Positif):** *Given* sistem siap menerima tugas baru, *When* pengguna membuat tugas dengan judul `"Implementasi Login"`, prioritas `HIGH`, dan `5` story points, *Then* tugas tersimpan dengan status awal `TODO`, ID unik (`TASK-001`), dan notifikasi `task.created` dipancarkan.
  - **AC-01.2 (Negatif / Edge Case):** *Given* pengguna mengisi form pembuatan tugas, *When* judul kosong/hanya spasi atau `story_points <= 0` atau `story_points > 21`, *Then* sistem menolak pembuatan dengan `ValidationError` dan tidak menyimpan data.

### US-02 — Menugaskan Tugas ke Anggota Tim (`FR-02`)
> **As a** Tech Lead,  
> **I want to** menugaskan sebuah tugas kepada anggota tim tertentu,  
> **So that** tanggung jawab pengerjaan setiap item backlog jelas.

- **Prioritas:** Must Have | **Estimasi:** 2 Story Points
- **Acceptance Criteria:**
  - **AC-02.1 (Positif):** *Given* tugas `TASK-001` berstatus `TODO`, *When* Tech Lead menugaskan ke `"Alif"`, *Then* `task.assignee` berubah menjadi `"Alif"` dan event `task.assigned` dipancarkan.
  - **AC-02.2 (Negatif / Edge Case):** *Given* tugas `TASK-001` sudah berstatus `DONE`, *When* Tech Lead mencoba mengganti assignee, *Then* sistem menolak operasi dengan `InvalidStateTransitionError`.

### US-03 — Memperbarui Status Tugas Sesuai Alur Kerja (`FR-03`)
> **As a** Developer,  
> **I want to** memindahkan status tugas mengikuti alur kerja yang valid (`TODO -> IN_PROGRESS -> IN_REVIEW -> DONE`),  
> **So that** status progres di papan kerja selalu akurat dan tidak ada tahap review yang terlewati.

- **Prioritas:** Must Have | **Estimasi:** 3 Story Points
- **Acceptance Criteria:**
  - **AC-03.1 (Positif):** *Given* tugas `TASK-001` berstatus `TODO`, *When* Developer memindahkan ke `IN_PROGRESS`, lalu `IN_REVIEW`, lalu `DONE`, *Then* setiap transisi berhasil dan waktu penyelesaian (`completed_at`) tercatat saat mencapai `DONE`.
  - **AC-03.2 (Negatif / Edge Case):** *Given* tugas `TASK-001` masih berstatus `TODO`, *When* Developer mencoba memindahkan langsung ke `DONE`, *Then* sistem menolak dengan `InvalidStateTransitionError` dan status tetap `TODO`.

### US-04 — Menyaring Tugas Secara Fleksibel (`FR-04`)
> **As a** Developer,  
> **I want to** menyaring tugas berdasarkan kombinasi kriteria seperti status, prioritas, penanggung jawab, atau keterlambatan (*overdue*),  
> **So that** saya dapat segera fokus pada tugas paling mendesak milik saya.

- **Prioritas:** Should Have | **Estimasi:** 3 Story Points
- **Acceptance Criteria:**
  - **AC-04.1 (Positif):** *Given* terdapat 5 tugas dengan berbagai status, prioritas, dan tenggat, *When* Developer menerapkan filter gabungan `AndFilter(AssigneeFilter("Alif"), OverdueFilter(now))`, *Then* sistem hanya mengembalikan tugas milik `"Alif"` yang belum `DONE` dan `due_date < now`.
  - **AC-04.2 (Edge Case):** *Given* tugas yang sudah berstatus `DONE` memiliki `due_date` di masa lalu, *When* filter `OverdueFilter(now)` dijalankan, *Then* tugas tersebut **tidak** dianggap *overdue*.

### US-05 — Merencanakan Sprint dengan Batas Kapasitas (`FR-05`)
> **As a** Scrum Master,  
> **I want to** membuat *sprint* dengan kapasitas maksimum *story points* dan memasukkan tugas ke dalamnya,  
> **So that** tim tidak mengalami kelebihan beban kerja dalam satu iterasi.

- **Prioritas:** Must Have | **Estimasi:** 5 Story Points
- **Acceptance Criteria:**
  - **AC-05.1 (Positif):** *Given* `SPRINT-001` berstatus `PLANNED` dengan kapasitas `13` poin dan baru terisi `8` poin, *When* Scrum Master menambahkan tugas `5` poin, *Then* tugas terhubung ke `SPRINT-001` dan beban menjadi `13/13`.
  - **AC-05.2 (Negatif / Edge Case):** *Given* `SPRINT-001` berkapasitas `13` poin dan sudah terisi `10` poin, *When* Scrum Master mencoba menambahkan tugas `5` poin, *Then* sistem menolak dengan `SprintCapacityExceededError` dan tugas tidak berubah.

### US-06 — Menjalankan dan Menyelesaikan Siklus Sprint (`FR-06`)
> **As a** Scrum Master,  
> **I want to** memulai *sprint* yang telah direncanakan dan menutupnya di akhir periode dengan mengembalikan tugas belum selesai ke backlog,  
> **So that** fokus tim terjaga pada satu *sprint* aktif dan sisa pekerjaan tidak hilang.

- **Prioritas:** Must Have | **Estimasi:** 5 Story Points
- **Acceptance Criteria:**
  - **AC-06.1 (Positif):** *Given* belum ada sprint aktif dan `SPRINT-001` memiliki minimal 1 tugas, *When* Scrum Master memanggil `start_sprint`, *Then* status berubah menjadi `ACTIVE`; dan saat `complete_sprint` dipanggil, status menjadi `COMPLETED` sementara tugas yang belum `DONE` dilepas ke backlog (`sprint_id = None`).
  - **AC-06.2 (Negatif / Edge Case):** *Given* `SPRINT-001` sedang `ACTIVE`, *When* Scrum Master mencoba memulai `SPRINT-002`, *Then* sistem menolak dengan `InvalidStateTransitionError`.

### US-07 — Menghasilkan & Mengekspor Laporan Progres Sprint (`FR-07`)
> **As a** Product Owner,  
> **I want to** menghasilkan laporan metrik *sprint* dan mengekspornya ke format Markdown, JSON, atau CSV,  
> **So that** laporan progres dapat langsung dibagikan di dokumentasi tim atau dianalisis lebih lanjut.

- **Prioritas:** Should Have | **Estimasi:** 3 Story Points
- **Acceptance Criteria:**
  - **AC-07.1 (Positif):** *Given* `SPRINT-001` berisi 2 tugas `DONE` (8 poin) dan 1 tugas `IN_PROGRESS` (2 poin), *When* laporan dibuat dan diekspor dengan `MarkdownReportExporter`, `JsonReportExporter`, atau `CsvReportExporter`, *Then* laporan menampilkan `completion_rate = 80.0%` (`8/10` poin) sesuai format masing-masing tanpa error.
  - **AC-07.2 (Negatif / Edge Case):** *Given* ID sprint tidak ditemukan di repositori, *When* laporan diminta, *Then* sistem melempar `EntityNotFoundError`.

---

## 6. Requirement Traceability Matrix (RTM)

| ID Kebutuhan | User Story | Modul & Kelas Utama (SOLID) | File Pengujian Otomatis |
| :--- | :--- | :--- | :--- |
| `FR-01` | `US-01` | `domain/models.py` (`Task`), `services/task_service.py` (`TaskService.create_task`) | `tests/unit/test_domain_models.py`, `tests/unit/test_task_service.py` |
| `FR-02` | `US-02` | `domain/models.py` (`Task.assign`), `services/task_service.py` (`TaskService.assign_task`) | `tests/unit/test_domain_models.py`, `tests/unit/test_task_service.py` |
| `FR-03` | `US-03` | `domain/models.py` (`Task.transition_to`), `services/task_service.py` (`TaskService.transition_task`) | `tests/unit/test_domain_models.py`, `tests/unit/test_task_service.py` |
| `FR-04` | `US-04` | `interfaces/filter_strategy.py`, `strategies/task_filters.py`, `TaskService.filter_tasks` | `tests/unit/test_task_filters.py`, `tests/unit/test_task_service.py` |
| `FR-05` | `US-05` | `domain/models.py` (`Sprint`), `services/sprint_service.py` (`add_task_to_sprint`, `remove_task_from_sprint`) | `tests/unit/test_sprint_service.py` |
| `FR-06` | `US-06` | `services/sprint_service.py` (`start_sprint`, `complete_sprint`) | `tests/unit/test_sprint_service.py` |
| `FR-07` | `US-07` | `services/report_service.py` (`ReportService`), `exporters/*.py` (`Markdown/JSON/CSV`) | `tests/unit/test_report_service.py`, `tests/unit/test_exporters_lsp.py` |
| `FR-08` | `US-01..07` | `infrastructure/notifiers.py`, `infrastructure/json_repositories.py`, `cli/main.py` | `tests/unit/test_notifiers.py`, `tests/unit/test_repositories_lsp.py`, `tests/integration/test_cli_workflow.py` |
| `NFR-01..05` | Semua US | Seluruh paket `src/task_tracker/`, `pyproject.toml`, `.github/workflows/ci.yml` | Seluruh suite `pytest` + `ruff` di GitHub Actions CI |
