\# Kitab mağazası data pipeline-ı



Kiçik bir onlayn kitab mağazasının səliqəsiz CSV fayllarını Python ilə təmizləyib SQLite bazasına yükləyirəm. Sonra bazada 5 sual üçün SQL sorğuları yazmışam.



Bazanı SQLite seçdim, çünki Python-un içindədir, ayrıca quraşdırma lazım deyil və window function-ları dəstəkləyir. Layihəni hər kəs bir neçə əmrlə işə sala bilər.



\## Necə işə salmaq



Python 3.9 və ya daha yeni lazımdır. Kitabxana olaraq yalnız `pandas` işlədilir.



```bash

git clone https://github.com/Nurana100/bookstore-data-pipeline.git

cd bookstore-data-pipeline

python -m venv .venv

source .venv/bin/activate          # Windows-da: .venv\\Scripts\\activate

pip install -r requirements.txt



python pipeline.py                 # 1) məlumatı təmizləyir və bazaya yükləyir

python run\_queries.py              # 2) 5 sualın nəticəsini göstərir

python pipeline.py --incremental   # 3) (bonus) 1 noyabr faylını üstünə əlavə edir

```



`pipeline.py`-ı istədiyiniz qədər işlədə bilərsiniz, məlumat ikiləşmir. Sıfırdan başlamaq üçün `bookstore.db` faylını silin.



\## Fayllar



```

data/raw/            orijinal CSV faylları (dəyişdirməmişəm)

cleaning.py          təmizləmə qaydaları

pipeline.py          əsas skript: oxuyur, təmizləyir, bazaya yazır

checks.py            yükləmədən sonra məlumatı yoxlayır

run\_queries.py       SQL sorğularını işlədib nəticəni göstərir

sql/schema.sql       cədvəllərin quruluşu

sql/queries/         q1-dən q5-ə qədər SQL faylları

```



\## Məlumatda tapdığım problemlər və nə etdim



| Fayl | Problem | Nə etdim | Niyə |

|---|---|---|---|

| customers | 6 müştəri iki dəfə yazılıb. `customer\_id` eynidir, ad yalnız hərf böyüklüyünə görə fərqlənir (`ELNUR HƏSƏNLI` və `Elnur Həsənli`) | Adları səliqəyə saldım, təkrarı sildim. 326 sətir 320 oldu | Başqa heç nə fərqlənmir, deməli eyni adamdır |

| customers | Şəhər 15 müxtəlif yazılışdadır (`Baki`, `BAKU`, ` Bakı`, `Gence`, `GANJA`, `Sheki`...) | 5 şəhərə gətirdim: Bakı, Sumqayıt, Gəncə, Şəki, Lənkəran | Yoxsa eyni şəhər bir neçə sətrə bölünərdi |

| customers | Qeydiyyat tarixi 3 formatda: `2024-07-04`, `14/03/2025`, `19.06.2025` | Hamısını `YYYY-MM-DD` etdim. Nöqtəli və slash-lı tarixləri gün.ay.il oxudum | Çoxunda ilk rəqəm 12-dən böyükdür (məs. `31.12.2024`), ikinci rəqəm isə heç vaxt. Deməli ilk rəqəm gündür |

| customers | 21 müştərinin e-poçtu boşdur | Boş saxladım (`NULL`) | E-poçtu özüm uydura bilmərəm, sualların heç birinə lazım deyil |

| products | Kateqoriya 11 müxtəlif yazılışdadır (`biznes `, `TARIX`, `usaq kitablari`, `BƏDİİ`, `IT`...) | 5 kateqoriyaya gətirdim: Biznes, Tarix, Uşaq kitabları, Texnologiya, Bədii ədəbiyyat | 5-ci sual kateqoriya üzrədir |

| products | `IT` və `Texnologiya` ayrı yazılıb | Birləşdirdim, `Texnologiya` etdim | Mənası eynidir. Bu mənim qərarımdır, `cleaning.py`-da bir sətri dəyişməklə geri qaytarmaq olar |

