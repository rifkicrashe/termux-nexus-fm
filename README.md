# Termux Nexus FM

File manager terminal untuk Android menggunakan Termux dan Python.

## Fitur
- Navigasi file dan folder
- Mode penyimpanan Termux dan Android terpisah
- Salin, potong, tempel, pindah, dan hapus
- Membuat file dan folder
- Membuka, mengedit, dan menjalankan file
- Pemilihan banyak file
- Integrasi launcher VIAR

## Persyaratan
- Android
- Termux
- Python 3
- Git

## Instalasi Baru

Jalankan semua perintah berikut di Termux:

    pkg update
    pkg install python git -y
    git clone https://github.com/rifkicrashe/termux-nexus-fm.git
    cd termux-nexus-fm
    python fm.py

Repository ini harus berstatus **Public** agar bisa diunduh tanpa akses khusus.

## Izin Penyimpanan Android

Jika ingin mengakses penyimpanan Android, jalankan:

    termux-setup-storage

Izinkan permintaan akses penyimpanan yang muncul di Android.

Lokasi penyimpanan Android yang digunakan:
`/storage/emulated/0`

## Menjalankan Kembali

Masuk ke folder proyek:

    cd ~/termux-nexus-fm
    python fm.py

## Memperbarui

    cd ~/termux-nexus-fm
    git pull
    python fm.py

## Lokasi Penyimpanan

- Termux: direktori `$HOME`
- Android: `/storage/emulated/0`
- Kedua lokasi dikelola dalam mode terpisah.

## Troubleshooting

### Python atau Git belum tersedia

    pkg install python git -y

### Repository tidak bisa diunduh

Pastikan koneksi internet aktif dan repository GitHub berstatus Public.

### Akses penyimpanan Android gagal

Jalankan `termux-setup-storage`, lalu berikan izin yang diminta.

## Lisensi

Belum ditentukan.
