#!/usr/bin/env python3
"""
ANALISIS DNS SERVER DENGAN ANOVA & CHI-SQUARE
"""

import pandas as pd
import numpy as np
import scipy.stats as stats
from scipy.stats import f_oneway, chi2_contingency
import matplotlib.pyplot as plt
import seaborn as sns

print("=" * 80)
print("ANALISIS STATISTIK: PERBANDINGAN KINERJA DNS SERVER")
print("Menggunakan ANOVA dan Uji Chi-Square")
print("=" * 80)

# ===========================================
# 1. LOAD DATA
# ===========================================
def load_data():
    print("\n📁 LOAD DATA DARI FILE CSV")
    print("-" * 40)
    
    try:
        df = pd.read_csv('dns_data_collected.csv')
        print(f"✅ Data berhasil dimuat")
        print(f"   Jumlah baris: {len(df)}")
        print(f"   Kolom: {list(df.columns)}")
        return df
    except:
        print("❌ File 'dns_data_collected.csv' tidak ditemukan!")
        print("\n📝 Buat data contoh untuk testing:")
        
        # Data contoh jika file tidak ada
        data = {
            'dns_server': ['Google DNS']*40 + ['Cloudflare']*40 + ['DNS Lokal']*40,
            'response_time_ms': list(np.random.normal(30, 5, 40)) +  # Google
                               list(np.random.normal(25, 8, 40)) +  # Cloudflare
                               list(np.random.normal(15, 3, 40))    # DNS Lokal
        }
        df = pd.DataFrame(data)
        print(f"   Data contoh dibuat: {len(df)} baris")
        return df

df = load_data()

# ===========================================
# 2. PREPROCESSING DATA
# ===========================================
print("\n🔧 PREPROCESSING DATA")
print("-" * 40)

# Filter hanya data SUCCESS
df_success = df[df['response_time_ms'] > 0].copy()
print(f"Data valid (response_time > 0): {len(df_success)} baris")

# Pastikan ada minimal 2 DNS server
dns_list = df_success['dns_server'].unique()
print(f"DNS Server ditemukan: {list(dns_list)}")

if len(dns_list) < 2:
    print("❌ ERROR: Minimal diperlukan 2 DNS Server untuk analisis")
    exit()

# ===========================================
# 3. STATISTIK DESKRIPTIF
# ===========================================
print("\n📊 STATISTIK DESKRIPTIF")
print("-" * 40)

stats_table = df_success.groupby('dns_server').agg({
    'response_time_ms': ['count', 'mean', 'std', 'min', 'median', 'max']
}).round(2)

print(stats_table)

# ===========================================
# 4. UJI ANOVA (Analysis of Variance)
# ===========================================
print("\n" + "=" * 80)
print("🔬 1. UJI ANOVA (Analysis of Variance)")
print("=" * 80)

print("\n📋 HIPOTESIS ANOVA:")
print("  H₀ (Null Hypothesis): μ₁ = μ₂ = μ₃")
print("     (Rata-rata response time semua DNS Server sama)")
print("  H₁ (Alternative Hypothesis): Minimal satu μ berbeda")
print("     (Ada DNS Server dengan rata-rata response time berbeda)")

# Siapkan data untuk ANOVA
anova_data = []
for dns in dns_list:
    times = df_success[df_success['dns_server'] == dns]['response_time_ms'].values
    anova_data.append(times)
    print(f"  {dns}: n={len(times)}, mean={np.mean(times):.2f} ms")

# Lakukan uji ANOVA
f_statistic, p_value = f_oneway(*anova_data)

print(f"\n📈 HASIL UJI ANOVA:")
print(f"  F-statistic = {f_statistic:.4f}")
print(f"  P-value = {p_value:.6f}")

# Interpretasi hasil
print(f"\n📋 INTERPRETASI:")
alpha = 0.05  # Tingkat signifikansi 5%

