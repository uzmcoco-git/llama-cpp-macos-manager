# llama.cpp macOS Yöneticisi

[English](README.md) | **Türkçe** · **v0.3.0 · ön sürüm adayı · donanım testi bekliyor**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Tests](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/workflows/tests.yml) [![Release](https://img.shields.io/github/v/release/uzmcoco-git/llama-cpp-macos-manager?include_prereleases)](https://github.com/uzmcoco-git/llama-cpp-macos-manager/releases)

[Değişiklikler](CHANGELOG.md) · [Katkı](CONTRIBUTING.md) · [Güvenlik](SECURITY.md) · [Test sonuçları](TEST_RESULTS.md)

## Genel bakış

Apple Silicon Mac'lerde yerel GGUF modellerini yönetmek için kullanıcı seviyesinde bir komut satırı aracı. Hedef başlangıç donanımı M1 MacBook Air 8 GB. Homebrew ve macOS launchd kullanır; CUDA, Ollama, OpenClaw veya sudo gerekmez. OpenAI uyumlu API yalnızca yerel bağlantıyı dinler.

**Test durumu:** Yalıtılmış ortamda Homebrew, launchd ve HTTP servisleri simüle edilerek otomatik testler geçti. Gerçek macOS/Metal ve model indirme testleri henüz yapılmadı. Bu nedenle performans iddiası olmayan bir ön sürümdür.

## Gereksinimler

- Apple Silicon Mac ve Homebrew'ün llama.cpp paketini destekleyen macOS sürümü.
- [Homebrew](https://brew.sh/) ve Python 3.9+. Ek Python kütüphanesi gerekmez. Python yoksa `brew install python`.
- İlk model ve paket indirmeleri için internet, yeterli disk alanı.
- 8 GB bellek için 4K bağlam ve küçük 4-bit modelle başlamak önerilir.

## Hızlı başlangıç

Projeyi çıkar, terminalden proje klasörüne gir:

```sh
python3 ./llama-service --install
export PATH="$HOME/.local/bin:$PATH"
llama-service --status
```

Kurulum model seçtirir, Hugging Face dosyasının SHA-256 özeti ve boyutunu doğrular, servisi oluşturur, başlatır ve sağlık/örnek üretim kontrolü yapar. Model dosyaları pakete dahil değildir.

Doğrudan model seçerek kurulum da mümkündür:

```sh
python3 ./llama-service --install unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M
```

Kalıcı PATH için export satırını `~/.zshrc` dosyana ekleyebilirsin. Ya da doğrudan `~/.local/bin/llama-service` kullan. Daha önce elle oluşturulmuş `local.llama-server` servisi otomatik değiştirilmez. Uyumluluk kontrolü ve onay ile `--migrate` kullanılabilir; orijinal plist yedeklenir, ortak model önbelleği korunur.

## Komutlar

| Parametre | Görevi |
|---|---|
| `--install [MODEL]` | Model, llama.cpp ve servis kurulumu. Mevcut yönetilen serviste sadece yönetici güncellenir. |
| `--uninstall` | Onayla yönetilen modelleri, ayarları, logları, servisi ve komutu kaldırır. Ortak önbelleğe ve Homebrew'e dokunmaz. |
| `--help`, `--version` | Yardım ve kurulu sürüm bilgisi. |
| `--check` | Homebrew'ün mevcut paket kataloğuna göre llama.cpp güncelleme kontrolü. |
| `--update` | Homebrew kataloğunu yenileyip yalnızca llama.cpp paketini günceller. |
| `--status [--json]` | Model, bağlam, servis, API, uyku durumu, sürüm ve süreç belleği. |
| `--test [--json]` | Gerçek prompt/üretim hızını ölçer; eşleşen son ölçümle otomatik kıyaslar. |
| `--list-model [--json]` | Hazır seçenekler, indirilen modeller, boyut, kayıtlı SHA-256 ve toplam benzersiz depolama. |
| `--set-model [MODEL]` | Model seç/değiştir; eski modeller korunur. |
| `--download-model [MODEL]` | Aktif servisi değiştirmeden model indir. |
| `--remove-model [MODEL]` | Onayla aktif olmayan modeli kaldır; geri dönüş modeli korunur. |
| `--start` / `--stop` | Otomatik başlangıca dokunmadan mevcut servisi başlat/durdur. |
| `--enable` / `--disable` | Mevcut servis durumuna dokunmadan oturum açılışındaki otomatik başlangıcı aç/kapat. |
| `--restart` | Yeniden başlat. |
| `--logs` | Son servis günlüklerini göster. |
| `--doctor` | Model, macOS, Homebrew, Metal ve servis teşhisi. |
| `--config [--json]` | Tüm yapılandırmayı göster. |
| `--get-params [--json]` | Düzenlenebilir çalışma parametrelerini göster. |
| `--set-params KEY=VALUE ...` | GPU katmanı, thread, batch, micro-batch, cache, attention, uyku ve port ayarları. |
| `--reset-params` | Model, takma ad ve port korunarak varsayılan çıkarım ayarlarına döner. |
| `--set-profile fast\|balanced\|long` | 2K/4K/8K başlangıç parametreleri (donanım testi bekliyor). |
| `--export-config FILE`, `--import-config FILE` | Yapılandırmayı dışa/içe aktarır. |
| `--rollback` | Eski çalışan ayarlara ve mevcutsa eski çalıştırılabilir dosyaya döner. |
| `--dry-run` | İşlemi uygulamadan planı göster. |
| `--self-update` | Sabit GitHub commit dosyasını doğrular ve onayla yalnızca kurulu yönetici komutunu günceller. |
| `--migrate` | Önceki uyumlu servisi onayla devralır. |

v0.3.0 itibarıyla her çalıştırmada belgelenen tek bir uzun komut (`--` ile başlayan) kullanılır. Eski komut kısaltmaları ve ayrı bağlam/uyku/depolama seçenekleri kaldırıldı. Gruplandırılmış komut listesini `--help` ile gör.

## Yapılandırma

`llama-service --list-model --json` çıktısı `{"models":[...],"unique_model_bytes":N}` biçimindedir. Liste mevcut dosya, GGUF başlığı ve boyutu kontrol eder; SHA-256 indirme sırasında doğrulanan kayıtlı değerdir. Çok GB'lık dosyanın tümü listelemede tekrar hesaplanmaz. Eksik veya geçersiz dosyalar indirilmemiş görünür ve toplamda sayılmaz. Aynı SHA-256 değerine sahip ağırlıklar bir kez sayılır. Tam sağlama doğrulaması benchmark öncesinde yapılır.

- Yönetim komutu: `~/.local/bin/llama-service`
- Oturum açılış kaydı (yalnızca etkinse): `~/Library/LaunchAgents/local.llama-server.plist`
- Asıl çalışma plist dosyası: `~/Library/Application Support/llama-service/agent.plist`
- Ayarlar, model dosyaları, kayıtlar ve benchmark geçmişi: `~/Library/Application Support/llama-service/`

Değişiklikten önce yapılandırma doğrulanır, meşgul servis korunur, indirilen modeller SHA-256 ile kontrol edilir. Hata durumunda önceki yapılandırma geri yüklenir ve önceki servis tekrar başlatılmaya çalışılır. Homebrew eski paket ve bağımlılıklarını kaldırdıysa ikili dosya geri dönüşü garanti edilemez.

### Servis ve otomatik başlangıç

v0.2.0 ile anlık çalışma ve oturum açılışındaki otomatik başlangıç ayrıdır:

```sh
llama-service --start
llama-service --disable  # servis şimdi çalışır; sonraki girişte otomatik başlamaz
llama-service --stop     # şimdi durdur; otomatik başlangıç kapalı kalsın
llama-service --enable   # sonraki giriş kaydı yapılır; servis şimdi başlamaz
llama-service --status
```

Asıl çalışma plist'i LaunchAgents dışında tutulur ve gerektiğinde yüklenir. Oturum açılış plist'i yalnızca otomatik başlangıç açıksa bulunur. Durumda `service_loaded` ve `login_startup` ayrı gösterilir. v0.1.0 kurulumunda eski otomatik başlangıç durumu (launchd'nin eski devre dışı bırakma kaydı dahil) ilk düzenlemede korunur. Yalnızca yönetici komutunu güncellemek servisi değiştirmez veya yeniden başlatmaz. Bu davranış launchd simülasyonunda test edildi; gerçek Mac'te oturum açma/kapatma ve çalışma testi henüz yapılmadı. Eski birleşik davranış için `llama-service --enable && llama-service --start` veya `llama-service --stop && llama-service --disable` kullanılabilir.

### Parametre yönetimi

```sh
llama-service --get-params --json
llama-service --set-params context=4096 threads=4 batch=256 ubatch=128
llama-service --reset-params
```

Uyku özelliğini kapatmak için `idle_seconds=-1`, etkinleştirmek için pozitif saniye değeri kullan. Bağlam uzunluğu `--set-params context=N` ile ayarlanır.

Anahtarlar: `context`, `gpu_layers`, `threads`, `batch`, `ubatch`, `cache_k`, `cache_v`, `flash_attn`, `idle_seconds`, `port`. Model, API takma adı ve port korunur; 4K bağlam, 99 GPU katmanı, 4 thread, 256/128 batch, q8_0 önbellek, flash attention ve 300 saniye uyku varsayılanına dönülür. Çalışan ve boş serviste değişiklikler sağlık kontrolünden geçirilir; hata halinde geri alınır. Durdurulmuş servis başlatılmaz.

### Yöneticinin kendisini güncelleme

```sh
llama-service --self-update
```

Sabit resmi GitHub deposunun HTTPS API'sinden main commit'i çözülerek yalnızca o commit'teki dosya indirilir. Git blob SHA-1 özeti, boyut ve Python sözdizimi doğrulanır. Eski sürüme dönüş, yabancı dosya ve sembolik bağlantı reddedilir. Kaynak gösterilir, onay alınır ve yalnızca kurulu yönetici komutu atomik olarak değiştirilir; indirilen Python çalıştırılmaz. Bu, GitHub verisiyle tutarlılık kontrolüdür; bağımsız imza veya kod denetimi değildir. Homebrew, servis, model ve ayarlar korunur. v0.1.0'da self-update kapalı olduğundan güncel yayımlanmış paketi bir kez indirip içinden `python3 ./llama-service --install` çalıştır; mevcut yönetilen servis yeniden başlatılmadan komut yenilenir.

## Performans

Öneriler: Phi-4 Mini 3.8B, MiniCPM5 2B, Qwen3.5 2B, Granite 4.2 3B ve Qwen2.5-Coder 1.5B (Q4_K_M). Özel bir modeli `OWNER/REPO:QUANT` ile seçebilirsin. Sadece herkese açık, tek dosyalı ve depo kökünde yer alan GGUF modelleri desteklenir. Bölünmüş, belirsiz veya erişim izni gerektiren modeller bu sürümde desteklenmez.

```sh
llama-service --list-model
llama-service --set-model
llama-service --set-profile balanced
llama-service --test
llama-service --test --json
llama-service --set-params idle_seconds=300
llama-service --set-params threads=4 batch=256 ubatch=128
```

Test, önbelleksiz gerçek sunucu üretimi kullanır. Varsayılan giriş 1024, çıkış 64 tokendır. Ölçümden önce model SHA-256 yeniden hesaplanır, yapılandırılan backend (GPU aktarımı için Metal aygıtı) kontrol edilir. Zamanlı ölçüm öncesi/sonrası API takma adı ve sunucu bildiriyorsa model yolu doğrulanır; parametre veya ağırlık dosyası değişirse sonuç kaydedilmez. Geçmiş 10 MiB ile sınırlıdır, dolduğunda arşivlenmelidir. Karşılaştırma aynı doğrulanmış model SHA-256, ayarlar, backend, Mac modeli/belleği ve token sayısıyla otomatik yapılır; derleme farklı olabilir. v0.1.0 kayıtları saklanır fakat doğrulama alanları olmadığından referans olarak kullanılmaz. Eşleşen kayıt yoksa yüzde uydurulmaz. Gösterilen bellek, test sonrası sunucu süreç RSS değeridir; tepe GPU/Metal bellek ölçümü değildir. Sabit referans hız veya tahmini performans sayısı kullanılmaz. Test sırasında başka istemci kullanmamak gerekir.

Uyku süresi dolduğunda llama.cpp'nin yerleşik uyku özelliği modeli ve KV cache'i boşaltır; yeni istek geldiğinde tekrar yükler. Özellik desteklenmiyorsa script ayarı uygulamaz. 8 GB Mac'te 2K/4K/8K profilleri başlangıç ayarıdır; performans değerleri gerçek testle belirlenecek.

## Yerel API ve istemciler

OpenAI uyumlu adres: `http://127.0.0.1:8080/v1`.

Yeni kurulumda model takma adı `local-model`, eski servisten geçişte eski takma ad korunur. `--status` ile kontrol et. Continue bağlam uzunluğu sunucu ile aynı olmalı. Yerel API kimlik doğrulamasızdır, başka yerel programlar erişebilir; ağa veya internete açma.

## Sorun giderme

`llama-service --doctor`, `llama-service --status` ve `llama-service --logs` komutlarıyla kontrol et. Başarısız yapılandırma değişikliğinde `--rollback` kullan. Meşgul servisi değiştirme.

## Kaldırma

```sh
llama-service --uninstall
```

Silinecek yolları inceleyip onayla. Yönetilen model, ayar, log, servis ve komut silinir; paylaşılan önbellek ve Homebrew korunur. Önizleme için `--uninstall --dry-run` kullan.

## Testler

```sh
python3 -m unittest discover -s tests -v
python3 ./llama-service --help
python3 ./llama-service --install --dry-run --json
```

Gerçek Mac kontrol listesi için [TESTING.md](TESTING.md). v0.1.0 ve v0.2.0 ön sürümleri GitHub’da yayımlandı; v0.3.0 adayı yayın onayı ve gerçek Mac testlerini bekliyor. [TEST_RESULTS.md](TEST_RESULTS.md) dosyasına bak.

## İlgili projeler ve kaynaklar

- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [Genel Linux yöneticisi](https://github.com/uzmcoco-git/llama-cpp-linux-manager)
- [Fedora NVIDIA MX150 sürümü](https://github.com/uzmcoco-git/llama-cpp-cuda-mx150)

## Lisans

Yönetim kodu [MIT Lisansı](LICENSE) altındadır. llama.cpp ve modeller kendi lisanslarına tabidir.
