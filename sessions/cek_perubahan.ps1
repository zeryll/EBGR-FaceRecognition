param(
    [switch]$Rebuild,
    [switch]$Quiet
)

# ============================================================
#  SESI-3 Penulisan - pendeteksi perubahan file sumber naskah
#  Pemakaian:
#    powershell -ExecutionPolicy Bypass -File sessions\cek_perubahan.ps1
#    powershell -ExecutionPolicy Bypass -File sessions\cek_perubahan.ps1 -Rebuild
#  -Rebuild : jadikan kondisi file SEKARANG sebagai baseline baru
#             (lakukan setelah sengaja mengubah kode/naskah & mencatat di CHANGELOG)
# ============================================================

$root         = Split-Path -Parent $PSScriptRoot
$baselinePath = Join-Path $PSScriptRoot 'baseline_sesi3.json'

$daftar = @(
    @{path='EBGR_Distributed/Laptop_Backend/server.py'; area='SESI-1'; dampak='Endpoint /api/*, login/role, rollback 503 saat RPi gagal, log_verifikasi, MQTT (broker.emqx.io:1883, topik ebgr/tamu/checkin & checkout), /api/embeddings'},
    @{path='EBGR_Distributed/Laptop_Backend/modules/database.py'; area='SESI-1'; dampak='Skema tabel tamu & log_verifikasi (Tabel 8), format ID T###'},
    @{path='EBGR_Distributed/Laptop_Backend/web/app.js'; area='SESI-1'; dampak='Dashboard, hak akses admin/user, polling status RPi 15000 ms, MQTT WebSocket wss://broker.emqx.io:8084/mqtt'},
    @{path='EBGR_Distributed/Laptop_Backend/web/index.html'; area='SESI-1'; dampak='Tampilan halaman dashboard/log/status (Gambar 6-13), fitur web 4.1 & 4.5'},
    @{path='EBGR_Distributed/Laptop_Backend/web/login.html'; area='SESI-1'; dampak='Halaman login (Gambar 6)'},
    @{path='EBGR_Distributed/Laptop_Backend/web/style.css'; area='SESI-1'; dampak='Tampilan web dashboard (Gambar 6-13)'},
    @{path='EBGR_Distributed/Laptop_Backend/config.py'; area='SESI-1'; dampak='ENGINE_URL, SERVER_HOST, SERVER_PORT 5000 (Subbab 3.5.1)'},
    @{path='EBGR_Distributed/Laptop_Backend/server_uji.py'; area='SESI-1'; dampak='Pencatatan CSV pengujian & panel uji (kontrak bagian 5)'},
    @{path='EBGR_Distributed/Laptop_Backend/ringkas_uji_otomatis.py'; area='SESI-1'; dampak='Aturan metrik ringkasan (akurasi/confusion/latency)'},
    @{path='EBGR_Distributed/Laptop_Backend/kumpulkan_hasil_uji.py'; area='SESI-1'; dampak='Agregasi CSV menjadi tabel Bab IV (kontrak bagian 5-6); merujuk PENULISAN/analisis'},
    @{path='EBGR_Distributed/Laptop_Backend/siapkan_db_uji.py'; area='SESI-1'; dampak='Persiapan/arsip DB uji (data asli vs data uji)'},
    @{path='EBGR_Distributed/Raspberry_Engine/engine.py'; area='SESI-2'; dampak='Endpoint /engine/*, port 5001, kamera MJPG 640x480 V4L2, stream ~20fps q70, validasi blur/no_face/multi_face/inconsistent, check-in 3 foto, check-out matching, konfirmasi petugas'},
    @{path='EBGR_Distributed/Raspberry_Engine/engine_config.py'; area='SESI-2'; dampak='ENGINE_HOST/PORT 5001, CAMERA_SOURCE 0, BLUR_THRESHOLD 100.0, LAPTOP_URL'},
    @{path='EBGR_Distributed/Raspberry_Engine/modules/face_engine.py'; area='SESI-2'; dampak='Deteksi HOG, embedding 128-D ResNet Dlib, is_consistent 0.4, find_match 0.6'},
    @{path='EBGR_Distributed/Raspberry_Engine/modules/vision.py'; area='SESI-2'; dampak='Variance of Laplacian, ambang blur 100.0 (Subbab 2.4 & 3.5.2)'},
    @{path='EBGR_Distributed/Raspberry_Engine/modules/laptop_api.py'; area='SESI-2'; dampak='Komunikasi RPi->Laptop: /api/receive-enrollment, /api/receive-verification, /api/embeddings'},
    @{path='EBGR_Distributed/Raspberry_Engine/engine_uji.py'; area='SESI-2'; dampak='Pencatatan waktu tiap tahap & sumber daya RPi (capture_*.csv, lembar_uji_sumberdaya_*.csv)'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/untuk_bab4/lembar_uji_checkout.csv'; area='DATA'; dampak='SNAPSHOT angka Bab IV (26 Nov): 73 scan, 26 matched, 47 fail; sumber Tabel 13-16'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/untuk_bab4/lembar_uji_checkin.csv'; area='DATA'; dampak='SNAPSHOT angka check-in Bab IV: 70 permintaan, 26 diterima, 6 selesai; sumber Tabel 17'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/untuk_bab4/laporan_kumpul.md'; area='DATA'; dampak='Kondisi latar & waktu tahap RPi: Subbab 4.3, 4.4, Tabel 13, 17-19'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/untuk_bab4/lembar_uji_integrasi.csv'; area='DATA'; dampak='I4/I5 hasil agregasi; Subbab 4.5 dan Bab 5'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/untuk_bab4/lembar_uji_sumberdaya.csv'; area='DATA'; dampak='Sumber daya RPi agregasi (CPU/RAM/suhu); Tabel 19'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/untuk_bab4/waktu_tahap_rpi.csv'; area='DATA'; dampak='Waktu tiap tahap RPi agregasi; Subbab 4.4 & pembahasan'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/lembar_uji_checkout.csv'; area='DATA'; dampak='Data uji terbaru (kini 74 baris; ada baris 74 tgl 1 Des) - bandingkan dgn snapshot untuk_bab4'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/lembar_uji_checkin.csv'; area='DATA'; dampak='Data uji check-in terbaru (bandingkan dgn snapshot untuk_bab4)'},
    @{path='EBGR_Distributed/Laptop_Backend/hasil_uji/integrasi_manual.csv'; area='DATA'; dampak='I1,I2,I3,I8,I9; saat ini masih kosong -> Subbab 4.5 & Bab 5'},
    @{path='EBGR_Distributed/Laptop_Backend/data/local_ebgr.db'; area='DATA'; dampak='DB aktif (saat ini data uji, bukan data 11 orang asli)'},
    @{path='EBGR_Distributed/Laptop_Backend/data/_arsip_sebelum_uji_20261123_123918/local_ebgr.db'; area='DATA'; dampak='Arsip DB data asli (18 ID/54 vektor) - sumber Subbab 4.2, Tabel 9-12'},
    @{path='EBGR_Distributed/Raspberry_Engine/hasil_uji/capture_20261123_123900.csv'; area='DATA'; dampak='Waktu tahap RPi (dilewati di laporan - di luar waktu uji)'},
    @{path='EBGR_Distributed/Raspberry_Engine/hasil_uji/capture_20261123_151107.csv'; area='DATA'; dampak='Waktu tahap RPi (DIPAKAI) - Tabel 17-19'},
    @{path='EBGR_Distributed/Raspberry_Engine/hasil_uji/capture_20261123_153940.csv'; area='DATA'; dampak='Waktu tahap RPi (DIPAKAI) - Tabel 17-19'},
    @{path='EBGR_Distributed/Raspberry_Engine/hasil_uji/lembar_uji_sumberdaya_20261123_123900.csv'; area='DATA'; dampak='Sumber daya RPi (dilewati di laporan - di luar waktu uji)'},
    @{path='EBGR_Distributed/Raspberry_Engine/hasil_uji/lembar_uji_sumberdaya_20261123_151107.csv'; area='DATA'; dampak='Sumber daya RPi (DIPAKAI) - Tabel 19'},
    @{path='EBGR_Distributed/Raspberry_Engine/hasil_uji/lembar_uji_sumberdaya_20261123_153940.csv'; area='DATA'; dampak='Sumber daya RPi (DIPAKAI) - Tabel 19'},
    @{path='Penulisan/Draf_Skripsi_Bab1_sd_Bab5_IPB_v4.docx'; area='NASKAH'; dampak='NASKAH UTAMA (55 hlm, 28 komentar Word, 21 tabel, 14 gambar)'},
    @{path='Draf_Skripsi_Bab1_sd_Bab5_IPB_v4.docx'; area='NASKAH'; dampak='Duplikat root naskah (saat baseline identik dgn Penulisan/)'},
    @{path='EBGR_Simulasi_Laptop/Laptop_Backend/server.py'; area='SESI-1'; dampak='Cermin simulasi; wajib sama dgn asli (kecuali config)'},
    @{path='EBGR_Simulasi_Laptop/Laptop_Backend/modules/database.py'; area='SESI-1'; dampak='Cermin simulasi; wajib sama dgn asli'},
    @{path='EBGR_Simulasi_Laptop/Laptop_Backend/web/app.js'; area='SESI-1'; dampak='Cermin simulasi; wajib sama dgn asli'},
    @{path='EBGR_Simulasi_Laptop/Laptop_Backend/config.py'; area='SESI-1'; dampak='Cermin simulasi (sengaja beda: 127.0.0.1)'},
    @{path='EBGR_Simulasi_Laptop/Raspberry_Engine/engine.py'; area='SESI-2'; dampak='Cermin simulasi (saat baseline beda tipis dari asli: tidak membaca BLUR_THRESHOLD config)'},
    @{path='EBGR_Simulasi_Laptop/Raspberry_Engine/engine_config.py'; area='SESI-2'; dampak='Cermin simulasi (sengaja beda: 127.0.0.1)'},
    @{path='EBGR_Simulasi_Laptop/Raspberry_Engine/modules/face_engine.py'; area='SESI-2'; dampak='Cermin simulasi; wajib sama dgn asli'},
    @{path='EBGR_Simulasi_Laptop/Raspberry_Engine/modules/vision.py'; area='SESI-2'; dampak='Cermin simulasi; wajib sama dgn asli'},
    @{path='EBGR_Simulasi_Laptop/Raspberry_Engine/modules/laptop_api.py'; area='SESI-2'; dampak='Cermin simulasi; wajib sama dgn asli'}
)