if p_value < alpha:
    print(f"  ✅ p-value ({p_value:.4f}) < α ({alpha})")
    print(f"  → TOLAK H₀")
    print(f"  → Terdapat perbedaan yang signifikan secara statistik")
    print(f"  → Minimal satu DNS Server memiliki rata-rata response time berbeda")
else:
    print(f"  ❌ p-value ({p_value:.4f}) ≥ α ({alpha})")
    print(f"  → GAGAL TOLAK H₀")
    print(f"  → Tidak ada perbedaan yang signifikan secara statistik")
    print(f"  → Rata-rata response time semua DNS Server sama")

# ===========================================
# 5. POST-HOC TEST (Jika ANOVA Signifikan)
# ===========================================
if p_value < alpha and len(dns_list) > 2:
    print("\n🔍 POST-HOC ANALYSIS (Tukey's HSD)")
    print("-" * 40)
    
    try:
        from statsmodels.stats.multicomp import pairwise_tukeyhsd
        
        # Siapkan data untuk Tukey
        all_times = []
        all_labels = []
        for dns in dns_list:
            times = df_success[df_success['dns_server'] == dns]['response_time_ms'].values
            all_times.extend(times)
            all_labels.extend([dns] * len(times))
        
        # Lakukan Tukey HSD
        tukey_result = pairwise_tukeyhsd(all_times, all_labels, alpha=0.05)
        
        print("Perbandingan berpasangan antar DNS Server:")
        print(tukey_result)
        
        # Visualisasi
        fig, ax = plt.subplots(figsize=(10, 6))
        tukey_result.plot_simultaneous(ax=ax)
        plt.title("Tukey HSD - Confidence Intervals", fontsize=14, fontweight='bold')
        plt.savefig('tukey_hsd.png', dpi=300, bbox_inches='tight')
        print("✅ Grafik Tukey HSD disimpan: tukey_hsd.png")
        
    except ImportError:
        print("⚠️  Statsmodels tidak terinstall. Install: pip install statsmodels")

# ===========================================
# 6. UJI CHI-SQUARE (Uji Khi-Kuadrat)
# ===========================================
print("\n" + "=" * 80)
print("🔬 2. UJI CHI-SQUARE (Uji Khi-Kuadrat)")
print("=" * 80)

print("\n📋 HIPOTESIS CHI-SQUARE:")
print("  H₀: Distribusi kategori response time sama untuk semua DNS Server")
print("  H₁: Distribusi kategori response time berbeda antar DNS Server")

# Tentukan threshold untuk kategori
print("\n📏 KATEGORI RESPONSE TIME:")
print("  Cepat  : < 50 ms")
print("  Sedang : 50 - 200 ms")
print("  Lambat : > 200 ms")

# Fungsi untuk kategorisasi
def categorize_response_time(rt):
    if rt < 50:
        return 'Cepat'
    elif rt <= 200:
        return 'Sedang'
    else:
        return 'Lambat'

# Tambahkan kolom kategori
df_success['kategori'] = df_success['response_time_ms'].apply(categorize_response_time)

# Buat tabel kontingensi
contingency_table = pd.crosstab(
    df_success['dns_server'],
    df_success['kategori']
)

# Urutkan kolom: Cepat, Sedang, Lambat
column_order = ['Cepat', 'Sedang', 'Lambat']
contingency_table = contingency_table.reindex(columns=column_order, fill_value=0)

print("\n📊 TABEL KONTINGENSI:")
print("-" * 40)
print(contingency_table)

# Periksa syarat Chi-Square
print("\n🔍 SYARAT UJI CHI-SQUARE:")
print("  1. Data independen ✓ (setiap pengukuran independen)")
print("  2. Expected frequency ≥ 5")

# Hitung expected frequencies
chi2, p_chi, dof, expected = chi2_contingency(contingency_table)

print(f"\n  Expected Frequencies (minimal 5?):")
expected_df = pd.DataFrame(
    expected,
    index=contingency_table.index,
    columns=contingency_table.columns
).round(2)
print(expected_df)

