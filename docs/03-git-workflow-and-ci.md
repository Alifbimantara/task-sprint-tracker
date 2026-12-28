# Panduan Alur Git, Pull Request & Pipeline CI

Dokumen ini menjelaskan standar manajemen kode sumber (*Software Configuration Management*) dan integrasi berkelanjutan (*Continuous Integration*) yang diterapkan pada proyek **Task & Sprint Tracker**.

---

## 1. Strategi Branching (GitHub Flow)

Branch `main` dijaga agar selalu dalam kondisi stabil, bersih, dan lulus seluruh pengujian otomatis. Pengembangan dilakukan melalui branch terpisah yang mencerminkan tahapan rekayasa perangkat lunak secara logis:

```mermaid
gitGraph
    commit id: "chore: init config & CI" tag: "v0.1.0-base"
    branch docs/requirements-and-solid-design
    checkout docs/requirements-and-solid-design
    commit id: "docs: requirements & user stories"
    commit id: "docs: SOLID architecture design"
    commit id: "docs: Git & CI workflow guide"
    checkout main
    merge docs/requirements-and-solid-design id: "PR #1: Requirements & Architecture"
    branch feat/core-domain-and-repositories
    checkout feat/core-domain-and-repositories
    commit id: "feat(domain): models, enums & exceptions"
    commit id: "feat(interfaces): segregated SOLID protocols"
    commit id: "feat(infra): memory/JSON repos, clock & notifiers"
    commit id: "test(core): domain & LSP repository contract tests"
    checkout main
    merge feat/core-domain-and-repositories id: "PR #2: Core Domain & Infrastructure"
    branch feat/services-filters-exporters
    checkout feat/services-filters-exporters
    commit id: "feat(strategies): composable OCP task filters"
    commit id: "feat(exporters): Markdown, JSON & CSV exporters"
    commit id: "feat(services): Task, Sprint & Report services"
    commit id: "test(services): service, filter & exporter tests"
    checkout main
    merge feat/services-filters-exporters id: "PR #3: Application Services & SOLID Extensions"
    branch feat/cli-and-final-docs
    checkout feat/cli-and-final-docs
    commit id: "feat(cli): end-to-end CLI adapter"
    commit id: "test(integration): CLI workflow tests"
    commit id: "docs(readme): complete README & usage guide"
    checkout main
    merge feat/cli-and-final-docs id: "PR #4: CLI Interface & Final Documentation" tag: "v1.0.0"
```

---

## 2. Daftar Pull Request Bertahap

| PR | Branch Sumber | Target | Cakupan Utama | Status Check Wajib |
| :--- | :--- | :--- | :--- | :--- |
| **PR #1** | `docs/requirements-and-solid-design` | `main` | Spesifikasi kebutuhan (`FR`/`NFR`), User Stories + Acceptance Criteria, RTM, Desain Arsitektur SOLID, Panduan Git/CI. | `Lint & Format (Ruff)` + `Tests (3.11, 3.12, 3.13)` |
| **PR #2** | `feat/core-domain-and-repositories` | `main` | Domain models & state machine, antarmuka tersegregasi (ISP), repositori In-Memory & JSON File (LSP), notifiers, dan kontrak unit test. | `Lint & Format (Ruff)` + `Tests (>=90% cov)` |
| **PR #3** | `feat/services-filters-exporters` | `main` | `TaskService`, `SprintService`, `ReportService` (SRP & DIP), filter komposabel (OCP), report exporters (OCP & LSP), bootstrap container, dan unit tests. | `Lint & Format (Ruff)` + `Tests (>=90% cov)` |
| **PR #4** | `feat/cli-and-final-docs` | `main` | Antarmuka CLI (`task-tracker`), integration test end-to-end, dan dokumentasi `README.md` final. | `Lint & Format (Ruff)` + `Tests (>=90% cov)` |

---

## 3. Pipeline Continuous Integration (GitHub Actions)

Pipeline CI didefinisikan di [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) dan berjalan otomatis pada setiap `push` maupun `pull_request` ke `main`.

```mermaid
flowchart LR
    Trigger["Push / Pull Request to main"] --> Lint["Job 1: Lint & Format (Ruff)"]
    Lint --> Test311["Job 2a: Pytest + Coverage >=90% (Python 3.11)"]
    Lint --> Test312["Job 2b: Pytest + Coverage >=90% (Python 3.12) + XML Artifact"]
    Lint --> Test313["Job 2c: Pytest + Coverage >=90% (Python 3.13)"]
```

### Kualitas Gerbang (*Quality Gates*) CI

1. **Static Analysis (`ruff check src tests`)**: Memeriksa potensi bug (`B`), kebersihan impor (`I`), konvensi penamaan PEP 8 (`N`), dan penyederhanaan kode (`SIM`).
2. **Code Formatting (`ruff format --check src tests`)**: Menjamin seluruh kontribusi memiliki format kode seragam.
3. **Multi-Version Test Matrix**: Menjalankan seluruh *unit test* dan *integration test* pada Python 3.11, 3.12, dan 3.13.
4. **Coverage Gate (`--cov-fail-under=90`)**: Pipeline otomatis gagal apabila cakupan kode turun di bawah 90%.
5. **Artifact Coverage**: Menyimpan berkas `coverage.xml` sebagai bukti terukur pada hasil run CI.
