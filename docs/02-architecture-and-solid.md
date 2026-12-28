# Desain Arsitektur Perangkat Lunak & Penerapan Prinsip SOLID

Dokumen ini merinci struktur arsitektur **Task & Sprint Tracker** serta menjelaskan secara konkret bagaimana kelima prinsip **SOLID** diterapkan dalam kode sumber.

---

## 1. Gambaran Umum Arsitektur

Aplikasi menerapkan arsitektur berlapis bergaya **Clean / Hexagonal Architecture** dengan arah dependensi mengarah ke dalam (*Dependency Rule*): lapisan bisnis inti (`domain` dan `services`) **tidak pernah** bergantung pada detail teknis seperti berkas JSON, konsol, atau argumen CLI.

```mermaid
flowchart TD
    CLI["CLI Adapter (cli/main.py)"] --> Bootstrap["Composition Root (bootstrap.py)"]
    Bootstrap --> Services["Application Services (TaskService, SprintService, ReportService)"]
    Bootstrap --> Infra["Infrastructure Adapters (JsonRepo, MemoryRepo, Notifiers, Clock, IdGen)"]
    Bootstrap --> Exporters["Report Exporters (Markdown, JSON, CSV)"]

    Services --> Interfaces["Segregated Interfaces / Protocols (interfaces/*)"]
    Services --> Domain["Domain Models, Enums, Exceptions, Events (domain/*)"]
    Services --> Strategies["Filter Strategies (strategies/task_filters.py)"]

    Infra -. implements .-> Interfaces
    Exporters -. implements .-> Interfaces
    Strategies -. implements .-> Interfaces
```

### Pemisahan Direktori Kode Sumber

| Direktori | Tanggung Jawab | Dependensi yang Diizinkan |
| :--- | :--- | :--- |
| `src/task_tracker/domain/` | Entitas (`Task`, `Sprint`, `SprintReport`), enum, event, exception, dan *business invariants*. | Hanya Python standard library. |
| `src/task_tracker/interfaces/` | Kontrak/abstraksi (`Protocol` & `ABC`) yang tersegregasi. | `domain/` dan `typing`/`abc`. |
| `src/task_tracker/strategies/` | Spesifikasi penyaringan tugas yang dapat dikomposisi (Specification Pattern). | `domain/` dan `interfaces/`. |
| `src/task_tracker/exporters/` | Formatter laporan sprint ke berbagai format ekspor. | `domain/` dan `interfaces/`. |
| `src/task_tracker/services/` | Orkestrasi *use case* aplikasi, validasi lintas entitas, dan penerbitan event. | `domain/` dan `interfaces/`. |
| `src/task_tracker/infrastructure/` | Implementasi konkret penyimpanan (In-Memory & JSON File), jam, generator ID, dan notifikasi. | `domain/` dan `interfaces/`. |
| `src/task_tracker/bootstrap.py` | *Composition Root* untuk merakit dependensi konkret ke dalam service. | Semua lapisan di atas. |
| `src/task_tracker/cli/` | Parsing perintah pengguna (`argparse`) dan menampilkan output ke terminal. | `bootstrap.py`, `domain/`, `services/`, `strategies/`, `exporters/`. |

---

## 2. Diagram Kelas & Abstraksi SOLID

```mermaid
classDiagram
    class TaskReader {
        <<protocol>>
        +get_by_id(task_id) Task
        +list_all() list~Task~
        +exists(task_id) bool
    }
    class TaskWriter {
        <<protocol>>
        +save(task) None
        +delete(task_id) None
    }
    class TaskRepository {
        <<protocol>>
    }
    TaskReader <|-- TaskRepository
    TaskWriter <|-- TaskRepository

    class InMemoryTaskRepository
    class JsonFileTaskRepository
    TaskRepository <|.. InMemoryTaskRepository
    TaskRepository <|.. JsonFileTaskRepository

    class TaskFilter {
        <<abstract>>
        +matches(task) bool
    }
    class StatusFilter
    class PriorityFilter
    class AssigneeFilter
    class OverdueFilter
    class AndFilter
    TaskFilter <|-- StatusFilter
    TaskFilter <|-- PriorityFilter
    TaskFilter <|-- AssigneeFilter
    TaskFilter <|-- OverdueFilter
    TaskFilter <|-- AndFilter

    class ReportExporter {
        <<abstract>>
        +format_name() str
        +export(report) str
    }
    class MarkdownReportExporter
    class JsonReportExporter
    class CsvReportExporter
    ReportExporter <|-- MarkdownReportExporter
    ReportExporter <|-- JsonReportExporter
    ReportExporter <|-- CsvReportExporter

    class TaskService {
        -task_repo: TaskRepository
        -id_generator: IdGenerator
        -clock: Clock
        -notifier: NotificationChannel
    }
    class ReportService {
        -sprint_reader: SprintReader
        -task_reader: TaskReader
        -clock: Clock
    }

    TaskService --> TaskRepository
    TaskService --> TaskFilter
    ReportService --> TaskReader
    ReportService --> ReportExporter
```

