# ArchiveLens

[English](README.md) | **Türkçe**

Üreticiden bağımsız Linux arşiv ve disk kullanım analiz aracı. Log dosyalarının içeriğini okumadan depolama analizi yapar.

## Gereksinimler

Linux, Bash ve Python 3. İsteğe bağlı: `nice`, `ionice`. Harici Python paketi gerekmez.

## Kurulum ve kullanım

```bash
git clone https://github.com/atilladuran/archivelens.git
cd archivelens
chmod +x archivelens.sh
./archivelens.sh
./archivelens.sh /mnt/archive
./archivelens.sh /mnt/archive --group-depth 2 --output-dir /tmp
./archivelens.sh --help
```

Etkileşimli mod dosya sistemlerini listeler ve seçilen dizinin ön izlemesini gösterir. Grup derinliği, üst dizinlere göre kaynak gruplamasını belirler. Varsayılan olarak rapor dosyası oluşturulmaz. --output-dir ile özel erişimli TXT, CSV ve JSON raporları oluşturulabilir. Arşiv dosyaları değiştirilmez.

## Mimari ve iş akışı

```mermaid
flowchart LR
    A["CLI / Etkileşimli"] --> B["Keşif / Düşük öncelik"] --> C["Metadata taraması / Tekilleştirme"] --> D["Kaynak / Ay analizi"] --> E["Terminal / İsteğe bağlı rapor"]
    classDef input fill:#1e3a5f,stroke:#60a5fa,color:#fff;
    classDef engine fill:#134e4a,stroke:#2dd4bf,color:#fff;
    classDef output fill:#433878,stroke:#a78bfa,color:#fff;
    class A,B input;
    class C,D engine;
    class E output;
```

| Katman | Görev |
|---|---|
| Arayüz | Etkileşimli seçim veya CLI parametreleri |
| Çalıştırma | Mümkün olduğunda düşük CPU ve I/O önceliği |
| Keşif | Dosya sistemi listesi ve dizin ön izlemesi |
| Tarayıcı | Metadata okuma, sembolik bağlantıları atlama, hard link tekilleştirme |
| Analiz | Kaynak gruplama, tarih çıkarımı ve depolama toplamları |
| Raporlama | Terminal ve isteğe bağlı TXT, CSV, JSON |

## Üretim ortamı güvenlik önlemleri

- Varsayılan tarama bütçesi: 300 saniye, 250.000 dizin girdisi, saniyede 500 girdi.
- --max-duration, --max-entries ve --max-rate ile değiştirilebilir.
- Linux sanal adres alanı sınırı: 256 MiB. Dizin kuyruğu, hard link takibi ve analiz grupları sınırlıdır.
- Kullanıcı bazlı eş zamanlı çalışma kilidi; kalıcı uygulama logu yoktur.
- İsteğe bağlı raporlar, seçilen hedef altındaki kullanıcıya özel dizinde en fazla 10 girdi ile sınırlandırılır. Eski raporları manuel taşıyın; otomatik silme yapılmaz.
- Tarama limitine ulaşıldığında PARTIAL SCAN ve çıkış kodu 2 üretilir.
- Özellikle NFS üzerindeki bloklanan dosya sistemi çağrıları süre sınırını aşabilir. Düşük işlem önceliği kesin kaynak garantisi değildir; Bash başlatıcısını kullanın.
- Limitler kullanıcı ve çalıştırma bazındadır; farklı kullanıcılar veya sunucular arasında ortak değildir.

### İlk canlı ortam testi

```bash
./archivelens.sh /archive --max-rate 100 --max-duration 60 --max-entries 5000
```

## Hesaplama yöntemi ve sınırlamalar

Ayrılmış alan st_blocks * 512, mantıksal boyut st_size ile hesaplanır. Tarihler göreli dosya yollarından çıkarılır; bulunamazsa yerel değişiklik zamanı kullanılır. Sembolik bağlantılar atlanır, hard linkler bir kez sayılır. Varsayılan olarak farklı aygıt kimlikleri atlanır; aynı aygıttaki bind mount noktaları bu yöntemle belirlenemez.

Paylaşılan disk blokları, sıkıştırma ve dosya sistemi metadatası nedeniyle sonuçlar df ile farklılık gösterebilir. Hard linkler ilk karşılaşılan kaynağa atanır. Aylık toplamlar saklanan dosyaları gösterir; geçmiş log alım hızını göstermez. Tarama atomik değildir, aktif arşivler tarama sırasında değişebilir. Raporlar hassas dosya yolları içerebilir.

| Çıkış kodu | Anlamı |
|---|---|
| 0 | Tamamlandı |
| 1 | İşletim hatası |
| 2 | Kısmi tarama veya geçersiz parametre |
| 130 | Kullanıcı iptali |

## Testler

```bash
bash -n archivelens.sh
python3 -m py_compile archivelens.py
python3 -m unittest discover -s tests -v
```

[GitHub Actions](https://github.com/atilladuran/archivelens/actions)

## Durum

Sürüm 1.1.0. Canlı üretim ortamı doğrulaması beklenmektedir. Henüz lisans seçilmemiştir.

## Terminal ön izlemesi

![Örnek terminal çıktısı](docs/terminal-preview.svg)

Sentetik verilerle hazırlanmış örnek görseldir; gerçek çalıştırma ekran görüntüsü değildir. Bazı satırlar okunabilirlik için kısaltılmıştır.
