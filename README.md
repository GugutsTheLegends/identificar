<div align="center">

# 🚗 IdentifiCar

### Sistema de Reconhecimento Automático de Placas Veiculares (ALPR)

[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License](https://img.shields.io/badge/Licença-MIT-green?style=for-the-badge)](LICENSE)

> Projeto de extensão universitária — PIE3 | UniSales  
> Publicado na **Revista de Extensão UniSales**

</div>

---

## 📋 Sobre o Projeto

O **IdentifiCar** é um sistema de visão computacional desenvolvido para monitorar e registrar automaticamente os veículos que transitam em um campus institucional. A aplicação captura a imagem do veículo, localiza e extrai a placa via OCR e salva o registro em um banco de dados — tudo sem intervenção manual.

O projeto surgiu da ausência de qualquer mecanismo de controle de acesso veicular na instituição, tornando impossível investigar irregularidades e rastrear o histórico de entradas e saídas.

---

## ✨ Funcionalidades

- 🔍 **Detecção automática da placa** com duas estratégias paralelas (Canny + Gradiente Morfológico)
- 🖼️ **Pré-processamento multi-variante** — 6 versões de imagem para maximizar o acerto do OCR
- 📖 **OCR robusto** com Tesseract em 4 modos PSM testados em cascata
- 🇧🇷 **Suporte a dois formatos de placa brasileira:**
  - Padrão **Mercosul** — `ABC1D23`
  - Padrão **Antigo** — `ABC1234`
- 🛠️ **Correção automática** de confusões típicas do OCR (O↔0, I↔1, B↔8...)
- 💾 **Banco de dados em CSV** com histórico de acessos em tempo real
- 🌐 **Interface web** intuitiva construída com Streamlit

---

## 🛠️ Tecnologias Utilizadas

| Biblioteca | Versão | Função |
|---|---|---|
| [OpenCV](https://opencv.org/) | 4.x | Processamento de imagem, detecção de contornos e operações morfológicas |
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) | 5.x | Motor de reconhecimento óptico de caracteres |
| [Pytesseract](https://github.com/madmaze/pytesseract) | latest | Wrapper Python para o Tesseract |
| [Streamlit](https://streamlit.io/) | latest | Interface web da aplicação |
| [Pillow](https://pillow.readthedocs.io/) | latest | Manipulação e conversão de imagens |
| [NumPy](https://numpy.org/) | latest | Operações matriciais em arrays de pixels |
| [pandas](https://pandas.pydata.org/) | latest | Leitura e escrita do banco de dados CSV |

---

## ⚙️ Como Funciona — Pipeline

```
📷 Câmera        👁 OpenCV         🖼 Pré-proc.      🔍 Tesseract      💾 CSV
   Captura    →   Localiza    →   6 variantes   →   OCR + correção →  Registra
  a imagem       a placa         de imagem          de caracteres     a placa
```

**Etapa 1 — Captura:** a imagem do veículo é lida pelo OpenCV via `cv2.imread()`.

**Etapa 2 — Localização da placa:** duas estratégias em paralelo:
- **Canny + Contornos:** detecta bordas e filtra regiões com proporção de placa (2,0 < w/h < 5,5)
- **Gradiente Morfológico:** aplica BlackHat + Sobel + binarização Otsu, mais robusto a variações de iluminação

**Etapa 3 — Pré-processamento:** gera 6 versões da imagem recortada:
`Grayscale` · `Equalização de Histograma` · `CLAHE` · `Otsu` · `Otsu Invertido` · `Threshold Adaptativo`

**Etapa 4 — OCR:** Tesseract executado com 4 modos PSM (7, 8, 6, 11) sobre cada variante (até 24 tentativas). Função `corrigir_confusoes_ocr()` corrige erros típicos respeitando o formato da placa.

**Etapa 5 — Validação e registro:** regex valida o formato e grava no CSV com data e hora.

---

## 🚀 Instalação e Execução

### Pré-requisitos

- Python 3.8 ou superior
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) instalado no sistema

### 1. Clone o repositório

```bash
git clone https://github.com/GugutsTheLegends/identificar.git
cd identificar
```

### 2. Crie e ative um ambiente virtual (recomendado)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure o caminho do Tesseract (somente Windows)

No arquivo `app.py`, verifique a linha:

```python
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

Ajuste o caminho caso tenha instalado o Tesseract em outro diretório.

### 5. Execute a aplicação

```bash
streamlit run app.py
```

A interface será aberta automaticamente em `http://localhost:8501`.

---

## 📁 Estrutura do Projeto

```
identificar/
│
├── app.py                    # Arquivo principal da aplicação
├── requirements.txt          # Dependências do projeto
├── README.md                 # Este arquivo
├── .gitignore                # Arquivos ignorados pelo Git
│
├── carro.jpg                 # Imagem de entrada (substituída a cada uso)
├── placa.png                 # Recorte temporário da placa
└── historico_acessos.csv     # Banco de dados de registros (gerado automaticamente)
```

---

## 📊 Resultados

Testes realizados com **30 fotografias** de veículos em condições variadas:

| Formato | Total | Acertos | Parciais | Erros |
|---|---|---|---|---|
| Mercosul | 18 | 13 (72,2%) | 3 (16,7%) | 2 (11,1%) |
| Antiga | 12 | 7 (58,3%) | 3 (25,0%) | 2 (16,7%) |
| **Total** | **30** | **20 (66,7%)** | **6 (20,0%)** | **4 (13,3%)** |

- ⏱️ Tempo médio de processamento: **~2,3 segundos por imagem**
- 📈 Taxa de leitura (completa + parcial): **86,7%**

---

## 🔧 Dependências — requirements.txt

```
opencv-python
pytesseract
streamlit
Pillow
numpy
pandas
```

> Instale o Tesseract OCR separadamente:
> - **Windows:** [Instalador UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)
> - **Linux:** `sudo apt install tesseract-ocr`
> - **macOS:** `brew install tesseract`

---

## 🔮 Trabalhos Futuros

- [ ] Substituir heurística de contornos por detector **YOLO** treinado para placas brasileiras
- [ ] Integrar banco de dados relacional em nuvem (PostgreSQL / Firebase)
- [ ] Implementar processamento em **tempo real** via stream de vídeo
- [ ] Enviar **alertas automáticos** para veículos com restrições judiciais
- [ ] Desenvolver **app mobile** para consulta do histórico de acessos

---

## 👨‍💻 Autores

<table>
  <tr>
    <td align="center">
      <b>Luiz Gustavo Vargas Rezende</b><br/>
      <a href="https://github.com/GugutsTheLegends">@GugutsTheLegends</a>
    </td>
    <td align="center">
      <b>Allefy Agostinho</b>
    </td>
  </tr>
</table>

---

## 📄 Referências

- CANNY, J. A computational approach to edge detection. **IEEE TPAMI**, v. 8, n. 6, p. 679-698, 1986.
- OTSU, N. A threshold selection method from gray-level histograms. **IEEE TSMC**, v. 9, n. 1, p. 62-66, 1979.
- SMITH, R. An overview of the Tesseract OCR engine. **ICDAR 2007**.
- BRASIL. **Resolução CONTRAN n.º 780/2019** — Padrão Mercosul de placas veiculares.
- ROSEBROCK, A. OpenCV ANPR with Python. **PyImageSearch**, 2020.

---

## 📝 Licença

Este projeto está sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

<div align="center">

Desenvolvido como projeto de extensão universitária — **PIE3 | UniSales | 2026**

</div>