| products | Qiymət müxtəlif formatdadır: `22 AZN`, `25,00`, `12.5 AZN` | `AZN` sözünü atdım, vergülü nöqtə etdim, rəqəmə çevirdim | Cəmləmək üçün rəqəm lazımdır |

| products | 2 kitabın (P001, P045) qiyməti boşdur | Sifarişlərdəki qiymətdən götürdüm: P001 = 12.50, P045 = 18.00 | Əvvəl yoxladım: qiyməti məlum olan bütün kitablarda sifariş qiyməti kitabın qiymətinə bərabərdir, deməli bu etibarlıdır |

| orders | 25 tam eyni təkrar sətir | Sildim. 2425 sətir 2400 oldu | Yoxsa gəlir iki dəfə sayılardı |

| orders | `status` müxtəlif yazılıb: `completed`, `Completed`, `COMPLETED` | Hamısını kiçik hərflə yazdım | Üçü eyni statusdur |

| orders | Tarix 3 formatda: `2026-10-28T03:29:40`, `2026-09-06 17:19:32`, `05.10.2026 22:15` | Hamısını `YYYY-MM-DD HH:MM:SS` etdim | Ay-ay qruplaşdırmaq üçün |

| orders | 18 sətirdə miqdar mənfidir (`-1`, `-4`...) | Mənfi işarəni atdım (`-1` oldu `1`) | Qiymət müsbətdir və status adi statusdur (çoxu `completed`). Geri qaytarma üçün ayrıca `refunded` statusu var. Ona görə mən bunu yazı səhvi saydım. \*\*Bu mənim fərziyyəmdir.\*\* Real işdə kimdənsə soruşardım |

| orders | 44 sifarişdə `customer\_id` boşdur | Sifarişi saxladım, müştərisi boş qaldı (`NULL`) | Satış olub, silsəm gəliri az göstərərdim. Yalnız şəhər üzrə hesabata düşmür |

| orders | 27 sətir `P999` kitabına aiddir, belə kitab yoxdur (təkrarlar silinəndən sonra 26 sifariş) | Əsas cədvələ yükləmədim, `rejected\_orders` cədvəlinə səbəbi ilə yazdım | Hansı kitab və kateqoriya olduğu bilinmir. Silmədim, sonra baxmaq olar |



\### Gəlirə nəyi daxil etdim



\*\*Gəlir yalnız `completed` (tamamlanmış) sifarişlərin cəmidir.\*\* Ləğv edilmiş sifariş heç vaxt satış olmayıb. Geri qaytarılmış sifarişdə isə pul geri verilib. 4-cü sualda (təkrar alıcılar) da yalnız `completed` sifarişləri saydım. Bu şərt hər SQL faylında `WHERE status = 'completed'` kimi görünür.



\## Bazanın quruluşu



Bir əsas cədvəl və iki köməkçi cədvəl:



```

dim\_customer (customer\_id, full\_name, city, signup\_date, email)

&#x20;       ^

&#x20;       |

fact\_orders (order\_id, order\_ts, customer\_id, product\_id,

&#x20;            quantity, unit\_price, line\_total, status)

&#x20;       |

&#x20;       v

dim\_product (product\_id, title, category, price)



rejected\_orders (order\_id, reason, raw\_row)   <- yüklənə bilməyən sətirlər

```



\- \*\*`fact\_orders`:\*\* hər sətir bir sifarişdir. Hər sifarişdə yalnız bir kitab var, ona görə ayrıca "sifariş sətirləri" cədvəli lazım olmadı. Burada rəqəmlər və baş verənlər durur: miqdar, məbləğ, status, vaxt.

\- \*\*`dim\_customer` və `dim\_product`:\*\* adam və kitab haqqında məlumat (şəhər, kateqoriya). Hər sualda əsas cədvəli bunlardan biri ilə birləşdirib qruplaşdırıram.

\- \*\*`line\_total`\*\* = miqdar x qiymət. Əvvəlcədən hesablayıb saxladım ki, hər sorğuda təkrar yazmayım.

