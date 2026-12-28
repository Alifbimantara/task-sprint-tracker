# Task & Sprint Tracker

[![CI Pipeline](https://github.com/Alifbimantara/task-sprint-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/Alifbimantara/task-sprint-tracker/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Architecture: SOLID](https://img.shields.io/badge/design-SOLID-brightgreen)
![Coverage >= 90%](https://img.shields.io/badge/coverage-%3E%3D90%25-success)

**Task & Sprint Tracker** adalah proyek mini Rekayasa Perangkat Lunak (RPL) berbasis Python yang menerapkan seluruh siklus praktik rekayasa perangkat lunak modern pada satu aplikasi manajemen tugas dan *sprint*:

1. **Kebutuhan & User Story** — Spesifikasi Kebutuhan Fungsional (`FR-01`–`FR-08`), Non-Fungsional (`NFR-01`–`NFR-05`), *User Stories* (`US-01`–`US-07`), *Acceptance Criteria* (*Given-When-Then*), dan *Requirement Traceability Matrix (RTM)*.
2. **Desain Arsitektur SOLID** — Pemisahan berlapis (*Clean Architecture*) yang menerapkan **SRP, OCP, LSP, ISP, dan DIP** secara konkret dan terverifikasi.
3. **Alur Git & Pull Request** — Menggunakan **GitHub Flow**, **Conventional Commits**, template PR, dan penggabungan fitur bertahap (`PR #1` s.d. `PR #4`).
4. **Unit & Integration Testing + CI Otomatis** — Pengujian deterministik menggunakan `pytest` dengan *coverage gate* ≥ 90% serta pemeriksaan statis `ruff` yang berjalan otomatis di **GitHub Actions CI** (Python 3.11, 3.12, dan 3.13).

---

## Peta Dokumentasi Rekayasa Perangkat Lunak

| Dokumen | Isi Utama |
| :--- | :--- |
| [01 — Kebutuhan & User Stories](docs/01-requirements-and-user-stories.md) | Problem Statement, Stakeholder, Scope, `FR-01`–`FR-08`, `NFR-01`–`NFR-05`, `US-01`–`US-07`, *Given-When-Then*, dan **RTM**. |
| [02 — Desain Arsitektur & SOLID](docs/02-architecture-and-solid.md) | Diagram Arsitektur, Class Diagram, State Machine, bukti penerapan kelima prinsip **SOLID**, dan *Lightweight ADR*. |
| [03 — Alur Git, PR & CI Pipeline](docs/03-git-workflow-and-ci.md) | Strategi *branching* GitHub Flow, urutan Pull Request, dan gerbang kualitas GitHub Actions CI. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Konvensi nama *branch*, *Conventional Commits*, dan daftar periksa *code review*. |

---

## Ringkasan Penerapan Prinsip SOLID

| Prinsip | Implementasi Nyata di Kode Sumber | Verifikasi Pengujian |
| :--- | :--- | :--- |
| **S — Single Responsibility** | `domain/models.py` menjaga *invariant* entitas; `TaskService`, `SprintService`, dan `ReportService` memisahkan tanggung jawab CRUD tugas, siklus sprint, dan analitik; `cli/main.py` hanya menangani I/O terminal. | `test_domain_models.py`, `test_task_service.py`, `test_sprint_service.py` |
| **O — Open/Closed** | Filter tugas memakai *Specification Pattern* (`TaskFilter`: `StatusFilter`, `PriorityFilter`, `AssigneeFilter`, `OverdueFilter`, `AndFilter`/`OrFilter`/`NotFilter`); ekspor laporan memakai `ReportExporter` (`Markdown`, `JSON`, `CSV`). | `test_task_filters.py` (termasuk ekstensi `MinStoryPointsFilter`), `test_exporters_lsp.py` |
| **L — Liskov Substitution** | `InMemory*Repository` ↔ `JsonFile*Repository`, seluruh `ReportExporter`, dan seluruh `NotificationChannel` dapat saling menggantikan secara identik tanpa efek samping. | `test_repositories_lsp.py`, `test_exporters_lsp.py`, `test_notifiers.py` |
| **I — Interface Segregation** | Protokol dipecah kecil di `interfaces/`: `TaskReader` vs `TaskWriter`, `SprintReader` vs `SprintWriter`, `Clock`, `IdGenerator`. `ReportService` hanya bergantung pada antarmuka *read-only* (`SprintReader`, `TaskReader`). | `test_report_service.py` |
| **D — Dependency Inversion** | Seluruh *service* hanya bergantung pada abstraksi di `interfaces/` melalui *Constructor Dependency Injection*, dirakit terpusat di `bootstrap.py` (*Composition Root*). | `conftest.py`, `test_report_service.py` |

---

## Struktur Direktori

```text
task-sprint-tracker/
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md     # Checklist standar untuk setiap Pull Request
│   └── workflows/ci.yml             # Pipeline GitHub Actions (Ruff + Pytest Matrix + Coverage)
├── docs/
│   ├── 01-requirements-and-user-stories.md
│   ├── 02-architecture-and-solid.md
│   └── 03-git-workflow-and-ci.md
├── src/task_tracker/
│   ├── bootstrap.py                 # Composition Root (DIP)
│   ├── domain/                      # Entities, Enums, Events, Exceptions (SRP)
│   ├── interfaces/                  # Segregated Protocols & ABCs (ISP, OCP, DIP)
│   ├── infrastructure/              # In-Memory & Atomic JSON Repos, Clocks, Notifiers (LSP)
│   ├── strategies/                  # Composable TaskFilter Specifications (OCP)
│   ├── exporters/                   # Markdown, JSON, CSV Exporters (OCP, LSP)
│   ├── services/                    # TaskService, SprintService, ReportService (SRP, DIP)
│   └── cli/                         # Thin CLI Adapter (SRP)
├── tests/
│   ├── conftest.py                  # Deterministic test doubles (FixedClock, Spy Notifier)
│   ├── unit/                        # Unit & LSP/OCP Contract Tests
│   └── integration/                 # End-to-End CLI & JSON Persistence Tests
├── CONTRIBUTING.md
├── pyproject.toml
└── requirements-dev.txt
```

---

## Instalasi & Menjalankan Aplikasi (CLI)

Pastikan **Python 3.11+** telah terpasang.

```bash
# 1. Buat virtual environment & aktifkan
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

# 2. Instal dependensi pengembangan & paket aplikasi (editable)
pip install -r requirements-dev.txt
pip install --no-deps -e .
```

### Contoh Alur Kerja CLI

```bash
# Buat tugas baru di backlog
python -m task_tracker task add "Rancang antarmuka SOLID" --priority high --points 5 --assignee Alif
python -m task_tracker task add "Tulis unit test layanan" --priority critical --points 3 --due 2026-12-30

# Buat sprint dengan kapasitas 10 story points dan masukkan tugas
python -m task_tracker sprint create "Sprint 1" --capacity 10 --goal "Rilis v1.0"
python -m task_tracker sprint add-task SPRINT-001 TASK-001
python -m task_tracker sprint add-task SPRINT-001 TASK-002

# Mulai sprint dan jalankan transisi status tugas yang valid
python -m task_tracker sprint start SPRINT-001
python -m task_tracker task move TASK-001 in_progress
python -m task_tracker task move TASK-001 in_review
python -m task_tracker task move TASK-001 done

# Saring tugas berdasarkan penanggung jawab atau keterlambatan
python -m task_tracker task list --assignee Alif

# Ekspor laporan progres sprint (markdown | json | csv)
python -m task_tracker sprint report SPRINT-001 --format markdown
python -m task_tracker sprint report SPRINT-001 --format json
python -m task_tracker sprint report SPRINT-001 --format csv

# Selesaikan sprint (tugas belum DONE otomatis carryover ke backlog) & cek velocity
python -m task_tracker sprint complete SPRINT-001
python -m task_tracker velocity
```

---

## Pengujian Otomatis & Pemeriksaan Kualitas

Jalankan perintah yang sama persis dengan gerbang kualitas di **GitHub Actions CI**:

```bash
# Pemeriksaan linting & format kode (Ruff)
ruff check src tests
ruff format --check src tests

# Menjalankan seluruh unit test & integration test dengan syarat coverage >= 90%
pytest --cov=src/task_tracker --cov-report=term-missing --cov-fail-under=90
```

Pipeline CI di [`.github/workflows/ci.yml`](.github/workflows/ci.yml) akan mengeksekusi langkah di atas secara otomatis setiap kali ada `push` atau `pull_request` ke branch `main`.
