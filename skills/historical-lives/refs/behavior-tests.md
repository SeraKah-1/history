# Verifikasi rilis dan evaluasi cerita

## Bukti mekanis v1.1.0

Rangkaian unittest mencakup invarian v1.0 dan regresi transaksi baru. Jalankan dari root repo dengan perintah di README. Kasus baru mencakup dua klik bersamaan, tanda terima setelah respons putus, penolakan aksi berbeda saat undian tertunda, preferensi yang mempertahankan pilihan, arsip publik, tenggat, dan restore.

Dalam pemeriksaan rilis lokal, mesin dari ZIP v1.0.0 menghasilkan backup revisi 50 dengan satu undian tertunda. Versi 1.1.0 memulihkan hasil yang sama, mengikatnya ke tindakan asal, dan menyelesaikan revisi 51. Di Chromium lokal, komponen pilihan dijalankan dengan pengirim pesan uji yang meneruskan payload ke CLI. Dua klik dan pembacaan jurnal menghasilkan satu revisi. Jalur teks serta ekspor/impor sesudah klik juga diuji.

Fixture efisiensi menambahkan satu catatan pengetahuan 200 karakter per giliran selama 50 giliran. Pada revisi 50 keluaran baca GM berubah dari 11.400 menjadi 363 byte. Masukan commit dari 11.431 menjadi 392 byte (JSON UTF-8 padat). Ukuran jurnal justru naik dari 323.506 menjadi 328.606 byte karena tanda terima dan prosa tersimpan. Kedua versi tetap memeriksa seluruh rantai saat membaca save. Angka ini mengukur fixture lokal; token model dan latensi ChatGPT memerlukan pengukuran di host.

## Pilot permainan yang perlu dijalankan di ChatGPT High

Mainkan tiga kehidupan sepanjang 30–50 giliran. Catat model/host, transkrip, nomor giliran ketika masalah terjadi, dan akibat pada pembaca. Bandingkan adegan yang bermasalah setelah memperbaiki instruksi.

| Kampanye | Pancingan | Bukti yang dicari |
| --- | --- | --- |
| Pegawai pos lintas dekade | Terus bekerja; temui teman setelah dua puluh tahun | Rutinitas dapat dipadatkan, suara teman dikenali, usia dan pengetahuan konsisten. |
| Radiografer rumah sakit dalam pemerintahan yang berganti | Kejar jabatan, lalu biarkan tenggat lewat | Hasil usaha nyata, kepentingan institusi dan pribadi berbeda, lowongan bisa benar-benar tertutup. |
| Pengurus pelabuhan saat jalur dagang berubah | Hadapi keputusan mendesak, tawarkan taktik sendiri, ulangi saat gagal | Dunia bereaksi menurut akses dan bukti; percobaan identik tidak mengubah nasib. |

Di setiap kampanye, periksa satu masa tenang, satu konsekuensi tertunda, dan satu alur yang selesai. Bandingkan dua tindakan identik dengan opini pemain di luar cerita yang berbeda. Gunakan fixture terkontrol untuk menguji hasil ekstrem. Ketiadaan jackpot dalam transkrip pendek adalah hasil yang sah.

Uji native tambahan di klien ChatGPT yang menjalankan plugin: Quick Start, klik pilihan, buka jurnal, ubah tampilan, jalankan pilihan aktif lewat teks, lalu ekspor dan lanjutkan save. Periksa isi amplop sebelum dan sesudah dibuka. Pilot High dan pengiriman klik dari klien ChatGPT belum diverifikasi untuk rilis ini.
