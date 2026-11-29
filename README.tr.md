<p align="center"><img src="assets/icon.svg" width="96" height="96" alt="badge-shelf"></p>

<h1 align="center">badge-shelf</h1>

<p align="center">GitHub depolarını profil README'n için iki parçalı SVG rozetlerden oluşan düzenli bir rafa dönüştürür.</p>

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Türkçe**

![badge-shelf düzenleyicisi](assets/screenshots/editor.png)

## Nedir

badge-shelf, yerel bir web düzenleyicisi olan küçük bir komut satırı aracıdır. Bir GitHub kullanıcısının herkese açık depolarını okur, her biri için bir ikon bulur ve her proje için bir rozet üretir: projenin kendi ikonu ve adıyla koyu bir etiket, yanında birkaç kelimelik açık renkli bir mesaj. Sonuçta bağımsız SVG dosyaları ve README'ye yapıştırmaya hazır, bölümlere ayrılmış bir parça elde edersin; istersen üstte bir afiş de olur.

Python ile yazılmıştır ve zorunlu bağımlılığı yoktur. Metin genişliği pakette gelen bir Verdana Bold genişlik tablosuyla ölçülür; yazı tipi dosyası gerekmez ve rozetler her yerde aynı görünür.

## Neden var

Çok depolu bir GitHub profili kısa sürede sabitlenmiş kartlardan bir duvara ya da uzun bir madde listesine dönüşür. Genel rozet servisleri etiket ve mesaj çizebilir ama projenin kendi ikonunu çizemez; sonunda onlarca adresi elle düzenlersin. badge-shelf tek bir profil sayfası için yazılmış bir betik olarak başladı. Artık herkesin aynı rafı birkaç dakikada kurabileceği, yeniden kullanılabilir bir araç.

## Ne yapar

- **Tarama (scan)**: Bir kullanıcının herkese açık depolarını GitHub REST API ile listeler (her 100 depo için tek API çağrısı). Varsayılan olarak fork'ları, arşivlenmiş depoları ve profil deposunu atlar. Her depo için bilinen yerlerde ikon arar (`assets/icon.svg`, `icon.png`, `logo.svg`, `build/icon.png`, `docs/logo.png`, ...), bulamazsa README'deki ilk görsele bakar. İkonu olmayan depolar için bir monogram üretir. Bir etiket (düzenlenmiş depo adı) ve kısa bir mesaj (açıklamadan) önerir ve bir JSON yapılandırması yazar.
- **Derleme (build)**: Açık her rozet için `assets/badges/<id>.svg`, isteğe bağlı `assets/banner.svg`, README'n için `snippet.md` ve sonucu koyu ve açık zeminde kontrol etmek için `preview.html` yazar.
- **Düzenleme**: `badge-shelf ui` tarayıcında yerel bir düzenleyici açar. Rozetleri sürükleyip bırakarak ya da ok düğmeleriyle sırala, gruplar arasında taşı, grupları yeniden adlandır, etiket ve mesajları düzenle, rozetleri aç ya da kapat, temayı değiştir ve koyu ile açık zeminde canlı önizlemeyi gör. Kaydet, dosyaları üret ya da hepsini zip olarak indir.
- **Temalar**: Beş hazır renk teması (`shelf`, `ocean`, `ember`, `forest`, `paper`), istersen rozet başına ayrı tema ve yapılandırmada kendi renklerin.
- **Yerinde güncelleme**: `--readme`, mevcut bir README'deki `<!-- badge-shelf:start -->` ile `<!-- badge-shelf:end -->` arasındaki bloğu yeniler.

## Ne işe yarar

- Tüm projelerini, her biri kendi ikonuyla, tek bakışta gösteren bir profil README'si.
- Organizasyon sayfaları, portfolyolar ya da HTML görselleri gösteren herhangi bir Markdown dosyasında proje dizini.
- Bu sayfayı güncel tutmak: yeniden tara, düzenlemelerini yapılandırmada koru, yeniden derle.

## Kurulum

Python 3.10 ya da daha yenisi gerekir.

```sh
pip install git+https://github.com/blgymtr/badge-shelf
```

ya da bir klondan:

```sh
git clone https://github.com/blgymtr/badge-shelf
cd badge-shelf
pip install .
```

İsteğe bağlı: `pip install pillow` kurulursa badge-shelf büyük PNG ikonları gömmeden önce 64 piksele küçültür. Pillow yoksa büyük raster ikonlar olduğu gibi gömülür ve bir uyarı gösterilir.

## Kullanım

```sh
# 1. Herkese açık depolarını badge-shelf.json dosyasına tara (+ yanında icons/)
badge-shelf scan your-name

# 2. Tarayıcıda düzenle (http://127.0.0.1:8765, yalnızca yerel)
badge-shelf ui

# 3. Dosyaları üret
badge-shelf build              # out/assets/... + out/snippet.md + out/preview.html yazar
```

`out/` içindeki `assets` klasörünü profil depona (kullanıcı adınla aynı adı taşıyan depo) kopyala ve `snippet.md` içeriğini README'sine yapıştır; ya da README'yi badge-shelf güncellesin:

```sh
badge-shelf build --out ../your-name --assets-only --readme ../your-name/README.md
```

Her derleme, `assets/badges/` içinde artık yapılandırmada olmayan `.svg` dosyalarını da siler; bu yüzden o klasör badge-shelf'e ait olmalı.

Diğer seçenekler:

| Komut | Ne yapar |
| --- | --- |
| `badge-shelf scan USER -o shelf.json` | yapılandırmayı başka bir dosyaya yazar |
| `badge-shelf scan USER --group-by language` | her dil için bir grup (`topic` de olur) |
| `badge-shelf scan USER --include-forks --include-archived` | fork'ları ve arşivlenmiş depoları da listeler |
| `badge-shelf scan USER --no-icons` | ikon aramaz, monogram kullanır |
| `badge-shelf build --theme ocean` | yapılandırmayı değiştirmeden başka bir temayla derler |
| `badge-shelf build --zip shelf.zip` | klasör yerine zip yazar |
| `badge-shelf build --print` | parçayı ekrana da basar |
| `badge-shelf build --assets-only` | yalnızca varlık klasörünü yazar, `snippet.md` ve `preview.html` olmadan |
| `badge-shelf ui --port 9000 --no-browser` | portu seçer, tarayıcı açmaz |
| `badge-shelf themes` | hazır temaları listeler |

API sınırına takılırsan (token olmadan saatte 60 istek) `GITHUB_TOKEN` ayarla. Tarama yalnızca herkese açık verileri okur.

## Yapılandırma biçimi

`badge-shelf.json` düz bir JSON dosyasıdır; elle ya da düzenleyicide değiştirilebilir:

```json
{
  "version": 1,
  "user": "your-name",
  "theme": "shelf",
  "uppercase": true,
  "rounded": false,
  "style": "html",
  "asset_dir": "assets",
  "banner": { "enabled": true, "title": "your-name", "tagline": "small tools · games" },
  "intro": "",
  "outro": "",
  "groups": [
    {
      "title": "Apps and tools",
      "badges": [
        {
          "id": "pixel-forge",
          "label": "Pixel Forge",
          "message": "sprite editor",
          "url": "https://github.com/your-name/pixel-forge",
          "icon": "icons/pixel-forge.svg",
          "enabled": true
        }
      ]
    }
  ]
}
```

| Alan | Anlamı |
| --- | --- |
| `theme` | bir tema adı ya da renkleri değiştirmek için `{"base": "ocean", "label_bg": "#0b2540", ...}` (`label_bg`, `label_fg`, `message_bg`, `message_fg`, `banner_bg1`, `banner_bg2`, `banner_fg`, `banner_sub`, `accent1`, `accent2`) |
| `uppercase` | etiket ve mesajı büyük harfle yazar (klasik görünüm) |
| `rounded` | yuvarlatılmış köşeler |
| `style` | `html` (ekran görüntüsündeki gibi `<a><img></a>` satırları) ya da `markdown` (`[![alt](src)](url)`) |
| `asset_dir` | rozetlerin ve afişin klasörü; parçadaki yollarda kullanılır |
| `intro`, `outro` | rafın üstüne ve altına konan Markdown |
| `badges[].id` | rozetin dosya adı (`a-z`, `0-9`, `.`, `_`, `-`) |
| `badges[].icon` | yapılandırmaya göreli bir dosya yolu (`icons/x.png`), `monogram`, `none` ya da bir `https://` adresi |
| `badges[].theme` | yalnızca bu rozet için isteğe bağlı tema |
| `badges[].enabled` | `false` rozeti yapılandırmada tutar ama rafa koymaz |

Tam bir örnek [`examples/demo.json`](examples/demo.json) dosyasında.

## Ekran görüntüleri

![Düzenleyici](assets/screenshots/editor.png)
*Gerçek bir profille düzenleyici: `scan` ile bulunan 30 depo, elle gruplanmış; sağda canlı önizleme.*

![Örnek yapılandırmayla düzenleyici](assets/screenshots/editor-demo.png)
*`ocean` teması ve yuvarlatılmış köşelerle örnek yapılandırma, koyu ve açık zeminde.*

![Derleme çıktısı](assets/screenshots/output.png)
*`badge-shelf build` çıktısındaki `preview.html`: afiş, gruplar ve rozetler GitHub'ın koyu ve açık modunda nasıl görünüyorsa öyle.*

![Temalar](assets/screenshots/themes.png)
*Beş hazır tema, koyu ve açık sayfalarda.*

## Nasıl geliştirilebilir

- Taramayı düzenleyicinin içinden başlatmak ve elle yapılan düzenlemeleri kaybetmeden yeniden taramak (yeni depoları mevcut yapılandırmaya eklemek).
- Rafı düzenli aralıklarla yeniden derleyip profil deposuna commit eden bir GitHub Action.
- İkonu düzenleyicide seçmek: dosya yüklemek, depodaki tüm görseller arasından seçmek ya da bir ekran görüntüsünü kırpmak.
- Yıldız sayısını, son sürümü ya da son güncellemeyi isteğe bağlı üçüncü bir rozet parçası olarak göstermek.
- Daha fazla tema, gradyanlar ve kontrast denetimli bir tema oluşturucu.
- Etiketlerin Verdana'ya bağlı kalmaması için başka yazı tiplerine de genişlik tablosu.
- GitLab, Codeberg ve diğer platformlar için destek.

## Güvenlik

Düzenleyici yalnızca `127.0.0.1` üzerinde dinler, `Host` başlığını denetler, her API çağrısı için her çalıştırmada yeniden üretilen rastgele bir anahtar ister ve yalnızca kendi paketlenmiş dosyalarını sunar. Derleme yalnızca çıktı klasörünün içine yazar; yapılandırmadaki ikon yolları yapılandırmanın bulunduğu klasörün dışına çıkamaz. Kullanıcının girdiği tüm metinler SVG ve HTML içinde kaçışlanır.

## Geliştirme

```sh
python -m unittest            # ağ gerekmez, GitHub çağrıları taklit edilir
python tools/make_width_table.py path/to/verdanab.ttf   # genişlik tablosunu yeniden üret (Pillow + fontTools gerekir)
```

## Lisans

[MIT](LICENSE) © blgymtr
