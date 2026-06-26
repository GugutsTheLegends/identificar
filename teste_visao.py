import cv2
import numpy as np
import pytesseract
import re
import os
import pandas as pd
import streamlit as st
from datetime import datetime
from PIL import Image

# Configuração do caminho do Tesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Arquivos de configuração
arquivo_carro = 'carro.jpg'
arquivo_placa = 'placa.png'
arquivo_log = 'historico_acessos.csv'

st.set_page_config(page_title="SADP - Registro de Veículos", page_icon="🚗", layout="centered")
st.title("🚗 SADP - Registro de Veículos (ALPR)")
st.write("Sistema de visão computacional e OCR para monitoramento de banco de dados de estacionamentos.")
st.markdown("---")

MOSTRAR_DEBUG = st.checkbox("Mostrar etapas de processamento (debug)", value=True)


def localizar_placa(img_carro):
    """
    Tenta localizar a placa com duas estratégias combinadas:
    1) Canny + contornos (rápida, funciona em fotos limpas e bem enquadradas)
    2) Gradiente morfológico / blackhat (mais robusta a ruído, sombra e iluminação irregular)
    Retorna o recorte da placa em BGR, ou None se nenhuma região plausível for encontrada.
    """
    cinza = cv2.cvtColor(img_carro, cv2.COLOR_BGR2GRAY)
    candidatos = []

    # --- Estratégia 1: Canny + contornos ---
    desfoque = cv2.GaussianBlur(cinza, (5, 5), 0)
    bordas = cv2.Canny(desfoque, 50, 200)
    contornos, _ = cv2.findContours(bordas, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:50]

    for c in contornos:
        x, y, w, h = cv2.boundingRect(c)
        if h == 0:
            continue
        razao = w / float(h)
        # Filtro de proporção sem exigir polígono perfeito de 4 lados
        if 2.0 < razao < 5.5 and w > 100:
            candidatos.append((x, y, w, h, cv2.contourArea(c)))

    # --- Estratégia 2: gradiente morfológico (mais robusta) ---
    kernel_retangular = cv2.getStructuringElement(cv2.MORPH_RECT, (13, 5))
    blackhat = cv2.morphologyEx(cinza, cv2.MORPH_BLACKHAT, kernel_retangular)
    grad_x = cv2.Sobel(blackhat, ddepth=cv2.CV_32F, dx=1, dy=0, ksize=-1)
    grad_x = np.absolute(grad_x)
    min_val, max_val = float(np.min(grad_x)), float(np.max(grad_x))
    grad_x = 255 * ((grad_x - min_val) / (max_val - min_val + 1e-6))
    grad_x = grad_x.astype("uint8")

    grad_x = cv2.GaussianBlur(grad_x, (5, 5), 0)
    grad_x = cv2.morphologyEx(grad_x, cv2.MORPH_CLOSE, kernel_retangular)
    _, limiar = cv2.threshold(grad_x, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

    kernel_quadrado = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    limiar = cv2.erode(limiar, kernel_quadrado, iterations=2)
    limiar = cv2.dilate(limiar, kernel_quadrado, iterations=2)

    contornos2, _ = cv2.findContours(limiar, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos2 = sorted(contornos2, key=cv2.contourArea, reverse=True)[:20]
    for c in contornos2:
        x, y, w, h = cv2.boundingRect(c)
        if h == 0:
            continue
        razao = w / float(h)
        if 2.0 < razao < 5.5 and w > 100:
            candidatos.append((x, y, w, h, cv2.contourArea(c)))

    if MOSTRAR_DEBUG:
        st.image(bordas, caption="Bordas detectadas (Canny)", width='stretch')
        st.image(limiar, caption="Máscara morfológica (gradiente)", width='stretch')

    if not candidatos:
        return None

    candidatos.sort(key=lambda c: c[4], reverse=True)
    x, y, w, h, _ = candidatos[0]
    margem = 5
    x = max(0, x - margem)
    y = max(0, y - margem)
    return img_carro[y:y + h + margem * 2, x:x + w + margem * 2]


def corrigir_confusoes_ocr(texto):
    """Corrige confusões comuns do Tesseract respeitando o layout de placas (3 letras + 4 alfanuméricos)."""
    if len(texto) != 7:
        return texto
    letra_para_numero = {'O': '0', 'I': '1', 'B': '8', 'S': '5', 'Z': '2', 'G': '6', 'Q': '0'}
    numero_para_letra = {'0': 'O', '1': 'I', '8': 'B', '5': 'S', '2': 'Z', '6': 'G'}

    chars = list(texto)
    for i in range(3):  # posições 0,1,2: sempre letras
        if chars[i] in numero_para_letra:
            chars[i] = numero_para_letra[chars[i]]
    for i in (3, 5, 6):  # posições sempre numéricas (válido para Mercosul e padrão antigo)
        if chars[i] in letra_para_numero:
            chars[i] = letra_para_numero[chars[i]]
    return ''.join(chars)


if st.button("📷 ESCANEAR ENTRADA VEÍCULO", type="primary"):
    with st.spinner("Processando imagem com OpenCV..."):
        try:
            img_carro = cv2.imread(arquivo_carro)
            if img_carro is None:
                st.error(f"Erro: Não encontrei o arquivo '{arquivo_carro}' na pasta do projeto.")
            else:
                recorte_placa = localizar_placa(img_carro)

                if recorte_placa is None:
                    st.warning("⚠️ Nenhuma região com proporção de placa foi encontrada. OCR não foi executado para evitar leitura de lixo.")
                else:
                    altura, largura = recorte_placa.shape[:2]
                    escala = max(1, 300 // max(1, altura))
                    recorte_placa = cv2.resize(
                        recorte_placa, (largura * escala, altura * escala), interpolation=cv2.INTER_CUBIC
                    )
                    cv2.imwrite(arquivo_placa, recorte_placa)

                    img_original = Image.open(arquivo_placa).convert("RGBA")
                    fundo_branco = Image.new("RGB", img_original.size, "white")
                    fundo_branco.paste(img_original, (0, 0), img_original)
                    imagem_final = fundo_branco.convert('L')

                    padrao_placa = r'[A-Z]{3}[0-9][A-Z0-9][0-9]{2}'
                    placa_oficial = None
                    texto_extraido = ""

                    for psm in [7, 8, 6, 11]:
                        config = f'--psm {psm} -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
                        texto_extraido = pytesseract.image_to_string(imagem_final, config=config)
                        texto_limpo = re.sub(r'[\s\-]', '', texto_extraido.upper())
                        texto_limpo = corrigir_confusoes_ocr(texto_limpo)
                        busca = re.search(padrao_placa, texto_limpo)
                        if busca:
                            placa_oficial = busca.group(0)
                            break

                    if placa_oficial:
                        data_hora_formatada = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                        arquivo_existe = os.path.exists(arquivo_log)
                        with open(arquivo_log, mode='a', encoding='utf-8') as arquivo:
                            if not arquivo_existe:
                                arquivo.write("Data e Hora,Placa Detectada\n")
                            arquivo.write(f"{data_hora_formatada},{placa_oficial}\n")

                        st.success(f"🎉 SUCESSO! Veículo **{placa_oficial}** registrado no banco de dados!")
                        st.image(arquivo_placa, caption=f"Recorte focado da placa: {placa_oficial}", width=300)
                    else:
                        st.error("❌ Falha no OCR: Não foi possível validar um padrão de placa Mercosul/Antiga.")
                        st.code(f"Texto bruto que o Tesseract leu: {texto_extraido.strip()}")
                        st.image(arquivo_placa, caption="Recorte enviado ao OCR", width=300)

        except Exception as e:
            st.error(f"Ocorreu um erro no processamento: {e}")

st.markdown("---")
st.subheader("📊 Últimos Veículos Registrados no Banco")

if os.path.exists(arquivo_log):
    df = pd.read_csv(arquivo_log)
    st.dataframe(df.iloc[::-1], width='stretch')
else:
    st.info("Nenhum veículo registrado no banco de dados até o momento.")