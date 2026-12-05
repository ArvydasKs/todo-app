# Užduočių tvarkyklė

Programa, leidžianti vartotojui kurti bei valdyti asmenines užduotis.

## Funkcijos

- Užduočių kūrimas, šalinimas
- Užduočių terminų, prioritetų nustatymas
- Užduočių pažymėjimas kaip atliktų
- Kategorijų kūrimas, šalinimas
- Užduočių priskyrimas kategorijoms
- Užduočių filtravimas ir rūšiavimas
- Užduočių vaizdavimas kalendoriuje
- Įspėjimų apie artėjančius terminus išsiuntimas el. paštu (nepabaigta funkcija)

## Kaip paleisti

1. Nusiklonuokite repozitoriją:

   ```bash
   git clone https://github.com/ArvydasKs/todo-app.git
   cd todo-app
   ```
   
   Patikrinkite, ar esate develop šakoje.
   
   ```bash
   git branch
   git checkout develop
   ```

2. Paleiskite programą konteineryje per Docker Desktop:

   ```bash
   docker-compose up --build
   ```

   Naujesnėse Docker versijose galima naudoti ir:

   ```bash
   docker compose up --build
   ```

3. Kai konteineriai pasileis, atidarykite programą naršyklėje:

   ```
   http://localhost:8000
   ```

## Sustabdymas

- Sustabdyti programą: `Ctrl + C` terminale, kuriame ji veikia.
- Sustabdyti ir pašalinti konteinerius:

  ```bash
  docker-compose down
  ```

## Naršyklių suderinamumo matavimas

Lankstumo (Adaptability) matavimas vykdomas su „pytest-playwright“. Penki E2E
scenarijai patikrina prisijungimą, užduoties sukūrimą, įvykdymą ir ištrynimą,
kategorijos sukūrimą bei ištrynimą ir pagrindinių puslapių atvėrimą Chromium,
Microsoft Edge, Firefox ir WebKit naršyklėse.

1. Įdiekite projekto priklausomybes ir Playwright naršykles:

   ```bash
   python -m pip install -r requirements.txt
   python -m playwright install chromium firefox webkit
   ```

   Microsoft Edge turi būti įdiegtas kompiuteryje.

2. Atskirame terminale paleiskite programą ir duomenų bazę:

   ```bash
   docker-compose up --build
   ```

3. Paleiskite naršyklių testus:

   ```bash
   pytest --confcutdir=tests/e2e tests/e2e/browser_compatibility.py -v
   ```

Testai pagal nutylėjimą jungiasi prie `http://127.0.0.1:8000`. Jei programa
paleista kitu adresu, nustatykite `PLAYWRIGHT_TEST_BASE_URL` aplinkos kintamąjį,
pavyzdžiui:

   ```powershell
   $env:PLAYWRIGHT_TEST_BASE_URL = "http://localhost:8000"
   ```

Atitikties procentas apskaičiuojamas: sėkmingų testų skaičius / visų testų
skaičius × 100 %. Yra 20 patikrinimų (5 scenarijai × 4 naršyklės), todėl
reikalavimas įvykdytas tik gavus 20 sėkmingų testų (100 %).

## Našumo efektyvumo matavimas (Time Behaviour)

INP matuojamas Edge (Chromium) naršyklėje su CDP procesoriaus lėtinimu. Testuojami
trys veiksmai: užduoties sukūrimas, prioriteto filtravimas ir kalendoriaus mėnesio
atvaizdavimas su užduotimis. Kalendoriaus atidarymas yra puslapio navigacija, todėl
INP matavimui naudojamas mėnesio keitimas, kuris perpiešia kalendoriaus turinį.
Kiekvienam veiksmui naudojami 10 ir 200 užduočių rinkiniai bei CPU režimai 1x,
4x ir 6x. Kiekviena kombinacija paleidžiama 10 kartų, o iš gautų INP reikšmių
apskaičiuojamas p75. 1x ir 4x režimuose taikoma 200 ms riba; 6x rezultatai
pateikiami informaciniais tikslais.

Matavimo rezultatai leidžia atskirai palyginti, kaip didesnis užduočių kiekis ir
CPU lėtinimas veikia kiekvieną vartotojo veiksmą.

Paleiskite, kai programa veikia:

```bash
pytest --confcutdir=tests/e2e tests/e2e/performance_inp.py -v -s
```

`-s` parodo kiekvienos kombinacijos p75 rezultatą. Iš viso atliekama 18 matavimų
(3 veiksmai × 2 užduočių kiekiai × 3 CPU režimai), po 10 paleidimų kiekvienam.
Testui reikia interneto ryšio užfiksuotai `web-vitals` bibliotekos versijai
atsisiųsti. Geras INP (≤ 200 ms) rekomenduojamas
[web.dev](https://web.dev/articles/optimize-inp?authuser=6).
