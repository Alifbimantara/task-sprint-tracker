# Panduan Kontribusi & Alur Git (GitHub Flow)

Repositori ini mengikuti **GitHub Flow** dan standar **Conventional Commits** untuk menjaga riwayat Git tetap bersih, mudah ditelusuri, dan terlindungi oleh pipeline CI otomatis.

## 1. Konvensi Penamaan Branch

Jangan melakukan commit langsung ke branch `main` untuk fitur atau perbaikan. Buat branch baru dari `main`:

- `feat/<nama-fitur>` — penambahan fungsionalitas baru (contoh: `feat/core-domain-and-repositories`)
- `fix/<nama-perbaikan>` — perbaikan bug
- `docs/<topik-dokumen>` — pembaruan dokumentasi kebutuhan, arsitektur, atau panduan
- `refactor/<area>` — penyempurnaan struktur kode tanpa mengubah perilaku eksternal
- `test/<cakupan-uji>` — penambahan atau penyempurnaan unit/integration test
- `chore/<tugas>` — konfigurasi tooling, dependensi, atau CI

## 2. Format Pesan Commit (Conventional Commits)

Gunakan format: `<type>(<scope>): <ringkasan singkat imperatif>`

Contoh:
- `docs(requirements): add functional requirements, user stories, and RTM`
- `feat(domain): implement Task and Sprint models with state transitions`
- `test(repositories): add LSP contract tests for memory and JSON stores`
- `ci(github): configure automated pytest and ruff workflow`

## 3. Alur Pull Request

1. Pastikan seluruh pengujian dan linter lulus secara lokal:
   ```bash
   ruff check src tests
   ruff format --check src tests
   pytest --cov=src/task_tracker --cov-fail-under=90
   ```
2. Push branch fitur ke remote origin.
3. Buka **Pull Request** ke `main` dengan mengisi template PR secara lengkap (ringkasan, rujukan User Story / FR, checklist SOLID, dan hasil pengujian).
4. Pastikan seluruh status check di **GitHub Actions CI** berstatus hijau (*passed*).
5. Lakukan code review dan merge ke `main` menggunakan **Merge commit** agar jejak branch tetap terdokumentasi di riwayat Git.
