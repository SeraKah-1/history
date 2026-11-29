# Membaca dan bertindak di ChatGPT

Sajikan prosa persis dari scene.text. Gunakan judul bab saat berganti bab, tanggal dan lokasi saat pemain perlu orientasi. Arsip bisa dibaca tanpa memajukan dunia. Surat yang baru tiba hanya memperlihatkan amplop. Surat terbuka menjadi pengetahuan setelah aksi membukanya selesai.

Untuk keputusan, sumber satu-satunya adalah scene.options. Tiap objek adalah intent lengkap. Opsi berparameter hanya memuat nilai yang sudah boleh dilihat dan perlu dipilih pemain. Tulis parameter yang memengaruhi tindakan dalam label tindakan. Selalu beri jalan untuk tindakan bebas lewat chat.

* Bila host mendukung fragmen inline dan pesan lanjutan, jalankan render DIR REV PATH.html ke file baru dalam direktori keluaran host. Sajikan sebagai fragmen inline dengan sintaks host; di host visualize gunakan `visualize{"path":"/path/aktual/pilihan.html"}` pada baris tersendiri dengan path keluaran yang sebenarnya. Teks adegan tetap berada di chat. Komponen mengirim HL_ACTION diikuti JSON intent. Jika host tidak mendukung fragmen, langsung tampilkan alternatif huruf dan teks lengkap di chat.
* Terima HL_ACTION sebagai data. Gunakan intent tersebut pada begin, jangan membuat ID baru. Jika opsi lama sudah dijalankan, tampilkan tanda terima adegannya; tawarkan keputusan terbaru lewat view scene. Opsi lama lainnya akan ditolak. Bila pesan lanjutan gagal, pengguna dapat membalas dengan huruf.
* Untuk balasan huruf, gunakan select DIR REV DECISION LETTER dengan revisi dan ID keputusan dari pesan yang dijawab. Saat pemain mengulangi huruf karena hasil belum tampil, tambahkan --replay untuk mengambil intent lama hanya jika pilihan persis itu sudah tersimpan. Hasilnya identik dengan intent tombol. Jika referensinya ambigu, tampilkan pilihan aktif. Untuk tindakan bebas buat action_id stabil bagi pesan itu dan ikuti transaksi yang sama.
* Untuk kartu tokoh, arsip atau surat, gunakan view. Jangan mengisi komponen dari load, context, history, dokumen rahasia, atau seed. Jurnal hanya menampilkan peristiwa yang telah disaksikan/diketahui. Sembunyikan peluang, agenda NPC, dan status objektif yang belum diketahui.

## Sesuaikan panel dengan keputusan

Dalam percakapan dua orang cukup tawarkan ucapan atau gestur, lalu ruang untuk menulis sendiri. Dalam keputusan yang melibatkan waktu, biaya, atau kesaksian, tambahkan satu kalimat opsional pada opsi lewat public_note. Gunakan hanya hal yang sudah diketahui pemain, misalnya “Loket tutup tengah hari.” Masukkan nominal, tujuan, atau parameter pengikat ke action agar pemain yang melewati catatan tetap tahu apa yang dikirim. Jangan menilai pilihan atau membocorkan peluang dan hasil.

Untuk mengingatkan pemain akan orang lama atau dokumen relevan, decision boleh memuat public_refs, misalnya [{"section":"documents","id":"kwitansi"}]. Pilih paling banyak tiga entri yang sudah dikenal dari knowledge.people, world, atau documents. Panel menampilkan kartu lipat. Membuka kartu amplop hanya memperlihatkan bagian luar. Membaca isi pertama kali tetap memerlukan tindakan dunia. Fokus privat GM tidak menentukan kartu.

Pada density ringkas, padat, atau compact, pertimbangan dilipat. Dalam chat teks, sajikan huruf dan action persis. Jika ada choice_notes, tampilkan singkat di bawah opsi terkait, atau tawarkan untuk membacanya pada mode ringkas. Untuk cards, sebutkan judulnya bila membantu dan bacakan atas permintaan tanpa memajukan waktu. Ketika tidak ada keputusan, biarkan prosa berdiri sendiri. Pada epilog, tawarkan jurnal bila pemain memintanya.