function Get-Sha256([string]$full) {
    return (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToUpper()
}

if ($Rebuild) {
    $entries = @()
    foreach ($item in $daftar) {
        $full = Join-Path $root ($item.path -replace '/', '\')
        if (Test-Path -LiteralPath $full) {
            $fi = Get-Item -LiteralPath $full
            $entries += [pscustomobject]@{
                path          = $item.path
                area          = $item.area
                sha256        = Get-Sha256 $full
                ukuran        = $fi.Length
                modifikasi    = $fi.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')
                dampak_naskah = $item.dampak
            }
        } else {
            Write-Output "PERINGATAN: file tidak ditemukan saat rebuild: $($item.path)"
        }
    }
    $doc = [pscustomobject]@{
        dibuat       = (Get-Date -Format 'yyyy-MM-dd HH:mm')
        oleh         = 'SESI-3 Penulisan'
        catatan      = 'Fingerprint file sumber yang memengaruhi naskah. Jalankan sessions\cek_perubahan.ps1 untuk membandingkan.'
        jumlah_file  = $entries.Count
        file         = $entries
    }
    $json = $doc | ConvertTo-Json -Depth 5
    [System.IO.File]::WriteAllText($baselinePath, $json, (New-Object System.Text.UTF8Encoding($false)))
    Write-Output "Baseline ditulis: $baselinePath ($($entries.Count) file)"
    exit 0
}

if (-not (Test-Path -LiteralPath $baselinePath)) {
    Write-Output "Baseline belum ada. Jalankan dulu: powershell -ExecutionPolicy Bypass -File sessions\cek_perubahan.ps1 -Rebuild"
    exit 1
}

$base = Get-Content -LiteralPath $baselinePath -Raw -Encoding UTF8 | ConvertFrom-Json
$map = @{}
foreach ($e in $base.file) { $map[$e.path] = $e }

$changes = @()
foreach ($item in $daftar) {
    $full = Join-Path $root ($item.path -replace '/', '\')
    if (-not (Test-Path -LiteralPath $full)) {
        $changes += [pscustomobject]@{ Status = 'HILANG'; Area = $item.area; File = $item.path; Dampak = $item.dampak }
        continue
    }
    $curr = Get-Sha256 $full
    if (-not $map.ContainsKey($item.path)) {
        $changes += [pscustomobject]@{ Status = 'BARU'; Area = $item.area; File = $item.path; Dampak = $item.dampak }
    } elseif ($curr -ne $map[$item.path].sha256) {
        $changes += [pscustomobject]@{ Status = 'BERUBAH'; Area = $item.area; File = $item.path; Dampak = $item.dampak }
    }
}

# Deteksi file baru di area sumber yang belum masuk daftar
$skipDir = @('.git', 'venv', '__pycache__', '.commandcode', 'template', 'sessions')
$known   = @{}
foreach ($e in $base.file) { $known[($e.path -replace '/', '\').ToLower()] = $true }
$extOk   = @('.py', '.js', '.html', '.css', '.csv', '.md', '.json', '.docx', '.db', '.ps1')
$scanRoots = @('EBGR_Distributed', 'EBGR_Simulasi_Laptop', 'Penulisan')
$baru = @()
foreach ($sub in $scanRoots) {
    $dir = Join-Path $root $sub
    if (-not (Test-Path -LiteralPath $dir)) { continue }
    $files = Get-ChildItem -LiteralPath $dir -Recurse -File -ErrorAction SilentlyContinue
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($root.Length + 1) -replace '\\', '/'
        $parts = $rel.Split('/')
        $lewati = $false
        foreach ($p in $parts) { if ($skipDir -contains $p) { $lewati = $true; break } }
        if ($lewati) { continue }
        if ($extOk -notcontains $f.Extension.ToLower()) { continue }
        if ($rel -match '(_arsip_sebelum_uji_|_hasil_uji_|backup_before_migration)') { continue }
        if ($f.Name -eq '__init__.py' -or $f.Name -eq 'panel_uji_old.json') { continue }
        if ($f.LastWriteTime -le [datetime]::ParseExact($base.dibuat, 'yyyy-MM-dd HH:mm', $null)) { continue }
        if (-not $known.ContainsKey(($rel -replace '/', '\').ToLower())) {
            $baru += [pscustomobject]@{ Waktu = $f.LastWriteTime; File = $rel; Ukuran = $f.Length }
        }
    }
}

if ($Quiet) {
    if ($changes.Count -eq 0 -and $baru.Count -eq 0) { Write-Output 'TIDAK ADA PERUBAHAN' }
    else { Write-Output "$($changes.Count) perubahan, $($baru.Count) file baru" }
    exit 0
}

Write-Output "===== CEK PERUBAHAN SUMBER NASKAH (baseline $($base.dibuat)) ====="
if ($changes.Count -eq 0) {
    Write-Output "OK: tidak ada file terdaftar yang berubah."
} else {
    Write-Output ""
    Write-Output "PERUBAHAN TERDETEKSI ($($changes.Count)):"
    foreach ($c in $changes) {
        Write-Output ""
        Write-Output "[$($c.Status)] [$($c.Area)] $($c.File)"
        Write-Output "    Dampak naskah: $($c.Dampak)"
    }
    Write-Output ""
    Write-Output "Langkah: (1) baca diff/perubahan; (2) perbarui naskah/bab terkait bila perlu;"
    Write-Output "        (3) catat di sessions\CHANGELOG.md; (4) jalankan -Rebuild setelah selesai."
}

if ($baru.Count -gt 0) {
    Write-Output ""
    Write-Output "FILE BARU (belum ada di baseline, $($baru.Count)):"
    $baru | Sort-Object File | Select-Object -First 40 | ForEach-Object {
        Write-Output ("  {0}  [{1}]" -f $_.File, $_.Waktu.ToString('yyyy-MM-dd HH:mm'))
    }
    if ($baru.Count -gt 40) { Write-Output "  ... dan $($baru.Count - 40) file lain" }
}
