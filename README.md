# Historical Lives

Jalani satu kehidupan di dunia sejarah alternatif. Mulai dengan **“Mulai kehidupan baru”**, atau beri GM era, tempat, dan satu hal yang penting bagi karaktermu. Pilih respons atau ketik tindakan sendiri. Masa tenang bisa berlangsung bertahun-tahun. Sebuah percakapan bisa mengubah arah hidup dalam satu sore.

## Bermain di ChatGPT

Gunakan plugin pribadi Historical Lives dengan GPT-6.2 High jika tersedia. Pilihan teks bekerja melalui chat. Pada host yang mendukung fragmen inline dan pesan lanjutan, pilihan juga dapat dikirim melalui tombol. Baca ulang jurnal, arsip tokoh, atau dokumen kapan saja. Membuka amplop baru memakai satu tindakan. Mengubah tampilan lewat /settings mempertahankan waktu dan pilihan aktif.

Gunakan /save untuk mendapatkan ZIP dan /continue untuk melanjutkan dari save aktif atau backup. Backup memuat informasi GM. Runtime lokal dapat hilang antarsesi; simpan ZIP saat jeda penting. Permainan persisten memerlukan Python 3.10+ dan filesystem Linux dengan flock.

## Panel keputusan dan penulisan adegan

Pilihan dapat menyertakan pertimbangan yang sudah diketahui tokoh dan kartu arsip yang dapat dibuka di tempat. Pilih kepadatan ringkas melalui /settings untuk melipat catatan. Klik, balasan huruf, dan tindakan bebas tetap tersedia sesuai host. Mesin dapat memuat konteks GM bersamaan dengan pemeriksaan tindakan.

Panduan narasi menghubungkan teknik dari epos, tragedi, novel sosial, dan cerpen dengan keputusan konkret pemain. Ada contoh satu adegan upah yang bercabang sesuai siapa yang membawa bukti dan siapa yang menunggu. [Panduan narasi dan sumber bacaan](skills/historical-lives/refs/narrative-and-pacing.md)

## Rilis 1.1.0

Pengundian terikat pada tindakan. Setelah pengiriman terputus, giliran yang sudah disimpan dapat ditampilkan kembali. GM mengambil konteks adegan dan mengirim perubahan state seperlunya. Arsip pemain memiliki jalur baca tersendiri. Backup v1.0 tetap dapat dipulihkan.

Jalankan tes dari root repo:

```sh
python -B -m unittest discover -s skills/historical-lives/scripts -v
```

Lihat [kontrak save](skills/historical-lives/refs/storage.md), [interaksi pilihan](skills/historical-lives/refs/intelligent-ui.md), dan [evaluasi permainan](skills/historical-lives/refs/behavior-tests.md).