\- Bazaya qaydalar da qoydum: `order\_id` təkrarlana bilməz, miqdar 0-dan böyük olmalıdır, status yalnız `completed`, `cancelled` və ya `refunded` ola bilər, sifarişdəki kitab `dim\_product`-da olmalıdır. Beləliklə baza səhv məlumatı özü qəbul etmir.

\- Ayrıca tarix cədvəli düzəltmədim. Yalnız aylara görə baxıram, ona görə `strftime('%Y-%m', order\_ts)` kifayətdir.



\## Skripti təkrar işlədəndə məlumat niyə ikiləşmir



Hər cədvəldə unikal açar var (`order\_id`, `customer\_id`, `product\_id`). Bazaya yazanda belə edirəm:



```sql

INSERT INTO fact\_orders (...) VALUES (...)

ON CONFLICT(order\_id) DO UPDATE SET ...

```



Mənası: sətir yoxdursa əlavə et, artıq varsa yenisini əlavə etmə, köhnəni yenilə. Skripti iki dəfə işlədib bütün cədvəllərin məzmununu müqayisə etdim, eynidir. Bütün yazma bir tranzaksiyadadır: ortada xəta olsa, yarımçıq məlumat qalmır.



\## SQL nəticələri



Bunlar `python pipeline.py`-dan sonrakı nəticələrdir (yalnız ilk 3 fayl yüklənib). Sorğular `sql/queries/` qovluğundadır.



\*\*1. Ay üzrə gəlir və sifariş sayı\*\* (\[q1](sql/queries/q1\_monthly\_revenue.sql))



| month | revenue | completed\_orders | all\_orders |

|---|---:|---:|---:|

| 2026-08 | 15418.60 | 650 | 803 |

| 2026-09 | 14857.90 | 612 | 754 |

| 2026-10 | 15267.00 | 674 | 817 |



`all\_orders` müqayisə üçündür (ləğv və geri qaytarılanlar daxil). Gəlir və `completed\_orders` yalnız tamamlanmış sifarişlərdən hesablanıb.



\*\*2. Gəlirə görə ən çox satan 5 kitab\*\* (\[q2](sql/queries/q2\_top5\_books.sql))



| product\_id | title | category | revenue |

|---|---|---|---:|

| P038 | Kitab 38 | Tarix | 2135.00 |

| P022 | Kitab 22 | Texnologiya | 1680.00 |

| P007 | Kitab 7 | Biznes | 1505.00 |

| P006 | Kitab 6 | Biznes | 1495.00 |

| P053 | Kitab 53 | Tarix | 1435.20 |



\*\*3. Şəhər üzrə gəlir və müştəri sayı\*\* (\[q3](sql/queries/q3\_revenue\_by\_city.sql))



| city | customers | buyers | revenue |

|---|---:|---:|---:|

| Bakı | 182 | 181 | 25182.90 |

| Gəncə | 55 | 55 | 7424.90 |

| Sumqayıt | 51 | 51 | 6927.40 |

| Şəki | 21 | 21 | 3395.70 |

| Lənkəran | 11 | 11 | 1746.40 |



`customers` şəhərdə qeydiyyatdan keçən bütün müştərilərdir. `buyers` ən azı bir tamamlanmış sifariş verənlərdir. Müştərisi boş olan sifarişlər hansı şəhərə aid olduğu bilinmədiyi üçün bura düşmür.



\*\*4. Müştərilərin neçə faizi 1-dən çox sifariş verib?\*\* (\[q4](sql/queries/q4\_repeat\_customers.sql))



| buyers | repeat\_buyers | repeat\_percent |

|---:|---:|---:|

| 319 | 315 | 98.7 |



Faizi ən azı bir tamamlanmış sifarişi olan müştərilərdən hesabladım. Məlumat uydurmadır və hər müştəri təxminən 7 sifariş verib, ona görə faiz belə yüksək çıxıb.



\*\*5. Hər kateqoriyada gəlirə görə 1-ci kitab\*\* (\[q5](sql/queries/q5\_top\_book\_per\_category.sql), `RANK() OVER (PARTITION BY category ...)`)



| category | title | revenue |

|---|---|---|

