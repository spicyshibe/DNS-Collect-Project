#!/usr/bin/env python3
"""
Script Pengumpulan Data DNS 30x Pengulangan
Untuk Analisis ANOVA dan Chi-Square
"""

import subprocess
import time
import pandas as pd
from datetime import datetime
import csv
import sys

def measure_dns(server_ip, domain, timeout=3):
    """Mengukur response time DNS menggunakan dig"""
    try:
        cmd = f"dig @{server_ip} {domain} +time={timeout} +tries=1 +stats"
        start = time.time()
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout+2)
        end = time.time()
        
        # Parse response time
        for line in result.stdout.split('\n'):
            if 'Query time:' in line:
                try:
                    query_time = int(line.split()[2])
                    return query_time, "SUCCESS"
                except:
                    break
        
        # Jika tidak ditemukan, hitung manual
        response_time = (end - start) * 1000
        return round(response_time, 2), "SUCCESS"
        
    except subprocess.TimeoutExpired:
        return timeout * 1000, "TIMEOUT"
    except Exception as e:
        return None, f"ERROR: {str(e)}"

def collect_data():
    """Kumpulkan data 30x pengulangan"""
    print("=" * 70)
    print("📊 PENGUMPULAN DATA DNS (30x PENGULANGAN)")
    print("=" * 70)
    
    # KONFIGURASI
    dns_servers = {
        "Google DNS": "8.8.8.8",
        "Cloudflare": "1.1.1.1",
        "DNS Lokal": "192.168.68.106" 
    }
    
    domains = ["google.com", "facebook.com", "youtube.com", "detik.com"]
    
    results = []
    total_queries = len(dns_servers) * len(domains) * 30
    query_count = 0
    
    print(f"🕐 Waktu mulai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 DNS Server: {len(dns_servers)}")
    print(f"🔗 Domain: {len(domains)}")
    print(f"🔄 Pengulangan: 30x")
    print(f"📈 Total pengukuran: {total_queries}")
    print("=" * 70)
    
    for server_name, server_ip in dns_servers.items():
        print(f"\n🔍 Mengukur: {server_name}")
        print("   " + "-" * 40)
        
        for domain in domains:
            print(f"   • {domain}: ", end="", flush=True)
            domain_times = []
            
            for attempt in range(30):
                rt, status = measure_dns(server_ip, domain)
                
                if rt:
                    results.append({
                        'timestamp': datetime.now().isoformat(),
                        'dns_server': server_name,
                        'server_ip': server_ip,
                        'domain': domain,
                        'response_time_ms': rt,
                        'status': status,
                        'attempt': attempt + 1
                    })
                    domain_times.append(rt)
                    query_count += 1
                
                # Progress bar
                if (attempt + 1) % 10 == 0:
                    print(f"{attempt+1}", end="", flush=True)
                else:
                    print(".", end="", flush=True)
                
                # Delay antar query
                if attempt < 29:
                    time.sleep(1)  # 1 detik delay
            
            # Hitung statistik per domain
            if domain_times:
                avg = sum(domain_times) / len(domain_times)
                print(f" (avg: {avg:.1f} ms)")
            else:
                print(f" (ERROR)")
            
            # Auto-save setiap domain
            df = pd.DataFrame(results)
            df.to_csv('dns_data_collected.csv', index=False, encoding='utf-8')
    
    print(f"\n{'='*70}")
    print(f"✅ PENGUMPULAN DATA SELESAI!")
    print(f"📊 Total data terkumpul: {len(results)} dari {total_queries} rencana")
    print(f"💾 Data disimpan: dns_data_collected.csv")
    
    # Statistik ringkasan
    if results:
        df = pd.DataFrame(results)
        print("\n📈 STATISTIK RINGKASAN:")
        print("-" * 40)
        
        summary = df.groupby('dns_server').agg({
            'response_time_ms': ['count', 'mean', 'std', 'min', 'max']
        }).round(2)
        
        print(summary)
    
    return results

if __name__ == "__main__":
    print("PERINGATAN: Script ini akan melakukan 360 query DNS")
    print("Waktu eksekusi: ~60 menit")
    print("Pastikan koneksi internet stabil!")
    print()
    
    confirm = input("Lanjutkan? (y/n): ").lower()
    if confirm == 'y':
        collect_data()
    else:
        print("Dibatalkan.")