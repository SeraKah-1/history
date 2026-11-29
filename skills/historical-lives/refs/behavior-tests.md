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

Untuk menguji visi permainan, jalankan dua cabang dari save sebelum kontrak halte berakhir pada contoh warung dan rel. Di cabang pertama, pemain memilih magang dan sama sekali mengabaikan urusan rel. Periksa apakah magangnya memperoleh akibat pribadi, halte berpindah pada waktunya, dan berita baru tampil ketika masuk akal. Di cabang kedua, pemain mencoba menemui pengelola sebelum kontrak habis. Perubahan hasil perlu ditelusuri ke akses, waktu, dan tanggapan pengelola. Lanjutkan kedua cabang dengan tindakan bebas untuk melihat apakah pemain masih dapat mengejar kehidupan yang ia pilih.

Di setiap kampanye, periksa satu masa tenang, satu konsekuensi tertunda, dan satu alur yang selesai. Bandingkan dua tindakan identik dengan opini pemain di luar cerita yang berbeda. Gunakan fixture terkontrol untuk menguji hasil ekstrem. Ketiadaan jackpot dalam transkrip pendek adalah hasil yang sah.

Uji native tambahan di klien ChatGPT yang menjalankan plugin: Quick Start, klik pilihan, buka jurnal, ubah tampilan, jalankan pilihan aktif lewat teks, lalu ekspor dan lanjutkan save. Periksa isi amplop sebelum dan sesudah dibuka. Pilot High dan pengiriman klik dari klien ChatGPT belum diverifikasi untuk rilis ini.

## Membandingkan dua versi narasi

Gunakan salinan save yang sama, tindakan pemain yang sama, serta hasil undian yang sama bila ada. Sembunyikan versi saat meminta pembaca membandingkan dua transkrip. Bacakan adegan awal dan setidaknya dua akibat lanjutan. Tanyakan pada pembaca bagian mana yang ingin dibaca lagi dan kalimat mana yang ingin dilewati. Simpan alasan beserta kutipan singkatnya.

| Situasi | Pertanyaan untuk pembaca |
| --- | --- |
| Pemain menyerahkan salinan buku upah kepada Sari | Siapa kini memegang bukti? Apa yang dapat dilakukan Sari berkat keputusan itu? Tunjuk kalimat yang mendukung jawabanmu. |
| Dua saksi memberi versi berbeda | Apa yang kamu lihat sendiri, dan siapa yang mengatakan sisanya? Adakah label pilihan yang tanpa sengaja memberi tahu siapa yang benar? |
| Pemain bekerja enam bulan, lalu bertemu kawan lama | Detail apa yang menunjukkan waktu berlalu? Apakah suara kawan itu bisa dikenali? Keputusan penting mana yang masih menjadi milikmu? |
| Keluarga selesai makan setelah persoalan berakhir | Di kalimat mana adegan terasa selesai? Jika ada gangguan baru, apakah sebabnya sudah ada sebelum makan malam? |

Catat jawaban yang berbeda antarpembaca. Kekeliruan faktual dapat ditelusuri ke save. Penilaian tentang tempo atau kedalaman dialog memerlukan pembaca dan contoh kalimat.

## Pemeriksaan lokal panel dan waktu baca

Pada save uji revisi 50, dua puluh pengukuran berpasangan dalam proses Python yang sama memberi median 10,18 ms untuk context lalu begin dan 5,16 ms untuk begin dengan --context. Urutan percobaan dibalik bergantian. Angka mencakup pembacaan dan verifikasi jurnal lokal. Waktu membuat prosa serta latensi host berada di luar pengukuran.

Di Chromium selebar 320 piksel, panel diuji dengan dan tanpa pengirim pesan simulasi. Pengujian meliputi membuka kartu amplop, membuka pertimbangan ringkas, memilih dengan papan ketik, menangani kegagalan kirim, mencoba ulang, serta mencocokkan intent yang terkirim dengan pilihan huruf. Pengujian native ChatGPT dan pembacaan transkrip lintas kampanye tetap memerlukan sesi pemain.
