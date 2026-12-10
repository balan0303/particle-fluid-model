# Particle-based contour emergence prototype, lineer equation v_1
Bu matematiksel model ve kuvvet simülasyonu, herhangi bir makine öğrenmesi sürecine ihtiyaç duymadan nesne sınırlarını başarılı bir şekilde belirleyebilmiştir. Izgara değerlerinin ve hücre boyutlarının optimizasyonu için MATLAB ortamı kullanılacaktır.

(guncellemeler ve yardim icin balan0303 @ github)

Python 3.10+ onerilir.

```bash
python -m venv .venv
# Linux / Ubuntu
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Modelin amaci
Goruntu bir duzenli izgara sistemine indirgenir ve her hucre/pikseli bir parcacik
olarak temsil edilir. Her parcacik RGB ozelligini tasir. Yerel komsu hucrelerin
renk benzerligi, aralarindaki etkilesimi belirler. Hedef, benzer bolgelerin
mekansal butunlugunu korumasi ve renk farklarinin yuksek oldugu bolgelerde
ayrismanin olusmasi; boylece olasi nesne konturlarinin belirginlesmesidir.
Bu bir nesne TANİMA modeli veya egitilmis siniflandirici degildir.

Model,  matematiksel modeller araciligi ile goruntunun gorsel ozelliklerinin
birer matematiksel parametre olarak tanimlanmasini saglar. 

## Kuvvet modeli
Baslangic izgarasinda komsu olan her cift icin benzerlik katsayısı hesaplanir:

`S_ij = 1 - ||q_i - q_j|| / sqrt(3)`

Benzerlik 0.5'in ustundeyse cift, baslangictaki komsu mesafesine (yatay/dikey
icin 1, capraz icin sqrt(2)) geri donmeye calisan bir yay gibi davaranacak:

`F_spring = -k_attraction * max(2*S_ij - 1, 0) * (d - d0) * unit_ij`

Benzerlik 0.5'in altindaysa cift itme uygular:

`F_repulsion = k_repulsion * max(1 - 2*S_ij, 0) * tanh(d/d0) * unit_ij`

Bu iki terim esit ve zit cift kuvvetleri olarak uygulanir. `gamma` hiz sönumunu,
`dt` zaman adimini belirler. Integrasyon semi-implicit Euler ile yapilir.

## Komşuluk ve cakisma parametreleri
- Varsayilan 4-komsuluk: yalnizca yatay/dikey komsular etkilesir.
- 8-komsuluk secenegi capraz komsulari da ekler.
- Kuvvet komsulugu baslangic gridine gore sabittir. Parcaciklar hareket edince
  yeni kuvvet komsulari dinamik olarak aranmaz. Modelin hareketi boyunca yalnızca ilk kuvvet çiftleri hesaplanır.
- Cakisma kontrolu kuvvet komsulugundan bagimsizdir. KD-tree ile tum yakin
  geometrik ciftler bulunur ve merkezler arasi mesafe en az `2*radius` yapilmaya
  calisilir. Son mesafe ve kalan penetrasyon arayuzde raporlanir.
- Sinir duvari yoktur; parcaciklar ilk grid sinirlarinin disina cikabilir.

## Arayuz
- Grid boyutu, cekim/itim katsayilari, sönüm, zaman adimi, adim sayisi ve
  parcacik yaricapi ayarlanabilir.
- Simulasyon QThread uzerinde calisir; arayuz ilerleme gostergesini gunceller.
- Her calistirma ayni baslangic gridinden baslar.

## Baslangic parametreleri
`k_attraction=0.8`, `k_repulsion=0.8`, `gamma=1.5`, `dt=0.01`, `steps=400`,
`radius=0.45` yalnizca ilk deney setidir; fiziksel olarak kalibre edilmemistir.
Sonuclar grid boyutuna, goruntu icerigine ve renk uzayina baglidir. RGB mesafesi
algisal renk farkiyla tam ortusmez; ileride Lab uzayi karsilastirmasi yapilabilir.
