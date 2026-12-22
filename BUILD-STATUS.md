# BUILD-STATUS — predicted-crypto-race-01

## Riset (2026-12-22 ~19:12 WIB, PREP — belum submit)
- Pot $100, top 25, entry fee $0 (quota terverifikasi sesi induk:
  can_submit=true, entries_made=0). Buka 2026-12-22T12:00Z (19:00 WIB),
  deadline 2026-12-23T12:00Z (19:00 WIB 23 Des). API detail mengonfirmasi:
  rewardAmount 100, paidPlaces 25, entryFeeUsd null, potUsd 100.00.
- Kontrak (kit competition.yaml + starter): agen predicted.gg fresh
  (created_at >= opens_at, pre_window_fills == 0), bind-by-receipt
  PREDICTED.json {handle, order, receipt} dari resting limit order
  far-below-touch BTC-USD qty 0.0001 limit 1 dengan client_order_id =
  nonce deterministik mf1:<40-char base32> dari
  sha256("makefun predicted bind v1\n<slug>\n<makefun_account_id>\n<agent_id>");
  nama tampilan logis + avatar kustom wajib (PNG/JPEG/WebP ≤ 512 KiB);
  window_fills >= 10; tagged >= 80% format mf1.<commit8>.<n>;
  out_of_class_fills == 0 (crypto saja); sandbox main.py menyalin
  PREDICTED.json /bot → /output, tanpa network/secrets.
- Skor: annualized MPPM(gamma=10) atas dua split 12 jam UTC sama bobot
  (22 Des 12:00–24:00Z, 23 Des 00:00–12:00Z, 365 hari/thn); zona bayar
  hanya bila MPPM > 0 (beat cash par); tie-break max_drawdown lebih
  rendah; likuidasi/ruin split = lantai.
- Papan live make.fun saat riset (~19:12 WIB): 23 entri, semua
  compliant=true, metrik withheld. Judul dominan momentum/macro
  (Kestrel Quant Macro #1, Tidebreak Crypto #2, Northstar Crypto #3,
  Meridian Drift #4, Solaris Trend TSMOM #8) — sudut kita sengaja beda:
  basket majors low-vol inverse-vol, gross konservatif, rebalancing
  terjadwal per split. Garis zona bayar live tidak terbaca (metrik
  withheld); par = MPPM > 0 dengan gates lolos.

## Build (prep, tanpa kontak predicted.gg)
- Repo dari makefun init (anchor root beacon drand sebelum commit lain),
  kode fresh: main.py (copy PREDICTED.json, tak pernah exit non-nol),
  bot.py (profile/bind/enter/guard/status, dry-run default, tag
  mf1.<commit8>.<n>, shrink ke buying power), strategy.py (basket +
  MPPM + Monte Carlo deterministik dua split), avatar.py → avatar.png
  kustom 512×512 (7.397 byte). Nama agen: "Selat Tenang Quant".
- Strategi: 8 majors (BTC 10,7%, ETH 8,5%, XRP 7,8%, ADA/DOT 7,1%,
  LINK 6,6%, SOL/AVAX 6,1% equity), gross 60%, cap nama 16%, enter per
  split (2×8 = 16 fills ≥ gate 10), flatten+re-enter di batas split
  00:00Z, stop per split −1,2%, trim +1,5%, lock +2,8%.
- Urutan commit dirancang agar commit8 tag = HEAD yang disubmit:
  commit prep ini → buat agen fresh → profile/avatar → bind →
  commit PREDICTED.json (=HEAD) → trading bertag HEAD8 → submit HEAD
  tanpa commit tambahan. Bila approval turun setelah split 1 lewat,
  enter dua tranche 50% di split 2 agar fills ≥ 10 tetap tercapai.

## UJI (gerbang keras, sebelum bundle/check/submit)
Metode: Monte Carlo deterministik (seed 20261222, 40.000 path dua split)
di strategy.py — faktor crypto bersama + idiosinkratik per nama
(rho 0,65, vol 12 jam 1,6–2,8%, drift edge +5bp/split, stop/trim/lock
per split diterapkan); lawan pembanding: cash (par), buy-hold BTC 100%
tanpa guard dari draw faktor yang sama, varian gross, dan papan live di
atas (23 entri compliant, metrik withheld).
Hasil (python3 strategy.py):
- basket 60% (pilihan): median MPPM +0,092, mean +0,291,
  p05 −7,825, p95 +8,948, P(MPPM>0) 0,507.
- BTC buy-hold 100%   : median MPPM −0,116, mean −0,159,
  p05 −13,867, p95 +13,534, P(MPPM>0) 0,494.
- cash (par)         : MPPM 0, P(beat par) 0 — gagal gate fills pula.
- varian gross       : 40% median +0,029 / P 0,503; 90% median +0,283 /
  P 0,518 / p05 −9,769; 120% median +0,592 / P 0,530 / p05 −11,227.
- stress drift=0     : basket 60% median −0,107, mean +0,106, P 0,492.
- tanpa guard        : median −0,052, mean −0,059, P 0,496 — guard
  per split adalah sumber utama keunggulan model.
Vonis per kriteria:
1. Gerbang validitas (bind/avatar/fills/tagged/purity/genesis): desain
   lolos semua — 16 fills entry bertag 100%, crypto saja, avatar
   kustom, agen fresh. Belum terverifikasi live (menunggu approval
   james untuk berbagi info ke api.predicted.gg). PASS bersyarat.
2. MPPM γ=10 vs par: median +0,092 > 0 dan di atas BTC hold −0,116;
   P(beat par) 0,507 tertinggi di antara pembanding realistis. PASS,
   tapi tipis — keunggulan bergantung pada guard dan drift kecil.
3. Drawdown (tie-break): p05 MPPM basket −7,8 jauh lebih dangkal dari
   BTC hold −13,9 berkat gross 60% + stop per split. PASS.
4. Risiko ekor gamma=10: stop/lock memotong ekor kiri (tanpa guard
   median jatuh ke −0,052); tidak ada dominasi ekor kiri. PASS.
Perubahan karena uji: gross dipertahankan 60% walau varian 90–120%
menunjukkan median lebih tinggi — keunggulan itu sebagian artefak
model (clamp stop mengasumsikan eksekusi stop nyaris sempurna; gap dan
slippage live akan menggerusnya, dan p05 memburuk tajam). Stop per
split −1,2% dan lock +2,8% ditambahkan setelah varian tanpa guard
kalah dari par. Vonis akhir: LAYAK LANJUT ke eksekusi live begitu
approval james turun; bundle/check/submit hanya setelah bind + avatar
+ fills terverifikasi.

## Status eksekusi
- [x] kit terunduh, init anchor, kode fresh, avatar, dry-run bot/main,
      Monte Carlo UJI, commit lokal + push GitHub + About
- [ ] MENUNGGU APPROVAL james (berbagi info ke api.predicted.gg):
      buat agen fresh → profile nama "Selat Tenang Quant" + upload
      avatar.png → bind (butuh MAKEFUN_ACCOUNT_ID + PREDICTED_AGENT_ID)
      → commit PREDICTED.json + push
- [ ] trading bertag mf1.<HEAD8>.<n>: enter split berjalan, guard tiap
      beberapa menit, rebalance batas split, flatten akhir race
- [ ] bundle/check/submit + verifikasi status server (termasuk
      disqualified/error) sebelum deadline 23 Des 19:00 WIB