---

## 3. Penerapan Prinsip SOLID Secara Konkret

### 3.1 Single Responsibility Principle (SRP)
> *Setiap modul atau kelas hanya boleh memiliki satu alasan untuk berubah.*

- **`domain/models.py`**: Hanya menjaga integritas data dan aturan internal entitas (`Task` memvalidasi judul, batas `1–21` story points, dan *state machine* transisi; `Sprint` memvalidasi kapasitas dan siklus hidupnya). Tidak mengandung kode I/O berkas, JSON serialization CLI, maupun logika notifikasi.
- **`services/task_service.py` vs `services/sprint_service.py` vs `services/report_service.py`**: Operasi manajemen tugas, orkestrasi sprint, dan kalkulasi pelaporan dipisah menjadi tiga layanan terfokus. Jika format metrik laporan berubah, `TaskService` dan `SprintService` tidak tersentuh.
- **`cli/main.py`**: Hanya mem-parsing argumen CLI dan mendelegasikan seluruh logika bisnis ke *service*.

### 3.2 Open/Closed Principle (OCP)
> *Entitas perangkat lunak harus terbuka untuk ekstensi, tetapi tertutup untuk modifikasi.*

- **Filter Tugas Berbasis Specification Pattern (`strategies/task_filters.py`)**:
  `TaskService.filter_tasks(task_filter: TaskFilter)` menerima abstraksi `TaskFilter`. Untuk menambahkan kriteria baru (misalnya `HighRiskFilter` atau `StoryPointRangeFilter`), pengembang cukup membuat subclass `TaskFilter` baru dan bahkan menggabungkannya menggunakan `AndFilter`, `OrFilter`, dan `NotFilter` **tanpa mengubah satu baris pun** di `TaskService`.
- **Ekspor Laporan (`exporters/*.py`)**:
  `ReportService.export_sprint_report(sprint_id, exporter: ReportExporter)` mendelegasikan pemformatan ke abstraksi `ReportExporter`. Penambahan format baru (misalnya HTML atau YAML) cukup dengan menambahkan kelas turunan baru tanpa menyentuh `ReportService`.

### 3.3 Liskov Substitution Principle (LSP)
> *Subtipe harus dapat menggantikan tipe dasarnya tanpa merusak kebenaran program.*

- **Repositori (`InMemoryTaskRepository` ↔ `JsonFileTaskRepository` & `InMemorySprintRepository` ↔ `JsonFileSprintRepository`)**:
  Keduanya mematuhi kontrak yang sama persis: `get_by_id` melempar `EntityNotFoundError` jika ID tidak ada, `save` bersifat idempoten (insert/update), `delete` melempar `EntityNotFoundError` jika ID tidak ada, dan objek yang dikembalikan terisolasi dari mutasi liar. Kepatuhan ini diverifikasi otomatis melalui **LSP Contract Test** terparametrisasi di `tests/unit/test_repositories_lsp.py`.
- **Exporters (`MarkdownReportExporter`, `JsonReportExporter`, `CsvReportExporter`)**:
  Seluruhnya menerima `SprintReport` dan selalu mengembalikan string non-kosong yang valid tanpa mengubah isi objek `SprintReport` (*no side effects*), diverifikasi di `tests/unit/test_exporters_lsp.py`.
- **Notifiers (`ConsoleNotifier`, `InMemoryNotifier`, `NullNotifier`, `CompositeNotifier`)**:
  Semuanya dapat dipertukarkan di `TaskService` maupun `SprintService` tanpa menimbulkan pengecualian tak terduga.

