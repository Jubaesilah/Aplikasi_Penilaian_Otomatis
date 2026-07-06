# Desain ERD dan Mockup Sistem Penilaian Otomatis OCR SLB

Berdasarkan dokumen skripsi yang diberikan, berikut adalah rancangan *Entity Relationship Diagram* (ERD) dan *Wireframe/Mockup* antarmuka sistem.

## 1. Entity Relationship Diagram (ERD)

ERD di bawah ini memodelkan struktur basis data yang dibutuhkan oleh sistem penilaian otomatis menggunakan metode Convolutional Neural Network (CNN) untuk Optical Character Recognition (OCR).

```mermaid
erDiagram
    USER {
        int user_id PK
        string full_name
        string username
        string password
    }
    
    STUDENT {
        int student_id PK
        string nis
        string student_name
        string grade
    }
    
    EXAM {
        int exam_id PK
        string subject
        string grade
        int total_questions
        date exam_date
        int question_number
        string question_type
        string correct_answer
    }
    
    ASSESSMENT {
        int assessment_id PK
        int student_id FK
        int exam_id FK
        int user_id FK
        date assessment_date
        int total_correct
        int total_incorrect
        float final_score
        string answer_image_path
    }
    
    ASSESSMENT_DETAIL {
        int detail_id PK
        int assessment_id FK
        int question_number
        string ocr_answer
        boolean is_correct
    }

    USER ||--o{ ASSESSMENT : "evaluates"
    STUDENT ||--o{ ASSESSMENT : "receives"
    EXAM ||--o{ ASSESSMENT : "is_basis_for"
    ASSESSMENT ||--o{ ASSESSMENT_DETAIL : "consists_of"
```

## 2. Mockup Antarmuka (Wireframe)

Berikut adalah representasi tekstual (wireframe) dari tampilan antarmuka aplikasi, disusun selaras dengan rancangan *mockup* pada dokumen skripsi.

### A. Halaman Login
Halaman pertama kali saat guru membuka aplikasi untuk proses autentikasi.
```text
+---------------------------------------------------------+
|                                                         |
|                  SISTEM PENILAIAN OCR                   |
|                                                         |
|   +-------------------------------------------------+   |
|   |                 SELAMAT DATANG                  |   |
|   |                                                 |   |
|   |  Username / Email                               |   |
|   |  [___________________________________________]  |   |
|   |                                                 |   |
|   |  Password                                       |   |
|   |  [****************___________________________]  |   |
|   |                                                 |   |
|   |  [                   LOGIN                   ]  |   |
|   |                                                 |   |
|   |          Belum Punya Akun? Daftar Disini        |   |
|   +-------------------------------------------------+   |
|                                                         |
+---------------------------------------------------------+
```

### B. Halaman Dashboard
Halaman utama setelah guru berhasil masuk ke sistem. Menampilkan statistik dan proses yang sedang berjalan.
```text
+----------------+----------------------------------------------------+
|                |  Statistik                                         |
| [ Dashboard ]  |  [ 5 Siswa ] [ 25 Ujian ] [ 340 Nilai ] [ 96.8% ]  |
| [ Kelola Siswa]|                                                    |
| [ Kelola Kunci]|  Penilaian Terbaru                                 |
| [ Penilaian  ] |  +-------------+--------------+-------+---------+  |
| [ Laporan    ] |  | Nama Siswa  | Mata Pelajaran | Nilai | Status  |  |
|                |  +-------------+--------------+-------+---------+  |
|      (J)       |  | Ahmad       | Matematika   | 85    | Selesai |  |
|    Jhon Doe    |  | Budi        | IPA          | 90    | Selesai |  |
| jhondoe@gmail  |  | Citra       | B. Indonesia | 78    | Diproses|  |
| [ Logout ]     |  +-------------+--------------+-------+---------+  |
+----------------+----------------------------------------------------+
```

### C. Halaman Kelola Siswa
Halaman untuk manajemen data siswa SLB.
```text
+----------------+----------------------------------------------------+
|                |  KELOLA SISWA                                      |
| [ Dashboard ]  |                                                    |
| [>Kelola Siswa]|  [ Cari Siswa ___________________ ]  [+ Tambah]    |
| [ Kelola Kunci]|                                                    |
| [ Penilaian  ] |  +----+--------------+-------+-------+---------+   |
| [ Laporan    ] |  | No | Nama Siswa   | NIS   | Kelas | Aksi    |   |
|                |  +----+--------------+-------+-------+---------+   |
|      (J)       |  | 1  | Ahmad Fauzi  | 23001 | VII A | [E] [D] |   |
|    Jhon Doe    |  | 2  | Budi Santoso | 23002 | VII A | [E] [D] |   |
| jhondoe@gmail  |  | 3  | Citra Lestari| 23003 | VII B | [E] [D] |   |
| [ Logout ]     |  +----+--------------+-------+-------+---------+   |
+----------------+----------------------------------------------------+
```

### D. Halaman Kelola Kunci Jawaban (Daftar Ujian)
Halaman utama menu ini menampilkan daftar ujian atau mata pelajaran yang sudah didaftarkan.
```text
+----------------+----------------------------------------------------+
|                |  Daftar Ujian (Kelola Kunci Jawaban)               |
| [ Dashboard ]  |                                                    |
| [ Kelola Siswa]|  [ Cari Mata Pelajaran ________ ]  [+ Tambah Ujian]|
| [>Kelola Kunci]|                                                    |
| [ Penilaian  ] |  +----+---------------+-------+------+----------+-------+ |
|                |  | No | Mata Pelajaran| Kelas | Soal | Tanggal  | Aksi  | |
|      (J)       |  +----+---------------+-------+------+----------+-------+ |
|    Jhon Doe    |  | 1  | Matematika    | VII A | 20   | 10/06/26 | [D][E]| |
| jhondoe@gmail  |  | 2  | IPA           | VII B | 25   | 11/06/26 | [D][E]| |
| [ Logout ]     |  +----+---------------+-------+------+----------+-------+ |
|                |  *Keterangan Aksi: [D] = Detail Kunci, [E] = Edit, dsb.   |
+----------------+----------------------------------------------------+
```

