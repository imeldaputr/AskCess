# AskCess

How it works in a nutshell

Bayangin kantor yang punya ruangan terkunci (data keuangan). Nah, ada karyawan mau masuk sementara. Prosesnya:
1. Karyawan nulis "gue butuh akses ke data keuangan sampai 31 Januari buat audit".
2. Penerjemah (LLM) mengubah kalimat itu jadi data rapi: ruangan apa, akses apa, sampai kapan.
3. Satpam (policy engine) cek aturan: boleh nggak, dan siapa yang harus setuju.
4. Atasan (manusia) klik approve atau reject.
5. Petugas (workflow engine + worker) kasih kuncinya, lalu otomatis ambil lagi pas waktunya habis, sambil nyatet semua kejadian.

Penerjemah nggak boleh nentuin boleh atau enggak. Itu tugas satpam dan manusia.