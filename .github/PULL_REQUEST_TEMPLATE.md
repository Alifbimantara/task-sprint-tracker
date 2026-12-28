## Ringkasan Perubahan
<!-- Jelaskan secara singkat apa yang diubah dan mengapa perubahan ini diperlukan -->

## Keterlacakan Kebutuhan (Traceability)
- **User Story terkait**: `US-XX`
- **Kebutuhan Fungsional / Non-Fungsional**: `FR-XX`, `NFR-XX`

## Penerapan Prinsip SOLID
- [ ] **SRP**: Setiap kelas/modul hanya memiliki satu tanggung jawab utama
- [ ] **OCP**: Ekstensi fitur dilakukan tanpa memodifikasi kode inti yang sudah stabil
- [ ] **LSP**: Implementasi konkret mematuhi kontrak antarmuka tanpa kejutan perilaku
- [ ] **ISP**: Dependensi hanya menggunakan antarmuka minimal yang dibutuhkan
- [ ] **DIP**: Modul tingkat tinggi bergantung pada abstraksi via dependency injection

## Pengujian & Verifikasi
- [ ] Unit test dan/atau integration test ditambahkan atau diperbarui
- [ ] `ruff check src tests` dan `ruff format --check src tests` lulus tanpa error
- [ ] `pytest --cov=src/task_tracker --cov-fail-under=90` lulus 100%
- [ ] Pipeline GitHub Actions CI berstatus hijau
