<a id="readme-top"></a>

<p align="right"><a href="README.md">English</a> | <b>Polski</b></p>

<img src="docs/banner.png" alt="Baner z tytułem i słupkami, które pokazują, jak obraz jednej strony maleje z 350,9 MB do 21,5 MB" width="100%">

[![CI](https://img.shields.io/github/actions/workflow/status/kkkaxia/docker-labs/ci.yml?style=for-the-badge&label=testy&color=1e2648)](https://github.com/kkkaxia/docker-labs/actions/workflows/ci.yml)
![Docker](https://img.shields.io/badge/docker-29-1e2648?style=for-the-badge)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-1e2648?style=for-the-badge)
[![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-b5470f?style=for-the-badge)](LICENSE)

# Laboratoria z Dockera

Sześć laboratoriów i jedno pytanie: jak mały, jak szybki w ponownym budowaniu i jak bezpieczny może być obraz kontenera? Obrazy są zmieniane krok po
kroku i mierzone: rozmiar warstw, czas budowania po zmianie jednej linii i znane podatności. Potem kontener jest uruchamiany i musi dać właściwą
odpowiedź.

Obraz strony statycznej zmalał z 350,9 MB do 21,5 MB, program w Go mieści się w 5,9 MB, a w żadnym z czterech końcowych obrazów nie ma pakietu ze
znaną podatnością, którą można już naprawić (Trivy, 25 grudnia 2026).

[Laboratoria](#laboratoria) | [Rozmiary](#rozmiary-krok-po-kroku) | [Znalezione błędy](#błędy-znalezione-przy-przepisywaniu) | [Uruchomienie](#uruchomienie) | [Struktura](#struktura)

## Laboratoria

Opisy laboratoriów są po angielsku.

<table>
<tr>
<td width="50%"><a href="labs/01_first_image/README.md"><img src="docs/cards/01_first_image.png" alt="Dwa słupki: obraz oddany 351 MB, obraz końcowy 22 MB" width="100%"></a><br><b><a href="labs/01_first_image/README.md">1. Pierwszy obraz</a></b><br>Jedna strona statyczna. Najwięcej, 147,7 MB, daje Alpine zamiast Ubuntu.</td>
<td width="50%"><a href="labs/02_multi_stage/README.md"><img src="docs/cards/02_multi_stage.png" alt="Dwie odpowiedzi: 502 z oddanego obrazu i 200 z końcowego" width="100%"></a><br><b><a href="labs/02_multi_stage/README.md">2. Budowanie wieloetapowe</a></b><br>Oddany obraz był najmniejszy, bo nie było w nim Node.</td>
</tr>
<tr>
<td><a href="labs/03_go_scratch/README.md"><img src="docs/cards/03_go_scratch.png" alt="Duży kwadrat to obraz z kompilatorem, 357 MB, a mały to sam program, 5,9 MB" width="100%"></a><br><b><a href="labs/03_go_scratch/README.md">3. Go w pustym obrazie</a></b><br>Bez systemu i bez powłoki, 5,9 MB. Program sam sprawdza, czy działa.</td>
<td><a href="labs/04_python_service/README.md"><img src="docs/cards/04_python_service.png" alt="Dwa słupki: usługa na Debianie zajmuje 178 MB, na Alpine 82 MB" width="100%"></a><br><b><a href="labs/04_python_service/README.md">4. Usługa w Pythonie</a></b><br>Alpine zamiast Debiana oszczędza 95,5 MB. Po zmianie jednej linii budowanie trwa ułamek sekundy, a przy złej kolejności warstw pip pobiera wszystko od nowa i trwa to od kilku do kilkudziesięciu sekund.</td>
</tr>
<tr>
<td><a href="labs/05_network/README.md"><img src="docs/cards/05_network.png" alt="Słupki: trzy serwery odpowiadają po 100 razy, a gdy jeden stoi, dwa pozostałe po 150 razy" width="100%"></a><br><b><a href="labs/05_network/README.md">5. Sieć</a></b><br>Trzy serwery nginx za bramą. Po zatrzymaniu jednego nadal jest odpowiedź na wszystkie 300 żądań.</td>
<td><a href="labs/06_pipeline/README.md"><img src="docs/cards/06_pipeline.png" alt="Trzy słupki z czasem budowania, najdłuższy przy emulacji procesora" width="100%"></a><br><b><a href="labs/06_pipeline/README.md">6. Potok CI</a></b><br>Obraz jest budowany dla dwóch procesorów, uruchamiany i skanowany. Dopiero potem można go opublikować.</td>
</tr>
</table>

## Rozmiary krok po kroku

<img src="docs/sizes.gif" alt="Animacja: obraz programu w Go maleje z 357,2 MB do 5,9 MB, głównie dzięki drugiemu etapowi, a obraz usługi w Pythonie ze 184,6 MB do 80,4 MB, głównie dzięki mniejszemu obrazowi bazowemu" width="100%">

Drugi etap i mniejszy obraz bazowy często wymienia się razem, ale każde z nich daje co innego. W programie w Go drugi etap oszczędza 339,6 MB, bo
kompilator zostaje w pierwszym. W usłudze w Pythonie oszczędza 15,8 MB i tam decyduje obraz bazowy: Alpine zamiast Debiana zabiera 95,5 MB.

Mały obraz, stan healthy i czysty wynik skanowania nie znaczą jeszcze, że program działa. Widać to na trzech oddanych obrazach:

| Oddany obraz | Co wyglądało dobrze | Co robił naprawdę |
|---|---|---|
| program w Node | najmniejszy z trzech wariantów, 69,8 MB | odpowiadał 502, bo programu nie było w obrazie |
| program w Go | kontrola stanu: healthy | wysyłał skompilowany program jako stronę, 8 MB |
| potok CI | przechodzi skanowanie podatności | od razu kończył się błędem importu |

Dlatego kontrola przed publikacją uruchamia każdy obraz i czyta jego odpowiedź.

## Błędy znalezione przy przepisywaniu

Oddane pliki leżą w folderze `submitted` przy każdym laboratorium, usunięto z nich tylko klucz API, adres e-mail i ścieżkę do folderu domowego.
Kolejność kroków widać w oddanym pliku workflow, a pozostałe błędy powtórzono, uruchamiając te pliki (błąd z `git clone` na małym lokalnym
repozytorium).

| Oddana praca | Błąd | Skutek | Teraz |
|---|---|---|---|
| lab 5, Node i nginx | Node zostaje w pierwszym etapie | każde żądanie dostaje 502 | dwa kontenery, testy działają podczas budowania |
| lab 6, Go | program skopiowany jako `index.html` serwera nginx | nigdy się nie uruchomił, a kontener miał stan healthy | program jest całym obrazem i sam się sprawdza |
| lab 6, Go | kod pobierany przez `git clone` w kroku `RUN` | po wysłaniu zmian pamięć podręczna nadal daje starą wersję | kod jest kopiowany, Docker widzi każdą zmianę |
| zadanie 1, Python | klucz API w komentarzu | opublikowany razem z kodem | usunięty, nowe źródło pogody nie wymaga klucza |
| zadanie 1, Python | tekst z formularza wstawiany bez zabezpieczenia | znacznik `<script>` wraca jako znacznik | tekst jest zabezpieczony i sprawdzany w teście |
| zadanie 2, GitHub Actions | `app.main:app`, a `main.py` leży w innym folderze | kontener kończy się błędem zaraz po starcie | przed publikacją uruchamiany na obu procesorach |
| zadanie 2, GitHub Actions | Trivy działa po wysłaniu obrazu | zły obraz jest już w rejestrze | najpierw kontrola, publikacja tylko dla tagu |
| lab 11, trzy serwery nginx | strony zapisane w UTF-16 | program, który oczekuje UTF-8, nie znajduje tekstu | UTF-8 i podane kodowanie |

## Uruchomienie

Potrzebny jest Docker z Compose. Te polecenia uruchamiają wszystkie laboratoria:

```bash
git clone https://github.com/kkkaxia/docker-labs.git
cd docker-labs
docker compose up --build --wait
```

Pod adresem http://localhost:8101 jest strona, a na kolejnych portach: 8102 (Node za serwerem nginx), 8103 (Go), 8104 (pogoda) i 8105 (trzy serwery,
warto odświeżyć kilka razy). Wszystko zatrzymuje `docker compose down -v`.

Jeśli Docker Hub odpowiada `429 Too Many Requests`, można budować przez publiczny serwer lustrzany:

```bash
docker buildx create --name labs --buildkitd-config buildkitd.toml
BUILDX_BUILDER=labs docker compose up --build --wait
```

Pomiary i testy są w Pythonie:

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest                              # reguły dla Dockerfile, zapisane liczby, pliki workflow
pytest -m docker                    # buduje i uruchamia obrazy, od 3 do 5 minut
python -m dockerlabs check          # buduje, uruchamia i skanuje cztery końcowe obrazy
python labs/03_go_scratch/run.py    # mierzy jedno laboratorium od nowa
```

## Struktura

```text
compose.yaml          wszystkie laboratoria naraz
labs/01 ... 06        opis, Dockerfile, program, run.py, wykres, liczby
  steps/              warianty między pierwszym a ostatnim obrazem
  submitted/          oddana praca, bez klucza, adresu e-mail i ścieżki do folderu domowego
  animation.py        rysuje animację powyżej, a cards.py małe obrazki
src/dockerlabs/
  size.py             warstwy wyeksportowanego obrazu
  scan.py             Trivy bez sieci i bez dostępu do gniazda Dockera
  timing.py           budowanie po zmianie jednej linii
  checks.py           start, odpowiedź, stan, użytkownik
  rules.py            reguły dla plików Dockerfile
  network.py, pipeline.py, charts.py
tests/                znane odpowiedzi: pliki o znanym rozmiarze, znana prognoza, policzone żądania
.github/workflows/    ci.yml sprawdza, release.yml publikuje w GHCR po dodaniu tagu
```

## Ograniczenia

- Pomiary pochodzą z jednego komputera z procesorem Apple i Dockerem 29.9.3. Obrazy dla amd64 mają inny rozmiar, a czasy zależą od komputera.
- „Oddany obraz” to oddany plik Dockerfile na obrazach bazowych z 24 grudnia 2026, a nie obraz zbudowany w 2025 roku.
- Zero znanych podatności nie znaczy, że obraz jest bezpieczniejszy niż na Debianie. Dla Debiana i Ubuntu Trivy wypisuje też podatności bez poprawki,
  a [dla Alpine nie](https://github.com/aquasecurity/trivy/blob/v0.77.0/docs/guide/coverage/os/alpine.md), więc po `apk upgrade` prawie nic nie
  zostaje na liście.
- Trivy sprawdza pakiety. Same programy `node` i `python` są w końcowych obrazach zwykłymi plikami i na jego liście ich nie ma.
- Liczby podatności dotyczą jednego dnia i jednej bazy (Trivy 0.77.0, 25 grudnia 2026).
- Obrazy bazowe są przypięte przez digest, więc ktoś musi je aktualizować. `apk upgrade` obejmuje tylko pakiety Alpine.
- Publikacja w GHCR działa tylko na GitHubie. Lokalnie sprawdzono wszystko, co dzieje się przed nią, dla obu procesorów.
- Polecenia uruchamiano na macOS, a `docker compose` na razie tylko przez serwer lustrzany. Na Windowsie nic nie było testowane.

## O projekcie

Prace z przedmiotu Programowanie aplikacji w chmurze obliczeniowej na Politechnice Lubelskiej, wiosna 2025. Pierwsze wersje są w
[historii](https://github.com/kkkaxia/docker-labs/commits/main), kod przepisano w grudniu 2026.

Kontakt: [mail@kkkaxia.com](mailto:mail@kkkaxia.com), [LinkedIn](https://www.linkedin.com/in/kateryna-zinchuk-951a0134a)

<p align="right">(<a href="#readme-top">do góry</a>)</p>