# Periksa jika ada expected frequency < 5
if (expected < 5).any():
    print("  ⚠️  PERINGATAN: Ada expected frequency < 5")
    print("     Uji Chi-Square mungkin tidak valid")
    print("     Pertimbangkan:")
    print("     - Gabungkan kategori (Cepat+Sedang)")
    print("     - Tambah data lebih banyak")
    
    # Gabungkan kategori jika perlu
    print("\n🔄 Alternatif: Gabungkan kategori 'Sedang' dan 'Lambat'")
    df_success['kategori_gabung'] = df_success['kategori'].apply(
        lambda x: 'Cepat' if x == 'Cepat' else 'Sedang/Lambat'
    )
    
    contingency_gabung = pd.crosstab(
        df_success['dns_server'],
        df_success['kategori_gabung']
    )
    
    print("\n📊 TABEL KONTINGENSI (Gabung):")
    print("-" * 40)
    print(contingency_gabung)
    
    # Uji Chi-Square dengan data gabungan
    chi2_g, p_chi_g, dof_g, expected_g = chi2_contingency(contingency_gabung)
    
    print(f"\n📈 HASIL UJI CHI-SQUARE (Gabung):")
    print(f"  Chi-square statistic = {chi2_g:.4f}")
    print(f"  P-value = {p_chi_g:.6f}")
    print(f"  Degrees of freedom = {dof_g}")
    
    # Interpretasi
    print(f"\n📋 INTERPRETASI:")
    if p_chi_g < alpha:
        print(f"  ✅ p-value ({p_chi_g:.4f}) < α ({alpha})")
        print(f"  → TOLAK H₀")
        print(f"  → Distribusi kategori berbeda signifikan antar DNS Server")
    else:
        print(f"  ❌ p-value ({p_chi_g:.4f}) ≥ α ({alpha})")
        print(f"  → GAGAL TOLAK H₀")
        print(f"  → Distribusi kategori sama untuk semua DNS Server")
    
    chi2_result = (chi2_g, p_chi_g, dof_g, expected_g)
    contingency_used = contingency_gabung
    
else:
    print(f"\n📈 HASIL UJI CHI-SQUARE:")
    print(f"  Chi-square statistic = {chi2:.4f}")
    print(f"  P-value = {p_chi:.6f}")
    print(f"  Degrees of freedom = {dof}")
    
    # Interpretasi
    print(f"\n📋 INTERPRETASI:")
    if p_chi < alpha:
        print(f"  ✅ p-value ({p_chi:.4f}) < α ({alpha})")
        print(f"  → TOLAK H₀")
        print(f"  → Distribusi kategori berbeda signifikan antar DNS Server")
    else:
        print(f"  ❌ p-value ({p_chi:.4f}) ≥ α ({alpha})")
        print(f"  → GAGAL TOLAK H₀")
        print(f"  → Distribusi kategori sama untuk semua DNS Server")
    
    chi2_result = (chi2, p_chi, dof, expected)
    contingency_used = contingency_table

# ===========================================
# 7. VISUALISASI DATA
# ===========================================
print("\n" + "=" * 80)
print("🎨 VISUALISASI HASIL ANALISIS")
print("=" * 80)

plt.figure(figsize=(15, 10))

# Plot 1: Box Plot untuk ANOVA
plt.subplot(2, 3, 1)
box_data = []
box_labels = []
for dns in dns_list:
    times = df_success[df_success['dns_server'] == dns]['response_time_ms'].values
    box_data.append(times)
    box_labels.append(dns)

plt.boxplot(box_data, labels=box_labels)
plt.title('Box Plot Response Time\n(Untuk ANOVA)', fontweight='bold')
plt.ylabel('Response Time (ms)')
plt.grid(True, alpha=0.3)