### D1. Halaman Detail Kunci Jawaban
Halaman ini terbuka ketika pengguna menekan tombol "Detail" pada ujian tertentu. Di sinilah daftar kunci jawaban pilihan ganda dan esai ditampilkan.
```text
+----------------+----------------------------------------------------+
|                |  KUNCI JAWABAN: Matematika (VII A)                 |
| [ Dashboard ]  |                                                    |
| [ Kelola Siswa]|  +----+------------+---------+                     |
| [>Kelola Kunci]|  | No | Jenis Soal | Jawaban |                     |
| [ Penilaian  ] |  +----+------------+---------+                     |
|                |  | 1  | Pilihan G. | A       |                     |
|      (J)       |  | 2  | Pilihan G. | B       |                     |
|    Jhon Doe    |  | 3  | Esai       | [Teks]  |                     |
| jhondoe@gmail  |  +----+------------+---------+                     |
| [ Logout ]     |                                                    |
|                |  [< Kembali ]               [+ Tambah Kunci Jawaban] |
+----------------+----------------------------------------------------+
```

### D2. Modal / Halaman Input Kunci Jawaban
Tampilan form (modal) ketika pendidik memilih untuk menambahkan kunci jawaban (pilihan ganda atau esai) secara manual ke dalam sistem.
```text
+--------------------------------------------------------------------+
|                      INPUT KUNCI JAWABAN BARU                      |
|--------------------------------------------------------------------|
|                                                                    |
|  Nomor Soal    : [ 1 ]                                             |
|  Jenis Soal    : [ Pilihan Ganda v ] (Bisa diganti ke Esai)        |
|                                                                    |
|  Kunci Jawaban : (Jika Pilihan Ganda, pilih yang benar)            |
|                  ( ) A   (*) B   ( ) C   ( ) D                     |
|                                                                    |
|                : (Jika Esai, masukkan teks kunci di bawah ini)     |
|                  [______________________________________________]  |
|                  [______________________________________________]  |
|                                                                    |
|--------------------------------------------------------------------|
|                                       [ Batal ]  [ Simpan Jawaban ]|
+--------------------------------------------------------------------+
```

### E. Halaman Penilaian Jawaban (Hasil OCR)
Halaman yang menyajikan hasil setelah gambar di-scan dan diproses oleh model CNN.
```text
+----------------+----------------------------------------------------+
|                |  HASIL PENILAIAN OTOMATIS                          |
| [ Dashboard ]  |                                                    |
| [ Kelola Siswa]|  Siswa  : Andi Saputra (2021001)                   |
| [ Kelola Kunci]|  Ujian  : Ujian Mid Semester A (Matematika)        |
| [>Penilaian  ] |  Tanggal: 12 Juni 2026                             |
| [ Laporan    ] |                                                    |
|                |  SKOR:                                             |
|      (J)       |  +----------------+---------------+-------------+  |
|    Jhon Doe    |  |  20 BENAR      |   5 SALAH     |  80% NILAI  |  |
| jhondoe@gmail  |  +----------------+---------------+-------------+  |
| [ Logout ]     |                                                    |
|                |  DETAIL JAWABAN & SOAL:                              |
|                |  +----+------------+-------------+---------------+---------+ |
|                |  | No | Jenis Soal | Jawaban OCR | Kunci Jawaban | Hasil   | |
|                |  +----+------------+-------------+---------------+---------+ |
|                |  | 1  | Pilihan G. |      A      |       A       |   (V)   | |
|                |  | 2  | Pilihan G. |      C      |       C       |   (V)   | |
|                |  | 3  | Esai       |   [Teks]    |     [Teks]    |   (-)   | |
|                |  +----+------------+-------------+---------------+---------+ |
|                |                                                      |
|                |  [ Simpan Hasil ]    [ Ulangi Proses ]               |
+----------------+----------------------------------------------------+
```

### F. Halaman Laporan / Filter Laporan
Halaman rekapitulasi nilai untuk kebutuhan laporan evaluasi akademik.
```text
+----------------+----------------------------------------------------+
|                |  LAPORAN HASIL UJIAN                               |
| [ Dashboard ]  |                                                    |
| [ Kelola Siswa]|  Filter Laporan:                                   |
| [ Kelola Kunci]|  [ Pilih Ujian v ]  [ Pilih Kelas v ] [Tampilkan]  |
| [ Penilaian  ] |                                                    |
| [>Laporan    ] |  REKAP NILAI:                                      |
|                |  +----+--------------+-------+----+------+-------+ |
|      (J)       |  | No | Nama Siswa   | NIS   | PG | Esai | Akhir | |
|    Jhon Doe    |  +----+--------------+-------+----+------+-------+ |
| jhondoe@gmail  |  | 1  | Andi Saputra | 21001 | 80 | 18   |  98   | |
| [ Logout ]     |  | 2  | Budi Santoso | 21002 | 75 | 20   |  95   | |
|                |  +----+--------------+-------+----+------+-------+ |
|                |                                                    |
|                |  [ Export PDF ]    [ Export Excel ]                |
+----------------+----------------------------------------------------+
```
