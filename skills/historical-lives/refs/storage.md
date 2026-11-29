# Menjalankan satu kehidupan

Gunakan Python 3.10+ pada filesystem Linux dengan flock. Jalankan perintah berikut melalui python /path/aktual/save_engine.py. DIR adalah direktori kampanye yang dapat ditulis di luar paket; berkas masukan adalah JSON UTF-8. Semua respons CLI berupa JSON. Kegagalan memberi exit code nonzero.

## Setup

Tulis fondasi dunia ke CANON sumber dan simpan state awal, misalnya:

```json
{"campaign_id":"hl-unik","revision":0,"date":"1964-01-01T09:00:00","status":"active","player_id":"p","characters":{"p":{"name":"Nina","born":"1940-05-06","died":null}},"established":{},"developments":{},"arcs":{},"commitments":{},"opportunities":{},"knowledge":{},"preferences":{},"focus":{"people":[]},"presentation":{"location":"Stasiun","scene":"Kereta terakhir baru saja berangkat."},"decision":{"id":"peron","options":[{"id":"pulang","action":"Berjalan pulang."}]}}
```

init DIR CANON STATE membuat save baru, menghasilkan seed internal, dan mengunci canon. Tanggal memakai kalender Gregorian tahun 0001–9999. Tiga file backup adalah CANON.md, EVENTS.jsonl (jurnal otoritatif), dan STATE.json (cache). Hash chain mendeteksi kerusakan data. Pemilik backup dapat membaca rahasia serta memulihkan versi lama. Penyimpanan lokal bergantung pada umur runtime.

## Baca dan selesaikan tindakan

1. context DIR [--person ID] [--until YYYY-MM-DD] memuat protagonis, tokoh dan catatan dalam focus, adegan, preferensi, dan tenggat yang jatuh tempo. Field due pada perkembangan, komitmen dan kesempatan memakai YYYY-MM-DD. Daftar focus dapat memuat people, established, developments, arcs, commitments, opportunities. Jagalah daftar ini tetap relevan. Saat memulihkan kampanye lama gunakan load sekali untuk mengenali canon dan memilih focus. history DIR --query TEKS --limit 8 adalah pencarian riwayat privat GM.
2. Gunakan select DIR REV DECISION LETTER untuk mengikat pilihan huruf ke revisi yang dilihat. Tombol memberi intent identik. Untuk bentuk bebas: {"campaign_id":"hl-unik","revision":0,"action_id":"pesan-17","action":"Menunggu petugas."}. Pakai kembali identitas asli pada retry. begin DIR INTENT --context memvalidasi aksi dan, jika siap, mengembalikan context privat GM dalam satu pemeriksaan jurnal. Filter --person dan --until berlaku seperti pada context. Untuk validasi saja gunakan begin DIR INTENT. Jika already_committed, pakai scene yang dikembalikan. Jika ready, baru tentukan resolusi.
3. Jika perlu nasib gunakan roll DIR REV EVENT_ID PLAN INTENT. Satu revisi dapat memiliki beberapa undian untuk aksi yang sama. context menampilkan pemilik dan hasil saat terputus. Pada save v1.0 dengan undian tertunda tanpa pemilik, cocokkan dahulu aksi asalnya dengan percakapan atau konfirmasi pemain. Jalankan adopt DIR INTENT sekali, lanjutkan hasil lama. Jika aksi asal belum diketahui, tawarkan arsip dan backup sambil menunggu klarifikasi.
4. finish DIR INTENT CHANGES EVENT menerapkan perubahan di bawah lock. Contoh CHANGES: {"date":"1964-01-01T10:00:00","focus":{"people":["ibu"]},"decision":null}. Sertakan hanya entri map yang berubah; setiap entri yang dikirim menggantikan entri itu secara lengkap. people, world dan documents di dalam knowledge juga menerima entri per ID. focus menggantikan daftar fokus sebelumnya. Tanpa decision baru, keputusan lama ditutup. Contoh EVENT: {"causes":["Kereta telah berangkat"],"outcome":"Petugas menyimpan kunci.","perceived":"Di balik loket, terdengar bunyi kunci. Petugas menurunkan tirainya."}. perceived adalah prosa final yang boleh dilihat pemain. State dan prosa disimpan sebelum ditampilkan. Untuk kematian, simpan tanggal died, status ended, dan decision null.
5. Jika respons hilang, gunakan begin dengan intent asli. finish dengan draft identik juga mengembalikan adegan tersimpan. Jika cache gagal ditulis setelah jurnal tersimpan, transaksi sudah tercatat; gunakan recover. Untuk pemeriksaan dan kompatibilitas tersedia load, check-action dan commit snapshot penuh. Jalur permainan normal memakai begin/finish.

## Arsip dan administrasi

view DIR scene|journal|people|world|documents [--id ID] [--limit N] menghasilkan proyeksi publik. Simpan knowledge.people per ID dengan name, relationship, last_seen, known. knowledge.world memakai title dan text. knowledge.documents memakai title, exterior, dan read boolean. Publikasikan text hanya saat dokumen dibaca. Untuk surat tertutup, letakkan isi rahasia yang perlu dikunci di established serta masukkan ke focus hanya saat diperlukan GM. Jangan masukkan rahasia ke kolom publik.

settings DIR VALUES menerima preferensi teks density, pace, language, themes. Perubahan ini mempertahankan undian, keputusan, waktu dan revisi, termasuk pada save yang sudah berakhir. audit DIR memberi ringkasan tanpa spoiler. recover DIR membangun ulang cache dari jurnal valid. export DIR BACKUP.zip menyimpan backup; import BACKUP.zip NEW_DIR memulihkannya ke direktori baru. Lanjutkan dengan context dan view scene. Backup dapat berisi spoiler. Tidak ada autosave lintas akun atau perangkat.