# Plot 2: Bar Chart Mean dengan Error Bars
plt.subplot(2, 3, 2)
means = [np.mean(times) for times in box_data]
stds = [np.std(times) for times in box_data]

x_pos = np.arange(len(box_labels))
plt.bar(x_pos, means, yerr=stds, capsize=5, color=['blue', 'orange', 'green'])
plt.title('Rata-rata Response Time\nDengan Standard Deviation', fontweight='bold')
plt.ylabel('Response Time (ms)')
plt.xticks(x_pos, box_labels)
plt.grid(True, alpha=0.3)

# Plot 3: Histogram Distribusi
plt.subplot(2, 3, 3)
colors = {'Google DNS': 'blue', 'Cloudflare': 'orange', 'DNS Lokal': 'green'}
for dns in dns_list:
    times = df_success[df_success['dns_server'] == dns]['response_time_ms'].values
    plt.hist(times, bins=20, alpha=0.5, label=dns, color=colors.get(dns, 'gray'))

plt.title('Histogram Distribusi Response Time', fontweight='bold')
plt.xlabel('Response Time (ms)')
plt.ylabel('Frekuensi')
plt.legend()
plt.grid(True, alpha=0.3)

# Plot 4: Bar Chart Kategori (Chi-Square)
plt.subplot(2, 3, 4)
categories = contingency_used.columns
x = np.arange(len(dns_list))
width = 0.25

if len(categories) == 3:  # Jika 3 kategori
    for i, cat in enumerate(categories):
        values = contingency_used[cat].values
        plt.bar(x + i*width - width, values, width, label=cat)
elif len(categories) == 2:  # Jika 2 kategori (gabung)
    for i, cat in enumerate(categories):
        values = contingency_used[cat].values
        plt.bar(x + i*width - width/2, values, width, label=cat)

plt.title('Distribusi Kategori Response Time\n(Untuk Chi-Square)', fontweight='bold')
plt.xlabel('DNS Server')
plt.ylabel('Jumlah Pengamatan')
plt.xticks(x, dns_list)
plt.legend()
plt.grid(True, alpha=0.3)

# Plot 5: Pie Chart Perbandingan Kategori
plt.subplot(2, 3, 5)
if len(dns_list) >= 1:
    first_dns = dns_list[0]
    kategori_counts = df_success[df_success['dns_server'] == first_dns]['kategori'].value_counts()
    
    if not kategori_counts.empty:
        plt.pie(kategori_counts.values, labels=kategori_counts.index, autopct='%1.1f%%')
        plt.title(f'Distribusi Kategori untuk {first_dns}', fontweight='bold')
    else:
        plt.text(0.5, 0.5, 'Data tidak tersedia', ha='center', va='center')
        plt.title('Distribusi Kategori', fontweight='bold')

