# BBM Price Predictor

Agent yang memprediksi arah, tanggal, dan estimasi harga penyesuaian BBM non-subsidi Indonesia (Pertamax, Turbo, Dex) berikutnya, dari data publik gratis.

Harga BBM market mengikuti formula: benchmark minyak (MOPS) + margin, dikonversi kurs USD/IDR, + pajak. Tool ini merekonstruksi formula itu: proxy minyak (Yahoo Finance RBOB/Brent) + USD/IDR → regresi linear per fuel → arah (naik/turun/tetap) + estimasi + confidence, dengan backtest jujur.

**Bukan ramalan pasti** — alat berpikir, bukan oracle. Pakai proxy minyak gratis, bukan MOPS/Argus berbayar Pertamina, jadi estimasi bersifat direksional. BBM subsidi (Pertalite/Biosolar) = keputusan politik-fiskal, tool hanya mengukur "strain".

## Jalankan
```
python3 predict.py        # forecast bulan depan
python3 chart_scorecard.py out.png   # prediksi vs realita
```

Case study: https://palugadahub.com/blog/bbm-price-predictor-ai-agent

MIT.