### 3.4 Interface Segregation Principle (ISP)
> *Klien tidak boleh dipaksa bergantung pada antarmuka yang tidak digunakannya.*

- Alih-alih satu antarmuka raksasa `StorageManager` untuk semua operasi baca/tulis tugas dan sprint sekaligus, antarmuka dipisah kecil dan spesifik di `interfaces/repositories.py`:
  - `TaskReader` (`get_by_id`, `list_all`, `exists`) & `TaskWriter` (`save`, `delete`) → digabungkan menjadi `TaskRepository(TaskReader, TaskWriter)`.
  - `SprintReader` (`get_by_id`, `list_all`, `get_active_sprint`) & `SprintWriter` (`save`, `delete`) → digabungkan menjadi `SprintRepository(SprintReader, SprintWriter)`.
- **`ReportService` hanya bergantung pada `TaskReader` dan `SprintReader`** — ia secara struktural tidak memerlukan (dan tidak diberikan akses ke) method `save()` atau `delete()`.
- **`Clock`** dan **`IdGenerator`** dipisah menjadi protokol kecil bermetode tunggal (`now()` dan `next_id(prefix)`).

### 3.5 Dependency Inversion Principle (DIP)
> *Modul tingkat tinggi tidak boleh bergantung pada modul tingkat rendah; keduanya harus bergantung pada abstraksi.*

- `TaskService`, `SprintService`, dan `ReportService` hanya mengimpor protokol dari `task_tracker.interfaces`, **bukan** kelas konkret dari `task_tracker.infrastructure`.
- Semua dependensi disuntikkan melalui konstruktor (*Constructor Dependency Injection*).
- Perakitan implementasi konkret dilakukan di satu titik terpusat yaitu `bootstrap.py` (`build_application`), sehingga sangat mudah mengganti JSON storage menjadi SQLite/PostgreSQL di masa depan, atau menukarnya dengan *in-memory doubles* pada unit test.

---

## 4. State Machine Domain

### 4.1 Transisi Status Tugas (`TaskStatus`)

```mermaid
stateDiagram-v2
    [*] --> TODO
    TODO --> IN_PROGRESS
    IN_PROGRESS --> IN_REVIEW
    IN_PROGRESS --> BLOCKED
    IN_PROGRESS --> TODO
    BLOCKED --> IN_PROGRESS
    BLOCKED --> TODO
    IN_REVIEW --> DONE
    IN_REVIEW --> IN_PROGRESS
    DONE --> [*]
```

### 4.2 Transisi Status Sprint (`SprintStatus`)

```mermaid
stateDiagram-v2
    [*] --> PLANNED
    PLANNED --> ACTIVE : start_sprint (no other active sprint, >= 1 task)
    ACTIVE --> COMPLETED : complete_sprint (carryover unfinished tasks)
    COMPLETED --> [*]
```

---

## 5. Ringkasan Keputusan Desain (Lightweight ADR)

| ID | Keputusan | Alasan | Trade-Off |
| :--- | :--- | :--- | :--- |
| **ADR-01** | Menggunakan Python `typing.Protocol` & `ABC` tanpa framework eksternal di runtime. | Nol dependensi eksternal runtime (*zero-dependency core*), portabel di semua lingkungan Python 3.11+, dan tipe kontrak eksplisit. | Fitur ORM otomatis tidak tersedia sehingga serialisasi JSON ditulis eksplisit (namun sangat mudah diaudit). |
| **ADR-02** | Memisahkan `Clock` dan `IdGenerator` sebagai abstraksi yang disuntikkan. | Memungkinkan pengujian *overdue* dan penomoran ID 100% deterministik tanpa `time.sleep` atau *monkey-patching* `datetime`. | Menambah sedikit parameter di konstruktor service (diatasi oleh *Composition Root* di `bootstrap.py`). |
| **ADR-03** | Menggunakan penulisan berkas atomik (`tempfile` + `os.replace`) pada `JsonFile*Repository`. | Mencegah korupsi data JSON bila proses CLI berhenti mendadak saat menulis. | Sedikit *overhead* I/O per penyimpanan, tetapi sangat dapat diabaikan untuk skala aplikasi tim kecil. |