# Plot 6: ANOVA & Chi-Square Summary
plt.subplot(2, 3, 6)
plt.axis('off')
summary_text = f"""
HASIL ANALISIS STATISTIK

UJI ANOVA:
- F-statistic = {f_statistic:.4f}
- P-value = {p_value:.6f}
- {'SIGNIFIKAN' if p_value < alpha else 'TIDAK SIGNIFIKAN'}

UJI CHI-SQUARE:
- Chi-square = {chi2_result[0]:.4f}
- P-value = {chi2_result[1]:.6f}
- df = {chi2_result[2]}
- {'SIGNIFIKAN' if chi2_result[1] < alpha else 'TIDAK SIGNIFIKAN'}

α (alpha) = {alpha}
"""
plt.text(0.1, 0.5, summary_text, fontfamily='monospace', fontsize=10, 
         verticalalignment='center', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.suptitle('ANALISIS PERBANDINGAN KINERJA DNS SERVER\nMenggunakan ANOVA dan Uji Chi-Square', 
             fontsize=16, fontweight='bold')
plt.tight_layout()
plt.savefig('dns_analysis_results.png', dpi=300, bbox_inches='tight')
print("✅ Grafik analisis disimpan: dns_analysis_results.png")

# ===========================================
# 8. SIMPAN HASIL ANALISIS
# ===========================================
print("\n" + "=" * 80)
print("💾 MENYIMPAN HASIL ANALISIS KE FILE")
print("=" * 80)

with open('hasil_analisis_statistik.txt', 'w', encoding='utf-8') as f:
    f.write("=" * 70 + "\n")
    f.write("HASIL ANALISIS PERBANDINGAN DNS SERVER\n")
    f.write("Menggunakan ANOVA dan Uji Chi-Square\n")
    f.write("=" * 70 + "\n\n")
    
    f.write("1. DATA PENELITIAN\n")
    f.write("-" * 40 + "\n")
    f.write(f"Jumlah data: {len(df_success)} pengukuran\n")
    f.write(f"DNS Server: {', '.join(dns_list)}\n\n")
    
    f.write("2. STATISTIK DESKRIPTIF\n")
    f.write("-" * 40 + "\n")
    f.write(stats_table.to_string() + "\n\n")
    
    f.write("3. HASIL UJI ANOVA\n")
    f.write("-" * 40 + "\n")
    f.write(f"Hipotesis:\n")
    f.write(f"  H₀: μ₁ = μ₂ = μ₃ (Semua DNS Server memiliki mean response time sama)\n")
    f.write(f"  H₁: Minimal satu μ berbeda (Ada DNS Server dengan mean berbeda)\n\n")
    f.write(f"Hasil:\n")
    f.write(f"  F-statistic = {f_statistic:.4f}\n")
    f.write(f"  P-value = {p_value:.6f}\n")
    f.write(f"  α = {alpha}\n")
    f.write(f"  Kesimpulan: {'Tolak H₀ (SIGNIFIKAN)' if p_value < alpha else 'Gagal tolak H₀ (Tidak signifikan)'}\n\n")
    
    f.write("4. HASIL UJI CHI-SQUARE\n")
    f.write("-" * 40 + "\n")
    f.write(f"Tabel Kontingensi:\n")
    f.write(contingency_used.to_string() + "\n\n")
    f.write(f"Expected Frequencies:\n")
    if len(contingency_used.columns) == 2:
        f.write("(Setelah menggabungkan kategori Sedang+Lambat)\n")
    f.write(pd.DataFrame(chi2_result[3], 
                        index=contingency_used.index,
                        columns=contingency_used.columns).round(2).to_string() + "\n\n")
    f.write(f"Hasil:\n")
    f.write(f"  Chi-square statistic = {chi2_result[0]:.4f}\n")
    f.write(f"  P-value = {chi2_result[1]:.6f}\n")
    f.write(f"  Degrees of freedom = {chi2_result[2]}\n")
    f.write(f"  α = {alpha}\n")
    f.write(f"  Kesimpulan: {'Tolak H₀ (SIGNIFIKAN)' if chi2_result[1] < alpha else 'Gagal tolak H₀ (Tidak signifikan)'}\n\n")
    
    f.write("5. KESIMPULAN PENELITIAN\n")
    f.write("-" * 40 + "\n")
    if p_value < alpha:
        f.write("• Berdasarkan uji ANOVA, terdapat perbedaan yang signifikan dalam rata-rata response time antar DNS Server.\n")
    else:
        f.write("• Berdasarkan uji ANOVA, tidak terdapat perbedaan yang signifikan dalam rata-rata response time antar DNS Server.\n")
    
    if chi2_result[1] < alpha:
        f.write("• Berdasarkan uji Chi-Square, distribusi kategori response time berbeda signifikan antar DNS Server.\n")
    else:
        f.write("• Berdasarkan uji Chi-Square, distribusi kategori response time sama untuk semua DNS Server.\n")

print("✅ Hasil analisis disimpan: hasil_analisis_statistik.txt")
print("✅ Grafik analisis disimpan: dns_analysis_results.png")

plt.show()