# Termux Nexus FM

File manager berbasis terminal untuk Termux di Android.

## Fitur

- Navigasi file dan folder menggunakan keyboard.
- Mode penyimpanan Termux dan Android terpisah.
- Salin, potong, tempel, dan pindahkan file atau folder.
- Hapus file dan folder.
- Membuat file dan folder baru.
- Membuka, mengedit, dan menjalankan file.
- Memilih beberapa file sekaligus.
- Integrasi launcher VIAR.

## Persyaratan

- Android.
- Termux.
- Python 3.
- Git.
- Akses ke repository GitHub ini.

## Instalasi

### 1. Instal dependensi

Buka Termux, lalu jalankan:

    pkg update
    pkg install python git openssh -y

### 2. Siapkan akses GitHub

Repository ini bersifat private. Akun GitHub kamu harus memiliki akses ke repository.

Pastikan autentikasi SSH GitHub sudah dikonfigurasi dan berfungsi:

    ssh -T git@github.com

Jika berhasil, GitHub akan menampilkan pesan autentikasi berhasil.

### 3. Unduh repository

Jalankan:

    git clone git@github.com:rifkicrashe/termux-nexus-fm.git
    cd termux-nexus-fm

Jika folder repository sudah ada, masuk ke folder tersebut dan jalankan:

    git pull

### 4. Jalankan Nexus FM

    python fm.py

## Penyimpanan

- Termux: direktori HOME pengguna.
- Android: /storage/emulated/0
- Kedua lokasi penyimpanan dikelola dalam mode terpisah.

Untuk menggunakan penyimpanan Android, berikan izin penyimpanan kepada Termux jika diperlukan.

## Memperbarui

Masuk ke folder repository:

    cd ~/termux-nexus-fm
    git pull
    python fm.py

Jika repository berada di lokasi lain, sesuaikan path foldernya.

## Troubleshooting

### Python tidak ditemukan

    pkg install python -y

### Git tidak ditemukan

    pkg install git -y

### Akses repository ditolak

Pastikan akun GitHub memiliki izin ke repository private dan SSH sudah dikonfigurasi dengan benar.

## Lisensi

Belum ditentukan.
