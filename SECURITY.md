# Security / Güvenlik

The local inference endpoint is unauthenticated and listens on loopback by default. Do not expose it directly to the internet or an untrusted network. Use an authenticated, trusted tunnel if needed.

If GitHub private vulnerability reporting is available, use the repository's Security tab to report a vulnerability privately. Otherwise, open a general issue requesting a private reporting channel without posting exploit details, credentials, or sensitive logs.

Manager self-update is opt-in. It uses the fixed repository's GitHub HTTPS API, a pinned commit, Git blob SHA-1/size and Python syntax validation. It confirms before replacing only the recognized manager. This is not an independently signed update channel.

## Türkçe

Yerel API varsayılan olarak yalnızca localhost üzerinden çalışır ve kimlik doğrulaması yoktur. İnternete veya güvenilmeyen ağlara açma. Güvenlik açığını mümkünse Security sekmesinden özel olarak bildir; bu seçenek yoksa hassas ayrıntıları paylaşmadan özel iletişim kanalı iste.

Yönetici güncellemesi isteğe bağlıdır. Sabit GitHub deposunda commit sabitlenir; Git blob SHA-1, boyut ve Python sözdizimi kontrol edilir. Tanınan kurulu komut onayla değiştirilir. Bu, bağımsız imzalı bir güncelleme kanalı değildir.