| Biznes | Kitab 7 | 1505.00 |

| Bədii ədəbiyyat | Kitab 29 | 1232.00 |

| Tarix | Kitab 38 | 2135.00 |

| Texnologiya | Kitab 22 | 1680.00 |

| Uşaq kitabları | Kitab 3 | 1144.00 |



İki kitabın gəliri eyni olsa, `RANK()` ikisini də göstərər (`ROW\_NUMBER()` yalnız birini göstərərdi). Bu məlumatda belə hal yoxdur.



\## Bonus 1: yeni faylı üstünə yükləmək



`python pipeline.py --incremental` əmri `orders\_2026\_11\_01.csv` faylını mövcud məlumatın üstünə yükləyir. Faylda 68 sətir var: \*\*60-ı yeni sifariş, 8-i köhnə sifarişdir ki, statusu dəyişib\*\* (hamısı `completed`-dən `refunded`-ə). Eyni "varsa yenilə, yoxdursa əlavə et" qaydası hər ikisini həll edir.



\- `fact\_orders` 2374 sətirdən 2434 sətrə çatdı (+60), təkrar yoxdur.

\- Əmri ikinci dəfə işlədəndə: 0 yeni, 0 dəyişən, cədvəl eynidir.

\- 1-ci sorğunu yenidən işlədəndə:



| month | revenue | completed\_orders | all\_orders |

|---|---:|---:|---:|

| 2026-08 | 15381.60 | 648 | 803 |

| 2026-09 | 14809.40 | 609 | 754 |

| 2026-10 | 15216.00 | 671 | 817 |

| 2026-11 | 941.10 | 50 | 60 |



Avqust-oktyabr gəliri azaldı, çünki 8 sifariş geri qaytarılıb. Noyabr yeni görünür.



\*\*Qeyd:\*\* əvvəl adi yükləmə, sonra `--incremental` işlədin. Adi yükləməni inkrementaldan sonra yenidən işlətsəniz, köhnə fayl statusları yenə `completed` edər (çünki həmin fayl köhnə vəziyyətdir). Sıfırdan başlamaq üçün `bookstore.db`-ni silin.



\## Bonus 2: avtomatik yoxlamalar



`checks.py` hər yükləmədən sonra özü işləyir. Hər yoxlama səhv sətirlərin sayını tapır və say 0 olmalıdır.



\- \*\*Xəta\*\* (0 olmalıdır, yoxsa skript xəta ilə bitir): mənfi və ya sıfır miqdar, bazada olmayan kitab, bazada olmayan müştəri, təkrar `order\_id`, səhv `line\_total`, qiyməti boş kitab, sifariş qiymətinin kitab qiymətindən fərqli olması.

\- \*\*Xəbərdarlıq\*\* (bildiyim problemlərdir, yalnız sayını göstərir): müştərisi boş sifarişlər (ilk yükləmədə 44, inkrementaldan sonra 45) və rədd edilmiş sifarişlər (26).



\## Daha çox vaxtım olsaydı



\- PostgreSQL və `docker compose up` ilə işə salma əlavə edərdim. Bu versiyada Docker yoxdur.

\- Təmizləmə funksiyaları üçün avtomatik testlər yazardım (tarix formatları, şəhər adları, qiymət oxuma).

\- CSV-ləri əvvəl olduğu kimi bazaya yazıb təmizləməni ondan sonra edərdim. Beləliklə orijinal məlumat həmişə bazada qalardı.

\- Geri qaytarmaları gəlirdən çıxılan ayrıca hadisə kimi saxlayardım. İndi onlar sadəcə hesaba daxil edilmir.

\- Mənfi miqdar və boş müştəri haqqında məlumatın sahibindən soruşardım, çünki bunlar mənim fərziyyələrimdir.



\## Sərf olunan vaxt və AI istifadəsi



\- Tapşırığa təxminən \*\*6\*\* sərf etdim.

\- AI alətindən (Claude) məlumatı araşdırmaq, kodu yazmaq və izah etmək üçün istifadə etdim. Kodun hər sətrini oxuyub başa düşdüm.

